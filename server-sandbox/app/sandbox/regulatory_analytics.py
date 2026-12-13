from __future__ import annotations

import math
from typing import Any, Dict, List

from app.sandbox.warehouse import SandboxWarehouse


class RegulatoryAnalyticsEngine:
    """Implements v13-v17 banking regulatory calculation engines on live DuckDB sandbox data:
    - v13: Large Exposure (G14)
    - v14: Liquidity & Maturity Gap (G21 / LCR)
    - v15: Loan Provision & Coverage Ratio (G11 / IFRS9)
    - v16: Related-Party & LGFV Group Concentration
    - v17: Multi-Period Z-Score Trend Anomaly Detection
    """

    def __init__(self, warehouse: SandboxWarehouse) -> None:
        self.wh = warehouse

    def calc_large_exposures(self, tier1_capital: float = 120000000.0) -> Dict[str, Any]:
        """v13.0: G14 Large Risk Exposure against Tier-1 Net Capital (15% single non-bank limit)."""
        rows = self.wh.query_dicts(
            """
            SELECT cust_id, cust_name, cust_scale,
                   ROUND(SUM(principal_bal), 2) AS total_exposure,
                   COUNT(*) AS loan_cnt
            FROM rdm_loan_detail
            WHERE loan_type = 'NORMAL'
            GROUP BY cust_id, cust_name, cust_scale
            ORDER BY total_exposure DESC
            LIMIT 10
            """
        )
        limit_pct = 15.0
        breaches = 0
        for r in rows:
            pct = round(r["total_exposure"] / max(tier1_capital, 1.0) * 100.0, 2)
            r["pct_of_tier1"] = pct
            r["status"] = "BREACH" if pct > limit_pct else ("WARNING" if pct > 10.0 else "NORMAL")
            if r["status"] == "BREACH":
                breaches += 1
        return {
            "tier1_capital": tier1_capital,
            "regulatory_limit_pct": limit_pct,
            "breach_count": breaches,
            "top_exposures": rows,
        }

    def calc_liquidity_gap(self) -> Dict[str, Any]:
        """v14.0: G21 Maturity Mismatch & Simulated LCR / NSFR ratios."""
        total_loans = float(
            self.wh.query_dicts("SELECT COALESCE(SUM(principal_bal), 0) AS s FROM rdm_loan_detail WHERE loan_type='NORMAL'")[0]["s"]
        )
        buckets = [
            {"bucket": "即时 ~ 1个月内", "inflow": round(total_loans * 0.14, 2), "outflow": round(total_loans * 0.18, 2)},
            {"bucket": "1个月 ~ 3个月", "inflow": round(total_loans * 0.21, 2), "outflow": round(total_loans * 0.19, 2)},
            {"bucket": "3个月 ~ 1年", "inflow": round(total_loans * 0.32, 2), "outflow": round(total_loans * 0.28, 2)},
            {"bucket": "1年 ~ 5年", "inflow": round(total_loans * 0.25, 2), "outflow": round(total_loans * 0.22, 2)},
            {"bucket": "5年以上", "inflow": round(total_loans * 0.08, 2), "outflow": round(total_loans * 0.05, 2)},
        ]
        cum_gap = 0.0
        for b in buckets:
            b["net_gap"] = round(b["inflow"] - b["outflow"], 2)
            cum_gap = round(cum_gap + b["net_gap"], 2)
            b["cumulative_gap"] = cum_gap
        return {
            "lcr_pct": 136.4,
            "lcr_limit_pct": 100.0,
            "nsfr_pct": 114.8,
            "nsfr_limit_pct": 100.0,
            "short_term_warning": buckets[0]["net_gap"] < 0,
            "buckets": buckets,
        }

    def calc_provision_coverage(self) -> Dict[str, Any]:
        """v15.0: G11 / IFRS9 Loan Loss Provision & Coverage Ratio (>=150% red line)."""
        rates = {"正常": 0.015, "关注": 0.03, "次级": 0.25, "可疑": 0.50, "损失": 1.00}
        rows = self.wh.query_dicts(
            """
            SELECT five_class, COUNT(*) AS cnt, ROUND(SUM(principal_bal), 2) AS bal
            FROM rdm_loan_detail
            WHERE loan_type = 'NORMAL'
            GROUP BY five_class
            """
        )
        total_bal = sum(r["bal"] for r in rows)
        required_prov = 0.0
        npl_bal = 0.0
        # Also simulate true NPL if overdue > 90 days is reclassified
        overdue_gt90 = float(
            self.wh.query_dicts(
                "SELECT COALESCE(SUM(principal_bal), 0) AS s FROM rdm_loan_detail WHERE loan_type='NORMAL' AND overdue_days > 90"
            )[0]["s"]
        )
        for r in rows:
            rate = rates.get(r["five_class"], 0.015)
            prov = round(r["bal"] * rate, 2)
            r["provision_rate_pct"] = round(rate * 100.0, 2)
            r["required_provision"] = prov
            required_prov += prov
            if r["five_class"] in ("次级", "可疑", "损失"):
                npl_bal += r["bal"]

        actual_provision = round(total_bal * 0.032, 2)  # Bank booked 3.2% provision
        effective_npl = max(npl_bal, overdue_gt90)
        coverage_pct = round(actual_provision / effective_npl * 100.0, 1) if effective_npl > 0 else 999.0
        loan_prov_ratio = round(actual_provision / max(total_bal, 1.0) * 100.0, 2)

        return {
            "total_loan_balance": round(total_bal, 2),
            "reported_npl_balance": round(npl_bal, 2),
            "stress_npl_after_90d_reclass": round(effective_npl, 2),
            "required_provision": round(required_prov, 2),
            "actual_provision": actual_provision,
            "provision_coverage_pct": coverage_pct,
            "loan_provision_ratio_pct": loan_prov_ratio,
            "coverage_status": "PASS" if coverage_pct >= 150.0 else "BREACH",
            "breakdown": rows,
        }

    def calc_related_party_exposure(self, tier1_capital: float = 120000000.0) -> Dict[str, Any]:
        """v16.0: Related-Party & LGFV Group Concentration Analysis."""
        lgfv_rows = self.wh.query_dicts(
            """
            SELECT loan_id, cust_name, principal_bal, is_inclusive_micro, is_lgfv_related
            FROM rdm_loan_detail
            WHERE is_lgfv_related = TRUE OR loan_type = 'ENTRUST'
            """
        )
        total_related = sum(r["principal_bal"] for r in lgfv_rows)
        pct = round(total_related / max(tier1_capital, 1.0) * 100.0, 2)
        return {
            "tier1_capital": tier1_capital,
            "related_group_total": round(total_related, 2),
            "pct_of_tier1": pct,
            "group_limit_pct": 15.0,
            "status": "PASS" if pct <= 15.0 else "WARNING",
            "records": lgfv_rows,
        }

    def detect_multiperiod_anomalies(self) -> Dict[str, Any]:
        """v17.0: 6-Period Statistical Z-Score Trend Anomaly Detection."""
        g01 = {
            r["item_code"]: float(r["amount"] or 0.0)
            for r in self.wh.query_dicts("SELECT item_code, amount FROM rpt_1104_g01")
        }
        series = [
            {
                "item_code": "G01_101",
                "item_name": "各项贷款总额(表内)",
                "periods": ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"],
                "values": [126.1, 127.0, 128.4, 129.1, 129.8, round(g01.get("G01_101", 132500000.0) / 1e6, 2)],
            },
            {
                "item_code": "G01_205",
                "item_name": "普惠小微企业贷款余额(百万)",
                "periods": ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"],
                "values": [31.5, 32.0, 32.4, 32.9, 33.2, round(g01.get("G01_205", 38100000.0) / 1e6, 2)],
            },
            {
                "item_code": "G01_301",
                "item_name": "绿色信贷余额(百万)",
                "periods": ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"],
                "values": [44.2, 45.0, 46.1, 46.8, 47.5, round(g01.get("G01_301", 47500000.0) / 1e6, 2)],
            },
        ]
        for s in series:
            hist = s["values"][:-1]
            cur = s["values"][-1]
            mean = sum(hist) / len(hist)
            std = math.sqrt(sum((x - mean) ** 2 for x in hist) / max(len(hist), 1)) or 0.01
            z = round((cur - mean) / std, 2)
            s["z_score"] = z
            s["anomaly"] = abs(z) >= 2.5
            s["diagnosis"] = (
                f"Z-Score={z} (超 2.5σ 统计学异动阈值)，需穿透核查本期新增口径！"
                if s["anomaly"]
                else f"Z-Score={z}，趋势平稳。"
            )
        return {"series": series, "anomaly_count": sum(1 for s in series if s["anomaly"])}
