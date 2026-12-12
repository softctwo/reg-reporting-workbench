from __future__ import annotations

from typing import Any, Dict, Generator, List, Optional

from app.agents.orchestrator import MasterOrchestrator


DAG_NODES: List[Dict[str, Any]] = [
    {"step": 1, "stage": "01 需求分析", "agent_id": "01_policy_interpreter", "label": "监管发文解读", "hitl": False},
    {"step": 2, "stage": "01 需求分析", "agent_id": "02_metadata_analyst", "label": "元数据与血缘分析", "hitl": False},
    {"step": 3, "stage": "02 研发测试", "agent_id": "03_etl_synth_engineer", "label": "ETL 生成与造数验证", "hitl": True},
    {"step": 4, "stage": "02 研发测试", "agent_id": "04_reg_data_tester", "label": "监管数据质量测试", "hitl": False},
    {"step": 5, "stage": "03 比对归因", "agent_id": "05_report_init_comparator", "label": "初始化 vs 历史比对", "hitl": False},
    {"step": 6, "stage": "03 比对归因", "agent_id": "06_detail_reconciler", "label": "明细主键对账分析", "hitl": False},
    {"step": 7, "stage": "03 比对归因", "agent_id": "07_issue_attribution", "label": "四层血缘根因归因", "hitl": False},
    {"step": 8, "stage": "03 合规校验", "agent_id": "08_compliance_analyzer", "label": "监管数据合规扫描", "hitl": True},
    {"step": 9, "stage": "03 合规校验", "agent_id": "09_cross_regime_validator", "label": "跨监管制度勾稽校验", "hitl": False},
    {"step": 10, "stage": "04 交付部署", "agent_id": "10_delivery_doc_writer", "label": "交付文档自动汇编", "hitl": False},
    {"step": 11, "stage": "04 交付部署", "agent_id": "11_weekly_report_writer", "label": "项目周报自动汇总", "hitl": False},
    {"step": 12, "stage": "04 交付部署", "agent_id": "13_ssh_remote_deployer", "label": "AI SSH 远程部署预检", "hitl": True},
]


class PolicyToDeployDagEngine:
    """Orchestrates end-to-end Policy-to-Deploy multi-agent pipeline with optional HITL pause gates."""

    def __init__(self, orchestrator: MasterOrchestrator) -> None:
        self.orch = orchestrator

    def get_definition(self) -> Dict[str, Any]:
        return {
            "pipeline_id": "policy-to-deploy-v2",
            "name": "监管发文 → 元数据 → ETL造数 → 测试比对归因 → 合规跨制度 → 交付部署 端到端 DAG 流水线",
            "nodes": DAG_NODES,
        }

    def run_stream(
        self,
        start_step: int = 1,
        pause_on_hitl: bool = True,
        mapping_id: str = "IT-MAP-002",
        host_id: str = "PROD-REG-APP-02",
    ) -> Generator[Dict[str, Any], None, None]:
        for node in DAG_NODES:
            if node["step"] < start_step:
                continue
            yield {
                "event": "dag_node_start",
                "step": node["step"],
                "agent_id": node["agent_id"],
                "label": node["label"],
                "stage": node["stage"],
            }

            payload: Dict[str, Any] = {}
            if node["agent_id"] == "03_etl_synth_engineer":
                payload["mapping_id"] = mapping_id
            elif node["agent_id"] == "07_issue_attribution":
                payload["issue_key"] = "LN20260009"
            elif node["agent_id"] == "13_ssh_remote_deployer":
                payload["host_id"] = host_id

            conclusion = ""
            hitl_req: Optional[Dict[str, Any]] = None

            for evt in self.orch.run_agent_stream(node["agent_id"], payload):
                if evt.get("event") == "hitl_required":
                    hitl_req = evt.get("request")
                elif evt.get("event") == "result":
                    conclusion = evt.get("conclusion", "")

            if hitl_req and pause_on_hitl:
                yield {
                    "event": "dag_paused_hitl",
                    "step": node["step"],
                    "agent_id": node["agent_id"],
                    "label": node["label"],
                    "conclusion": conclusion,
                    "hitl_request": hitl_req,
                    "next_step": node["step"] + 1,
                }
                return

            yield {
                "event": "dag_node_done",
                "step": node["step"],
                "agent_id": node["agent_id"],
                "label": node["label"],
                "conclusion": conclusion,
                "hitl_request": hitl_req,
            }

        yield {"event": "dag_complete", "message": "Policy-to-Deploy 全链路 12 节点多 Agent 编排流水线执行完成！"}
