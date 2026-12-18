"""Un « reset impossible » doit porter la cause entière, hôte injoignable compris (#48)."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent

#: La sortie de #48, telle que la console Rich la rend à 80 colonnes.
SORTIE_COUPEE = """\
Réinitialisation de l3-fs-readonly-recover
✘ cleanup.yaml a échoué pour l3-fs-readonly-recover (rc=4,
status=failed). Stats : {'skipped': {}, 'ok': {'alma-rhcsa-1.lab': 2}, 'dark':
{'alma-rhcsa-1.lab': 1}}
"""


def _charger_script() -> Any:
    """Charge `scripts/verify-solutions.py`, dont le nom n'est pas importable."""
    chemin = REPO / "scripts" / "verify-solutions.py"
    spec = importlib.util.spec_from_file_location("verify_solutions", chemin)
    assert spec and spec.loader, f"script illisible : {chemin}"
    module = importlib.util.module_from_spec(spec)
    sys.modules["verify_solutions"] = module
    spec.loader.exec_module(module)
    return module


def test_la_cause_garde_l_hote_injoignable() -> None:
    cause = _charger_script().cause_du_reset(SORTIE_COUPEE)
    assert "'dark': {'alma-rhcsa-1.lab': 1}" in cause, cause
    assert cause.startswith("✘ cleanup.yaml a échoué"), cause


def test_sans_marqueur_la_derniere_ligne_failed_et_la_suite() -> None:
    sortie = "début\nplaybook failed (rc=2)\ndétail utile\n"
    cause = _charger_script().cause_du_reset(sortie)
    assert cause == "playbook failed (rc=2) détail utile"


def test_sortie_vide() -> None:
    assert _charger_script().cause_du_reset("  \n") == "cause inconnue"


def test_dsoxlab_ne_coupe_plus_ses_lignes(monkeypatch: Any) -> None:
    """Le reset est lancé avec une largeur qui interdit la coupure de Rich."""
    module = _charger_script()
    vu: dict[str, Any] = {}

    def faux_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        vu.update(kwargs)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(module.subprocess, "run", faux_run)
    lab = type("LabFactice", (), {"id": "l3-fs-readonly-recover"})()
    assert module.reinitialiser(lab) == (True, "")
    assert int(vu["env"]["COLUMNS"]) >= 1000
