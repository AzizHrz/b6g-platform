"""CT-06 (jumeau réel, expérience digital-twin) : le service I-06 calibré par Sionna respecte le contrat.

Même propriété que le mock (whatif valide pour les 5 snapshots, plus de débit -> moins de latence), mais sur
`intelligence.services.twin` qui remplace `mocks.intelligence.mock_twin`. Le service ne charge pas Sionna
(il lit la calibration précalculée `calibration.yaml`), donc ce test tourne dans la .venv du dépôt.
"""
import pytest
from b6g_common import errors
from fastapi.testclient import TestClient

from intelligence.services.twin.app import create_app
from mocks.intelligence.mock_decision import decide

from ..conftest import H

pytestmark = pytest.mark.ct


@pytest.fixture(scope="module")
def twin():
    return TestClient(create_app())


def test_cinq_snapshots(twin, snapshots):
    assert len(snapshots) == 5
    for name, snap in snapshots.items():
        actions = decide(snap, "qos-tree")["actions"]
        r = twin.post("/v1/whatif", json={"snapshot": snap, "actions": actions, "horizon_s": 60}, headers=H)
        assert r.status_code == 200, (name, r.text)
        assert errors(r.json(), "whatif-response") == [], name


def test_plus_de_debit_moins_de_latence(twin, snapshots):
    snap = snapshots["snapshot_incident"]
    act = {"type": "slice.bandwidth", "target": "v2x", "params": {"rate_mbps": 40}, "reason": "test contrat"}
    p = twin.post("/v1/whatif", json={"snapshot": snap, "actions": [act]}, headers=H).json()
    assert p["predicted"]["slices"]["v2x"]["latency_ms_p95"] < snap["slices"]["v2x"]["latency_ms_p95"]


def test_etat_et_requete_invalide(twin):
    st = twin.get("/v1/state").json()
    assert "calibration_error_pct" in st and "synced_at" in st
    assert twin.post("/v1/whatif", json={"actions": []}, headers=H).status_code == 400
