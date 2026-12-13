from __future__ import annotations

from typing import Any, Dict, List

from app.core.state_store import StateStore


DEFAULT_CUTOVER_STEPS: List[Dict[str, Any]] = [
    {"id": "CUT-01", "phase": "T-3 天 · 封板与备份", "title": "冻结 IT-Mapping 与 RDM 增量 DDL 变更单，完成 UAT 最终并行比对签字", "owner": "PMO / 实施顾问", "est_min": 60, "done": True},
    {"id": "CUT-02", "phase": "T-1 天 · 环境预检", "title": "通过 AI SSH 远程部署智能体探测生产主机磁盘/内存/端口及 Flyway 校验和", "owner": "运维工程师 (A13)", "est_min": 30, "done": True},
    {"id": "CUT-03", "phase": "割接窗口 00:00", "title": "全量备份现网报送平台制品与 RDM 规则库快照至 /data/backup", "owner": "行方科技部", "est_min": 20, "done": False},
    {"id": "CUT-04", "phase": "割接窗口 00:30", "title": "经行方科技部审批人 HITL 签批后，执行增量 DDL 迁移与滚动重启报送服务", "owner": "科技审批人 / A13", "est_min": 25, "done": False},
    {"id": "CUT-05", "phase": "割接窗口 01:30", "title": "执行冒烟健康检查、抽样跑批与总分试算核对确认零异常", "owner": "QA 测试 / A04", "est_min": 30, "done": False},
    {"id": "CUT-06", "phase": "T+1 首日报送验证", "title": "监控首日 T+1 调度跑批耗时，生成标准 EAST 5.0/1104 报文并归档审计账本", "owner": "项目总监 / PMO", "est_min": 45, "done": False},
]

SOP_PLAYBOOK: List[Dict[str, Any]] = [
    {
        "id": "SOP-01",
        "code": "EAST-ERR-1002",
        "category": "EAST 5.0 退回排查",
        "symptom": "报送报文提示“国民经济行业分类码为空或不在有效码表范围”",
        "cause": "源系统启用新版国标码（如 C3985）而 RDM 映射 CASE 分支未同步。",
        "resolution": "1. 在「监管码表字典」查询最新码值；2. 更新 IT-MAP-002；3. 经 HITL 签批重跑沙箱并复测报文质检。",
    },
    {
        "id": "SOP-02",
        "code": "EAST-ERR-2015",
        "category": "EAST 5.0 退回排查",
        "symptom": "文本字段包含非法分隔符 `|$|` 或换行符导致列数错位",
        "cause": "客户名称/合同备注存在回车换行或特殊符号未清洗。",
        "resolution": "在 ETL 加工层增加 `REGEXP_REPLACE(col, '[\\r\\n]+', ' ')` 并使用 v5.0 报文终极质检器 PKT-001 拦截。",
    },
    {
        "id": "SOP-03",
        "code": "1104-DIFF-301",
        "category": "跨制度勾稽排查",
        "symptom": "1104 G01 各项贷款总额与 EAST 5.0 贷款借据合计不平",
        "cause": "通常系表外委托贷款、贴现转贴现或已核销借据统计口径差异。",
        "resolution": "运行「09 跨监管制度校验」自动拆解 ENTRUST 委托贷款余额，确认差额精确相等后留痕解释。",
    },
    {
        "id": "SOP-04",
        "code": "GL-UNBAL-401",
        "category": "总分核对排查",
        "symptom": "总账表内外欠息科目与 RDM 欠息汇总不平",
        "cause": "IT-Mapping 仅映射了表内欠息 `on_bs_int_due` 而遗漏 `off_bs_int_due`。",
        "resolution": "运行「总分核对」定位科目差额，在归因穿透中应用 `IT-MAP-001` 修复补丁。",
    },
]


class CutoverRunbookManager:
    """Manages production cutover checklist persisted in SQLite + generates Word Cutover Runbook & SOP Playbook."""

    def __init__(self, state_store: StateStore) -> None:
        self.store = state_store
        self.steps: List[Dict[str, Any]] = self.store.get_kv("cutover_steps") or [dict(s) for s in DEFAULT_CUTOVER_STEPS]

    def _save(self) -> None:
        self.store.set_kv("cutover_steps", self.steps)

    def get_runbook(self) -> Dict[str, Any]:
        done_cnt = sum(1 for s in self.steps if s["done"])
        return {
            "total_steps": len(self.steps),
            "done_steps": done_cnt,
            "progress_pct": round(done_cnt / max(len(self.steps), 1) * 100.0, 1),
            "steps": self.steps,
            "sop_playbook": SOP_PLAYBOOK,
        }

    def toggle_step(self, step_id: str, done: bool) -> Dict[str, Any]:
        for s in self.steps:
            if s["id"] == step_id:
                s["done"] = done
                self._save()
                return self.get_runbook()
        raise KeyError(f"割接步骤不存在: {step_id}")

    def render_markdown(self) -> str:
        rb = self.get_runbook()
        lines = [
            "# 监管报送系统投产割接方案与应急回退手册 (Cutover Runbook)",
            f"- **当前割接准备度**：`{rb['progress_pct']}%`（已完成 {rb['done_steps']}/{rb['total_steps']} 项）",
            "",
            "## 一、分阶段投产割接检查清单",
            "| 编号 | 阶段 | 割接任务 | 责任人 | 预计耗时 | 状态 |",
            "| :--- | :--- | :--- | :--- | :-: | :-: |",
        ]
        for s in rb["steps"]:
            lines.append(f"| {s['id']} | {s['phase']} | {s['title']} | {s['owner']} | {s['est_min']}m | {'已完成' if s['done'] else '待执行'} |")
        lines.extend([
            "",
            "## 二、应急回退预案 (RTO < 5 分钟)",
            "1. 任意步骤失败或冒烟健康检查返回非 200 时，立即在 RegPilot 运维部署台点击 **「一键回滚」**；",
            "2. 自动恢复 `/data/backup` 历史制品软链并重启 `reg-reporting-engine.service`；",
            "3. 导出 SHA-256 哈希链审计证据报告留档复盘。",
        ])
        return "\n".join(lines)
