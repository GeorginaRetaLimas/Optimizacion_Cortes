"""Caso maestro del prototipo físico: la web debe reproducir EXACTAMENTE la
corrida congelada (IDs, coordenadas, rotaciones, retazos, secuencia y métricas)
con varias semillas, y el verificador independiente debe aprobarla."""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # optimizacion_cortes/
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(ROOT, "demo"))

import preparar_demo  # noqa: E402

FROZEN = os.path.join(REPO, "doc", "evidencia", "caso_maestro")


def _frozen(label):
    with open(os.path.join(FROZEN, f"{label}_firma.json"), encoding="utf-8") as f:
        return json.load(f)


def test_master_case_matches_frozen_plan(tmp_path):
    _, runs = preparar_demo.build(str(tmp_path / "demo.db"), "corrida2")
    for label in ("C-0001", "C-0002"):
        assert json.loads(json.dumps(preparar_demo.signature(runs[label]))) == _frozen(label), label
    assert runs["C-0002"]["hojas"][0]["codigo"] == "RZ-C-0001-001"  # reutiliza el retazo de C-0001


@pytest.mark.parametrize("seed", [1, 2, 3, 99])
def test_master_case_does_not_depend_on_one_seed(tmp_path, seed, monkeypatch):
    with open(os.path.join(ROOT, "demo", "caso_maestro", "parametros.json"), encoding="utf-8") as f:
        params = json.load(f)
    params["semilla"] = seed
    real_open = open

    def fake_open(path, *a, **k):  # mismo caso, otra semilla
        if str(path).endswith("parametros.json"):
            import io
            return io.StringIO(json.dumps(params))
        return real_open(path, *a, **k)

    monkeypatch.setattr("builtins.open", fake_open)
    _, runs = preparar_demo.build(str(tmp_path / "demo.db"), "corrida1")
    monkeypatch.undo()
    assert json.loads(json.dumps(preparar_demo.signature(runs["C-0001"]))) == _frozen("C-0001")


def test_independent_verifier_passes():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "demo", "verificar_caso_maestro.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "comparaciones mano-web correctas" in r.stdout


def test_demo_script_refuses_real_database():
    with pytest.raises(SystemExit):
        preparar_demo.safe_db_path(os.path.join(ROOT, "backend", "data", "cortes.db"))
    with pytest.raises(SystemExit):
        preparar_demo.safe_db_path("/tmp/produccion.db")
