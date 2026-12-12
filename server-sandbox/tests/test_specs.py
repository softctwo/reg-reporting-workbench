from __future__ import annotations

from pathlib import Path
import pytest

from app.core.spec_loader import SpecRegistry

SPECS_DIR = Path(__file__).resolve().parents[2] / "specs"


def test_load_all_13_agent_specs():
    registry = SpecRegistry.load(SPECS_DIR)
    agents = registry.list_agents()
    assert len(agents) == 13
    ids = [a.id for a in agents]
    assert "01_policy_interpreter" in ids
    assert "03_etl_synth_engineer" in ids
    assert "09_cross_regime_validator" in ids
    assert "12_oneclick_deployer" in ids
    assert "13_ssh_remote_deployer" in ids


def test_hitl_gates_match_spec():
    registry = SpecRegistry.load(SPECS_DIR)
    hitl_ids = {a.id for a in registry.list_agents() if a.hitl_required}
    assert hitl_ids == {
        "03_etl_synth_engineer",
        "08_compliance_analyzer",
        "12_oneclick_deployer",
        "13_ssh_remote_deployer",
    }


def test_domain_specs_loaded():
    registry = SpecRegistry.load(SPECS_DIR)
    layers = [layer["code"] for layer in registry.metadata_schema["layers"]]
    assert layers == ["ODS", "RDM", "RPT"]
    assert len(registry.cross_regime_rules) >= 4
