# Équipe 2 — simulation et jumeau par Sionna (ateliers 15, 19, 20). Réalisme : SIMULÉ.
# Environnement Python SÉPARÉ (lourd : PyTorch + Mitsuba) hors du dépôt : ~/b6g-sim/sionna-venv.
SIONNA_VENV := $(HOME)/b6g-sim/sionna-venv
SIONNA      := $(SIONNA_VENV)/bin/python

.PHONY: sionna-setup sim-rem sim-handover sim-isac twin-calibrate twin-sync twin-fidelity a20-fidelity up-twin stop-twin

# Création de l'environnement Sionna séparé (voir intelligence/README.md)
sionna-setup:
	bash intelligence/install_sionna.sh

# Atelier 15 — carte radio (REM) Sionna RT puis campagnes de handover
sim-rem:
	$(SIONNA) intelligence/sim/handover/rem_sionna.py
sim-handover:
	$(BIN)/python intelligence/sim/handover/handover_sim.py

# Atelier 19 — radar OFDM ISAC Sionna puis classifieur véhicule/piéton
sim-isac:
	$(SIONNA) intelligence/isac/isac_sim.py
	$(SIONNA) intelligence/isac/classifier.py

# Atelier 20 — calibration radio du jumeau par Sionna, recalage, fidélité
twin-calibrate:
	$(SIONNA) intelligence/twin/calibrate_sionna.py
twin-sync:
	$(BIN)/python intelligence/twin/sync.py
twin-fidelity:
	$(BIN)/python experiments/digital-twin/run.py

# Ancien nom, conservé comme alias
a20-fidelity: twin-fidelity

# Service Jumeau I-06 réel (remplace mock_twin) sur :8091 — ne charge pas Sionna (lit calibration.yaml)
up-twin:
	@mkdir -p .run
	$(BIN)/uvicorn intelligence.services.twin.app:app --port 8091 > .run/twin_sionna.log 2>&1 & echo $$! > .run/twin_sionna.pid
	@sleep 2; curl -s http://127.0.0.1:8091/v1/health; echo "  (jumeau Sionna I-06 sur :8091)"
stop-twin:
	@if [ -f .run/twin_sionna.pid ]; then kill $$(cat .run/twin_sionna.pid) 2>/dev/null; rm -f .run/twin_sionna.pid; fi; echo "Jumeau arrêté"
