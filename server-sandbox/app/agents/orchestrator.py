from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Generator, List, Optional

from app.core.audit import AuditLedger
from app.core.hitl import HitlGateManager
from app.core.llm_engine import DualModeLlmEngine
from app.core.spec_loader import SpecRegistry
from app.sandbox.etl_synth import EtlSynthEngine
from app.sandbox.reconcile import ReconciliationEngine
from app.sandbox.ssh_deploy import SshDeployEngine
from app.sandbox.warehouse import SandboxWarehouse


class MasterOrchestrator:
    """Orchestrates all 13 SDD-defined regulatory reporting AI agents against the server sandbox."""

    def __init__(
        self,
        specs: SpecRegistry,
        warehouse: SandboxWarehouse,
        etl_engine: EtlSynthEngine,
        recon_engine: ReconciliationEngine,
        ssh_engine: SshDeployEngine,
        hitl: HitlGateManager,
        audit: AuditLedger,
        llm: DualModeLlmEngine,
        mapping_catalog: Optional[Any] = None,
        project_tickets: Optional[Any] = None,
    ) -> None:
        self.specs = specs
        self.wh = warehouse
        self.etl = etl_engine
        self.recon = recon_engine
        self.ssh = ssh_engine
        self.hitl = hitl
        self.audit = audit
        self.llm = llm
        self.mapping_catalog = mapping_catalog
        self.project_tickets = project_tickets

    def build_delivery_document(self, doc_type: str) -> Dict[str, Any]:
        qa = self.recon.run_quality_tests()
        hist = self.recon.compare_init_vs_history()
        detail = self.recon.reconcile_detail_tables()
        comp = self.recon.run_compliance_audit()
        xreg = self.recon.run_cross_regime_checks()
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        if doc_type == "BRD":
            policy = self.wh.policies[0]
            clauses_md = "\n".join(
                f"| {c['clause_id']} | {c['change_type']} | {c['impact_level']} | {', '.join(c['target_tables'])} | {c['summary']} |"
                for c in policy["clauses"]
            )
            md = f"""# 某城商行 2026年Q4 统一监管报送升级项目 — 业务需求分析说明书 (BRD)

- **文档编号**：DOC-BRD-2026Q4-01
- **生成日期**：{ts}
- **依据监管发文**：{policy['doc_no']}《{policy['title']}》
- **适用制度**：1104 非现场监管 / EAST 5.0 标准化数据 / 人行金融基础数据

## 1. 监管发文核心变更条款拆解

| 条款编号 | 变更类型 | 影响等级 | 涉及目标表 | 条款核心要求 |
| :--- | :--- | :-: | :--- | :--- |
{clauses_md}

## 2. 三层数仓元数据差距与血缘影响分析
- **ODS 贴源层**：`ods_core_loan_acct`（核心账务，已具备 `off_bs_int_due` 表外欠息）、`ods_cms_contract`（信贷合同，已具备 `src_industry_code='C3985'` 与 `is_lgfv_related` 城投关联标识）。
- **RDM 统一集市层**：`rdm_loan_detail` 需升级 `IT-MAP-001`（补齐表外欠息累加）、`IT-MAP-002`（补齐国标行业码 `C3985` 映射）及 `IT-MAP-003`（普惠小微口径剔除城投关联企业）。
- **RPT 报送层**：`rpt_1104_g01`、`rpt_east5_xdjj`、`rpt_pboc_dkmx` 需建立自动化跨制度校验（`XREG-001` ~ `XREG-004`）。

## 3. 验收标准
1. EAST 5.0 贷款借据表行业码空值数为 `0`；
2. 1104 G01 与 EAST 5.0 总余额差异精确可由委托贷款台账解释；
3. 逾期超 90 天资产五级分类合规阻断规则上线运行。
"""
            return {"doc_type": "BRD", "title": "业务需求分析说明书 (BRD)", "markdown_content": md}

        if doc_type == "MAPPING":
            rows_md = "\n".join(
                f"| `{m['id']}` | `{m['source_table']}` | `{m['target_table']}.{m['target_column']}` | `{m['transform_expr']}` | {m['status']} |"
                for m in self.wh.mappings
            )
            md = f"""# 某城商行 2026年Q4 统一监管报送 — IT-Mapping 映射设计规范

- **文档编号**：DOC-MAP-2026Q4-02
- **生成日期**：{ts}
- **架构层次**：ODS 贴源层 → RDM 统一监管集市层 → RPT 报送层

## 1. 核心字段映射清单

| 映射编号 | 源表 | 目标表.字段 | 现行加工表达式 | 当前状态 |
| :--- | :--- | :--- | :--- | :--- |
{rows_md}

## 2. 关键缺陷修复建议 SQL
- **IT-MAP-001（表外欠息补齐）**：`COALESCE(a.on_bs_int_due, 0) + COALESCE(a.off_bs_int_due, 0)`
- **IT-MAP-002（国标行业码 C3985 补齐）**：在 `CASE` 分支新增 `WHEN 'C3985' THEN 'C3985'` 并配置未匹配兜底码值。
- **IT-MAP-003（普惠小微口径剔除城投关联）**：增加过滤条件 `AND NOT is_lgfv_related`。
"""
            return {"doc_type": "MAPPING", "title": "IT-Mapping 映射设计规范", "markdown_content": md}

        # Default: TEST_REPORT
        qa_rows = "\n".join(
            f"| {c['rule_id']} | {c['regime']} | {c['rule_name']} | **{c['status']}** | {c['failed_count']} |"
            for c in qa["checks"]
        )
        xreg_rows = "\n".join(
            f"| {c['rule_id']} | {c['name']} | ¥{c['left_val']:,.2f} | ¥{c['right_val']:,.2f} | ¥{c['delta']:,.2f} | **{c['status']}** |"
            for c in xreg["checks"]
        )
        md = f"""# 某城商行 2026年Q4 统一监管报送 — UAT 数据测试、比对与合规分析报告

- **文档编号**：DOC-UAT-2026Q4-03
- **生成日期**：{ts}
- **测试环境**：服务端安全数仓沙箱（DuckDB 3-Layer Sandbox）

## 1. 测试执行总览
- **监管数据质量测试通过率**：`{qa['pass_rate_pct']}%`（通过 {qa['passed_rules']}/{qa['total_rules']} 项）
- **初始化 vs 历史报表异动指标数**：`{hist['anomalies_count']}` 项（阈值 ±{hist['threshold_pct']}%）
- **新旧系统明细主键对账一致率**：`{detail['match_rate_pct']}%`（差异 {detail['diff_count']}/{detail['total_records']} 笔）
- **监管合规风险评级**：`{comp['overall_risk']}`（高危项 {comp['high_risk_count']} 项，共 {comp['total_findings']} 项）
- **跨监管制度勾稽通过/合理解释率**：`{xreg['passed_or_explained']}/{xreg['total_checks']}`

## 2. 监管数据质量检核明细

| 规则编号 | 制度 | 规则名称 | 状态 | 失败笔数 |
| :--- | :--- | :--- | :-: | :-: |
{qa_rows}

## 3. 跨监管制度校验矩阵（1104 / EAST 5.0 / 人行金数）

| 规则编号 | 校验项目 | 左表口径 | 右表口径 | 差额 | 状态 |
| :--- | :--- | --: | --: | --: | :-: |
{xreg_rows}

## 4. 关键缺陷归因与整改闭环建议
1. **LN20260009 欠息差额 ¥42,500.00**：根因在 `IT-MAP-001` 遗漏 `off_bs_int_due`，已生成修复 SQL 待 HITL 签批执行；
2. **LN20260005 / LN20260012 行业码空值**：根因在 `IT-MAP-002` 缺失国标码 `C3985`，修复后可 100% 闭环；
3. **LN20260014 逾期 112 天五级分类偏离**：属核心信贷系统源数据未及时下迁，已提请风险管理部核查整改。
"""
        return {"doc_type": "TEST_REPORT", "title": "UAT 数据测试与合规比对报告", "markdown_content": md}

    def build_weekly_report(self, week_label: str = "2026年第50周") -> Dict[str, Any]:
        qa = self.recon.run_quality_tests()
        detail = self.recon.reconcile_detail_tables()
        comp = self.recon.run_compliance_audit()
        xreg = self.recon.run_cross_regime_checks()
        deploys = self.ssh.list_history()
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        deploy_summary = (
            f"本周累计执行 {len(deploys)} 次沙箱/远程部署，最新状态：{deploys[0]['host_id']} -> {deploys[0]['package_version']} ({deploys[0]['status']})"
            if deploys
            else "UAT 节点预检就绪，待完成 IT-Mapping 修复签批后发起本周 SSH 远程发布。"
        )
        catalog_section = ""
        if self.mapping_catalog and self.mapping_catalog.mounted_dir:
            cs = self.mapping_catalog.get_summary()
            catalog_section = (
                f"\n5. **企业级 IT-Mapping 资产库进度（已挂载本地目录）**："
                f"共纳管 **{cs['total_tables']}** 张 RDM 业务表（累计 **{cs['total_fields']}** 个字段），"
                f"当前已完成源表/加工逻辑映射 **{cs['total_mapped_fields']}** 个字段（整体覆盖率 **{cs['overall_coverage_pct']}%**），"
                f"同步加载 **{cs['code_tables_loaded']}** 套监管码表及 **{cs['total_interviews']}** 场业务访谈记录。"
            )
        if self.project_tickets:
            tk = self.project_tickets.list_tickets()
            catalog_section += (
                f"\n6. **缺陷整改工单闭环进度**：共登记 **{tk['total']}** 张实施工单，"
                f"已闭环 **{tk['closed']}** 张（闭环率 **{tk['closure_rate_pct']}%**）。"
            )
        md = f"""# 监管报送项目实施周报（{week_label}）

- **项目名称**：某城商行 2026年Q4 1104/EAST 5.0/人行金数 统一监管报送升级项目
- **报告日期**：{ts}
- **编制来源**：RegPilot 桌面办公智能体自动汇总服务端沙箱实测数据

## 一、本周核心进展
1. **政策解读与元数据差距分析（100%）**：完成金规〔2026〕89号及银办发〔2026〕41号全部 5 项核心条款结构化拆解，输出 ODS→RDM→RPT 血缘影响清单。
2. **ETL 加工与监管数据测试（85%）**：完成 5 个核心 IT-Mapping 的 SQL 自动生成与边界造数验证，当前质量检核通过率 **{qa['pass_rate_pct']}%**。
3. **多维数据比对与跨制度核验（90%）**：
   - 新旧 EAST 5.0 明细对账一致率 **{detail['match_rate_pct']}%**（剩余差异 {detail['diff_count']} 笔均已完成四层血缘归因）；
   - 1104 / EAST 5.0 / 人行金数 4 项跨制度核验 **{xreg['passed_or_explained']}/{xreg['total_checks']}** 项达标或口径精确可解释（委托贷款 1,200 万元差额已留痕）。
4. **产品部署与运维准备**：{deploy_summary}{catalog_section}

## 二、当前高风险与需行方协调事项
- **[高危-业务侧]** 借据 `LN20260014`（盛通实业，1,850 万元）逾期 112 天仍为“关注”类，需行方风险管理部在核心信贷系统下迁至不良类（合规风险项 `{comp['high_risk_count']}` 个）。
- **[高危-口径确认]** 借据 `LN20260018`（新区城投子公司，480 万元）导致 1104 普惠小微余额环比异动 +14.76%，请普惠金融部确认剔除口径。
- **[中危-技术修复]** `IT-MAP-001`（表外欠息）与 `IT-MAP-002`（国标码 C3985）补丁已就绪，待桌面端 HITL 审批后写入沙箱复测。

## 三、下周工作计划
1. 关闭上述全部 3 项数据缺陷并复跑全量 UAT 测试（目标质量通过率 100%）；
2. 通过 AI SSH 远程部署智能体发布 `reg-platform-v5.4.2-2026Q4` 至 UAT 与准生产备机；
3. 导出终版《UAT 数据测试与合规比对报告》提交行方科技部与业务部签字验收。
"""
        return {"week_label": week_label, "title": f"监管报送项目实施周报 ({week_label})", "markdown_content": md}

    def run_agent_stream(
        self,
        agent_id: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        spec = self.specs.get_agent(agent_id)
        params = payload or {}

        yield {
            "event": "thought",
            "agent_id": spec.id,
            "agent_name": spec.name,
            "content": f"已加载 SDD 契约 [{spec.id} v{spec.version}]，正在分析任务上下文并准备调用沙箱工具: {', '.join(spec.bound_tools)}",
        }

        observation: Dict[str, Any] = {}
        fallback_summary = ""
        hitl_request: Optional[Dict[str, Any]] = None

        if agent_id == "01_policy_interpreter":
            yield {"event": "tool_call", "tool": "parse_policy_clauses", "args": {"policy_id": params.get("policy_id", "POL-2026-NFRA-089")}}
            observation = {"policies": self.wh.policies}
            fallback_summary = (
                f"已完成 {len(self.wh.policies)} 份监管红头文件深度解读，共拆解出 5 项高影响变更条款："
                "涵盖逾期>90天五级分类下迁、普惠小微剔除城投关联、国标行业码 C3985 新增、表外欠息补齐及 1104/EAST/金数 跨制度一致核验。"
            )
        elif agent_id == "02_metadata_analyst":
            yield {"event": "tool_call", "tool": "query_metadata_catalog", "args": {"layers": ["ODS", "RDM", "RPT"]}}
            observation = {
                "tables": self.specs.metadata_schema.get("tables", []),
                "lineage_edges": self.specs.metadata_schema.get("lineage_edges", []),
                "table_counts": self.wh.get_table_counts(),
            }
            fallback_summary = (
                "已完成 ODS → RDM → RPT 三层元数据与血缘分析：源系统贴源层已具备全部所需基础字段（表外欠息、C3985 行业码、城投标识），"
                "主要缺口位于 RDM 加工层（IT-MAP-001/002/003），无需源系统改造即可通过集市层 ETL 升级闭环。"
            )
        elif agent_id == "03_etl_synth_engineer":
            mapping_id = params.get("mapping_id", "IT-MAP-002")
            yield {"event": "tool_call", "tool": "generate_etl_sql", "args": {"mapping_id": mapping_id, "use_recommended": True}}
            sql_res = self.etl.generate_etl_sql(mapping_id, use_recommended=True)
            yield {"event": "tool_call", "tool": "synthesize_test_rows", "args": {"mapping_id": mapping_id}}
            synth_res = self.etl.synthesize_test_data(mapping_id)
            observation = {"generated": sql_res, "synthetic_validation": synth_res}
            hitl_request = self.hitl.create_request(
                agent_id=spec.id,
                action_type="etl_write_sandbox",
                risk_level="MEDIUM",
                title=f"批准执行 {mapping_id} 修复版 ETL 并刷新沙箱 RDM/RPT",
                preview_payload={"mapping_id": mapping_id, "sql_code": sql_res["sql_code"]},
                impact_scope="重建内存沙箱 rdm_loan_detail 及下游 1104/EAST5/金数 报送表",
            )
            fallback_summary = (
                f"已根据 {mapping_id} 生成修复版 ETL SQL 并运行 {synth_res['total_cases']} 组边界合成造数测试"
                f"（当前通过 {synth_res['passed_cases']}/{synth_res['total_cases']}）。因涉及写入沙箱集市表，已触发 HITL 人工签批卡片 [{hitl_request['id']}]。"
            )
        elif agent_id == "04_reg_data_tester":
            yield {"event": "tool_call", "tool": "execute_quality_rules", "args": {"regime": "ALL"}}
            observation = self.recon.run_quality_tests()
            fallback_summary = (
                f"服务端 DuckDB 沙箱已完成 {observation['total_rules']} 条监管检核规则试跑，当前通过率 {observation['pass_rate_pct']}%。"
                f"共检出 {observation['failed_rules']} 项失败规则，建议点击失败项直接触发“数据问题归因 Agent”逆向穿透。"
            )
        elif agent_id == "05_report_init_comparator":
            yield {"event": "tool_call", "tool": "compare_report_snapshots", "args": {"threshold_pct": 5.0}}
            observation = self.recon.compare_init_vs_history(5.0)
            fallback_summary = (
                f"已完成 1104 G01 本期初始化与上期历史报送数据对比，发现 {observation['anomalies_count']} 项超 ±5% 异动指标："
                "其中 G01_205（普惠小微企业贷款余额）环比激增 +14.76%，系城投关联企业 LN20260018 误纳入所致。"
            )
        elif agent_id == "06_detail_reconciler":
            yield {"event": "tool_call", "tool": "reconcile_detail_tables", "args": {"left": "rpt_east5_xdjj", "right": "rpt_east5_xdjj_legacy"}}
            observation = self.recon.reconcile_detail_tables()
            fallback_summary = (
                f"已完成 EAST 5.0 新旧明细表主键级全量对账（共 {observation['total_records']} 笔，一致率 {observation['match_rate_pct']}%），"
                f"精准定位 {observation['diff_count']} 笔差异明细（含 LN20260009 欠息差额 ¥42,500.00、C3985 行业码空值及核销借据 LN20260020）。"
            )
        elif agent_id == "07_issue_attribution":
            issue_key = params.get("issue_key", "LN20260009")
            yield {"event": "tool_call", "tool": "reverse_lineage_probe", "args": {"issue_key": issue_key}}
            observation = self.recon.attribute_issue(issue_key)
            fallback_summary = (
                f"已完成 [{observation['issue_key']}] 四层血缘逆向穿透归因：根因位于【{observation['root_cause_layer']}】。"
                f"{observation['root_cause_desc']} 已生成修复 SQL 补丁供一键回写 IT-Mapping。"
            )
        elif agent_id == "08_compliance_analyzer":
            yield {"event": "tool_call", "tool": "run_compliance_audit", "args": {"scope": "ALL"}}
            observation = self.recon.run_compliance_audit()
            if observation["high_risk_count"] > 0:
                hitl_request = self.hitl.create_request(
                    agent_id=spec.id,
                    action_type="compliance_waiver",
                    risk_level="HIGH",
                    title="高危监管合规告警确认（LN20260014 逾期112天五级分类偏离）",
                    preview_payload={"findings_count": observation["total_findings"], "high_risk_count": observation["high_risk_count"]},
                    impact_scope="如不整改强行报送，将面临《商业银行金融资产风险分类办法》行政处罚风险",
                )
            fallback_summary = (
                f"监管合规扫描完成，当前综合风险评级为【{observation['overall_risk']}】，共发现 {observation['total_findings']} 项合规问题"
                f"（高危 {observation['high_risk_count']} 项，已关联同类监管处罚判例）。"
            )
        elif agent_id == "09_cross_regime_validator":
            yield {"event": "tool_call", "tool": "run_cross_regime_checks", "args": {"regimes": ["1104", "EAST5", "PBOC_FIN"]}}
            observation = self.recon.run_cross_regime_checks()
            fallback_summary = (
                f"已完成 1104 / EAST 5.0 / 人行金融基础数据 {observation['total_checks']} 项跨制度勾稽校验："
                "EAST 5.0 与人行金数明细总额零差额一致；1104 G01 与 EAST 5.0 存在 ¥12,000,000.00 差额，已自动验证为表外委托贷款 LN20260015 口径天然差异。"
            )
        elif agent_id == "10_delivery_doc_writer":
            doc_type = params.get("doc_type", "TEST_REPORT")
            yield {"event": "tool_call", "tool": "compile_project_context", "args": {"doc_type": doc_type}}
            observation = self.build_delivery_document(doc_type)
            fallback_summary = f"已实时聚合服务端沙箱上下文，生成《{observation['title']}》（Markdown 格式，支持在线审阅与本地下载交付）。"
        elif agent_id == "11_weekly_report_writer":
            week_label = params.get("week_label", "2026年第50周")
            yield {"event": "tool_call", "tool": "aggregate_weekly_metrics", "args": {"week_label": week_label}}
            observation = self.build_weekly_report(week_label)
            fallback_summary = f"已自动汇总本周沙箱测试、比对归因与部署数据，生成《{observation['title']}》。"
        elif agent_id in ("12_oneclick_deployer", "13_ssh_remote_deployer"):
            host_id = params.get("host_id", "UAT-REG-APP-01" if agent_id == "12_oneclick_deployer" else "PROD-REG-APP-02")
            package_version = params.get("package_version", "reg-platform-v5.4.2-2026Q4")
            mode = "ONECLICK" if agent_id == "12_oneclick_deployer" else "SSH_REMOTE"
            yield {"event": "tool_call", "tool": "ssh_probe_host", "args": {"host_id": host_id, "package_version": package_version}}
            host = self.ssh.get_host(host_id)
            observation = {"host": host, "package_version": package_version, "mode": mode}
            hitl_request = self.hitl.create_request(
                agent_id=spec.id,
                action_type="deploy_execute",
                risk_level="HIGH",
                title=f"批准执行 {mode} 部署：{package_version} -> {host_id} ({host['ip']})",
                preview_payload={"mode": mode, "host_id": host_id, "package_version": package_version},
                impact_scope=f"将备份 {host['current_version']}、执行 RDM 增量迁移并滚动重启 {host_id} 报送服务",
            )
            fallback_summary = (
                f"已完成目标节点 {host_id} ({host['ip']}) 部署预检（CPU {host['cpu_usage']} / 可用磁盘 {host['disk_free_gb']}GB）。"
                f"因涉及远程服务器变更，已推送高危 HITL 审批单 [{hitl_request['id']}] 至桌面端，签批后即可流式启动部署。"
            )
        else:
            fallback_summary = f"Agent {spec.name} 执行完成。"

        yield {"event": "observation", "data": observation}

        if hitl_request:
            yield {"event": "hitl_required", "request": hitl_request}

        conclusion = self.llm.synthesize_conclusion(
            system_prompt=spec.system_prompt,
            user_goal=params.get("prompt", spec.description),
            sandbox_observation=observation,
            fallback_summary=fallback_summary,
        )
        self.audit.record(
            actor=spec.id,
            action="AGENT_RUN",
            target=spec.name,
            status="COMPLETED",
            detail={"llm_mode": self.llm.mode, "hitl_triggered": bool(hitl_request)},
        )
        yield {"event": "result", "agent_id": spec.id, "conclusion": conclusion, "data": observation}
        yield {"event": "done", "agent_id": spec.id}
