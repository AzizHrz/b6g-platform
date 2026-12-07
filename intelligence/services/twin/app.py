"""Service Jumeau numérique (I-06), W2.3 / atelier 20 — remplace `mocks.intelligence.mock_twin`.

Même contrat I-06 (`contracts/openapi/twin.yaml`), même port 8091. Le cœur de prédiction est le modèle de
file calibré par Sionna (`intelligence/twin/model.py` + `calibration.yaml`). Réalisme : SIMULÉ.

    uvicorn intelligence.services.twin.app:app --port 8091
"""
from __future__ import annotations

import json
from pathlib import Path

from b6g_common import errors, now_iso
from b6g_common import scenario as scn
from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse

from intelligence.twin.model import load_calibration, whatif

# État de synchronisation produit par intelligence/twin/sync.py (recalage sur Prometheus, T20.2).
_SYNC_STATE = Path(__file__).resolve().parent / "sync_state.json"


def _state() -> dict:
    """Synchronisation et erreur de calibration (I-06 /state)."""
    calib = load_calibration()
    out = {"synced_at": now_iso(), "calibration_error_pct": None,
           "mode": "sionna", "calibration_source": calib.get("source", "inconnue")}
    if _SYNC_STATE.exists():
        try:
            s = json.loads(_SYNC_STATE.read_text(encoding="utf-8"))
            out["synced_at"] = s.get("synced_at", out["synced_at"])
            out["calibration_error_pct"] = s.get("calibration_error_pct")
        except (ValueError, OSError):
            pass
    return out


def create_app() -> FastAPI:
    sc = scn.default()
    calib = load_calibration()
    app = FastAPI(title="B6G Jumeau numérique (I-06)", version="1.0.0")

    @app.get("/v1/health")
    def health():
        return {"status": "ok"}

    @app.get("/v1/state")
    def state():
        return _state()

    @app.post("/v1/whatif")
    async def whatif_ep(request: Request, x_b6g_caller: str | None = Header(None)):
        try:
            body = await request.json()
        except ValueError:
            body = None
        errs = errors(body, "whatif-request") if body is not None else ["JSON invalide"]
        if errs:
            return JSONResponse({"type": "https://b6g.local/problems/400",
                                 "title": "WhatIfRequest invalide", "status": 400,
                                 "detail": " ; ".join(errs[:5])}, status_code=400,
                                media_type="application/problem+json")
        return whatif(body["snapshot"], body["actions"], body.get("horizon_s", 60), sc, calib)

    return app


app = create_app()
