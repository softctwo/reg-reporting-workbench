from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import BaseModel, Field


class AgentSpec(BaseModel):
    id: str
    name: str
    group: str
    phase_label: str
    version: str = "1.0.0"
    hitl_required: bool = False
    hitl_action_type: Optional[str] = None
    description: str
    system_prompt: str
    input_schema: Dict[str, Any] = Field(default_factory=dict)
    output_schema: Dict[str, Any] = Field(default_factory=dict)
    bound_tools: List[str] = Field(default_factory=list)
    raw_yaml: str = ""


class SpecRegistry:
    def __init__(
        self,
        agents: Dict[str, AgentSpec],
        metadata_schema: Dict[str, Any],
        cross_regime_rules: List[Dict[str, Any]],
        raw_domain_yamls: Dict[str, str],
    ) -> None:
        self._agents = agents
        self.metadata_schema = metadata_schema
        self.cross_regime_rules = cross_regime_rules
        self.raw_domain_yamls = raw_domain_yamls

    @classmethod
    def load(cls, specs_dir: Path) -> "SpecRegistry":
        agents_dir = specs_dir / "agents"
        domain_dir = specs_dir / "domain"

        agents: Dict[str, AgentSpec] = {}
        for path in sorted(agents_dir.glob("*.yaml")):
            raw_text = path.read_text(encoding="utf-8")
            data = yaml.safe_load(raw_text) or {}
            spec = AgentSpec(**data, raw_yaml=raw_text)
            agents[spec.id] = spec

        meta_path = domain_dir / "metadata_schema.yaml"
        meta_raw = meta_path.read_text(encoding="utf-8")
        metadata_schema = yaml.safe_load(meta_raw) or {}

        xreg_path = domain_dir / "cross_regime_rules.yaml"
        xreg_raw = xreg_path.read_text(encoding="utf-8")
        xreg_data = yaml.safe_load(xreg_raw) or {}

        return cls(
            agents=agents,
            metadata_schema=metadata_schema,
            cross_regime_rules=xreg_data.get("rules", []),
            raw_domain_yamls={
                "metadata_schema.yaml": meta_raw,
                "cross_regime_rules.yaml": xreg_raw,
            },
        )

    def list_agents(self) -> List[AgentSpec]:
        return [self._agents[k] for k in sorted(self._agents.keys())]

    def get_agent(self, agent_id: str) -> AgentSpec:
        if agent_id not in self._agents:
            raise KeyError(f"Unknown agent spec: {agent_id}")
        return self._agents[agent_id]
