from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_v9_delivery_batch_lifecycle_evidence_retest_and_export(tmp_path: Path):
    client = TestClient(create_app(db_path=tmp_path / "v9.db"))

    # 1. List pre-seeded batches
    batches = client.get("/api/batches").json()["batches"]
    assert len(batches) >= 2
    assert batches[0]["batch_id"] == "BATCH-G01-V2"

    # 2. Fetch batch detail & verify B01-0110 货币资金 evidence
    b = client.get("/api/batches/BATCH-G01-V2").json()
    cash = next(i for i in b["items"] if i["code"] == "B01-0110")
    assert cash["diff_amount"] == -50000.0
    assert "在途资金" in cash["possible_cause"]
    assert cash["linked_ticket"]["id"] == "ISS-3842"

    # 3. Mark item resolved -> resolution rate increases
    before_rate = b["metrics"]["resolution_rate_pct"]
    after = client.post("/api/batches/BATCH-G01-V2/items/IT-02/status", json={"status": "已解决"}).json()
    assert after["metrics"]["resolution_rate_pct"] > before_rate

    # 4. Trigger retest V3 -> version increments & history grows
    v3 = client.post("/api/batches/BATCH-G01-V2/retest").json()
    assert "V3" in v3["version"]
    assert len(v3["retest_history"]) == 3

    # 5. Export batch Excel (.xlsx)
    xlsx = client.get("/api/batches/BATCH-G01-V2/export.xlsx")
    assert xlsx.status_code == 200
    assert xlsx.content[:4] == b"PK\x03\x04"

    # 6. Create new batch
    nb = client.post("/api/batches", json={"name": "人行金数贷款明细核对 V1", "regime": "PBOC_FIN", "report_period": "2026-12-31"}).json()
    assert nb["name"] == "人行金数贷款明细核对 V1"
