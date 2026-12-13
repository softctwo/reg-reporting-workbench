from __future__ import annotations

import csv
import io
import random
from typing import Any, Dict, List


INDUSTRY_CODES = ["C3910", "F5100", "E4810", "I6510", "A0110", "K7010", "C3985"]
SCALES = ["LARGE", "MID", "SMALL", "MICRO"]
FIVE_CLASSES = ["正常", "关注", "次级", "可疑", "损失"]


def generate_synthetic_dataset(
    model: str = "loan_detail",
    rows: int = 30,
    defect_rate_pct: float = 10.0,
    output_format: str = "csv",
) -> Dict[str, Any]:
    """Generates PII-safe synthetic banking regulatory test datasets with configurable defect injection."""
    n = max(5, min(rows, 500))
    rng = random.Random(20261213 + n)
    defect_prob = max(0.0, min(defect_rate_pct, 50.0)) / 100.0

    records: List[Dict[str, Any]] = []
    injected_defects = 0

    for i in range(1, n + 1):
        is_defect = rng.random() < defect_prob
        loan_id = f"SYN2026{i:05d}"
        cust_name = f"仿真脱敏企业_{i:04d}有限公司"
        scale = rng.choice(SCALES)
        bal = round(rng.uniform(500000.0, 25000000.0), 2)
        on_int = round(rng.uniform(0.0, 40000.0), 2) if rng.random() < 0.25 else 0.0
        off_int = round(rng.uniform(5000.0, 60000.0), 2) if (is_defect and i % 3 == 0) else 0.0
        overdue = rng.randint(95, 180) if (is_defect and i % 3 == 1) else (rng.randint(1, 30) if rng.random() < 0.1 else 0)
        five_cls = "关注" if (overdue > 90 and is_defect) else ("次级" if overdue > 90 else "正常")
        ind = "" if (is_defect and i % 3 == 2) else rng.choice(INDUSTRY_CODES)
        loan_type = "ENTRUST" if i % 15 == 0 else "NORMAL"

        if is_defect:
            injected_defects += 1

        records.append(
            {
                "loan_id": loan_id,
                "cust_name": cust_name,
                "cust_scale": scale,
                "principal_bal": bal,
                "on_bs_int_due": on_int,
                "off_bs_int_due": off_int,
                "overdue_days": overdue,
                "five_class": five_cls,
                "industry_code": ind,
                "loan_type": loan_type,
            }
        )

    if output_format == "sql":
        lines = ["-- RegPilot 仿真脱敏造数脚本 (可直接导入 SIT/UAT 沙箱库)"]
        for r in records:
            ind_val = f"'{r['industry_code']}'" if r["industry_code"] else "NULL"
            lines.append(
                f"INSERT INTO rdm_loan_detail (loan_id, cust_name, cust_scale, principal_bal, total_int_due, overdue_days, five_class, industry_code, loan_type) "
                f"VALUES ('{r['loan_id']}', '{r['cust_name']}', '{r['cust_scale']}', {r['principal_bal']}, {round(r['on_bs_int_due'] + r['off_bs_int_due'], 2)}, {r['overdue_days']}, '{r['five_class']}', {ind_val}, '{r['loan_type']}');"
            )
        content = "\n".join(lines) + "\n"
        filename = f"RegPilot_Synth_{model}_{n}rows.sql"
    else:
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(records[0].keys()))
        writer.writeheader()
        writer.writerows(records)
        content = buf.getvalue()
        filename = f"RegPilot_Synth_{model}_{n}rows.csv"

    return {
        "model": model,
        "rows_generated": n,
        "injected_defects": injected_defects,
        "format": output_format,
        "filename": filename,
        "preview": records[:8],
        "content": content,
    }
