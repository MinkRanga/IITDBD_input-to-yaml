"""Checks for generate_yaml.py. Run with:  python -m pytest

Needs:  python -m pip install -r requirements.txt
"""

from pathlib import Path

import pytest
import yaml

from generate_yaml import generate, main
from mdl_library import MDLError

ROOT = Path(__file__).resolve().parent.parent
CWRU = ROOT / "datasets" / "cwru"

NODES = CWRU / "nodes.csv"
EDGES = CWRU / "edges.csv"


def data(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


@pytest.mark.parametrize("inputs", [
    [NODES, EDGES],
    [CWRU / "motor_input.docx"],
    [CWRU / "motor_input.pdf"],
], ids=["csv", "word", "pdf"])
def test_every_format_gives_the_same_motor(tmp_path, inputs):
    generate(inputs, tmp_path / "out.yaml", "CWRU test motor")
    assert data(tmp_path / "out.yaml") == data(CWRU / "motor_mdl.yaml")


@pytest.mark.parametrize("old, new, message", [
    (",1772,", ",fast,", "must be a number"),
    (",1772,", ",nan,", "must be a number"),
    ("6205,9,", "6205,9.5,", "whole number"),
    ("shaft,Shaft", "shaft,Shfat", "unknown class"),
    ('"', "", "more cells than columns"),
])
def test_mistake_leaves_old_file_alone(tmp_path, old, new, message):
    bad, out = tmp_path / "bad.csv", tmp_path / "out.yaml"
    bad.write_text(NODES.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    out.write_text("old", encoding="utf-8")
    with pytest.raises(MDLError, match=message):
        generate([bad, EDGES], out)
    assert out.read_text(encoding="utf-8") == "old"
    assert len(list(tmp_path.iterdir())) == 2


def test_other_file_types_are_refused(tmp_path):
    with pytest.raises(MDLError, match="cannot read this file type"):
        generate([tmp_path / "motor.txt"], tmp_path / "out.yaml")


def test_missing_edges_table_is_reported(tmp_path):
    with pytest.raises(MDLError, match="no edges table"):
        generate([NODES], tmp_path / "out.yaml")


def test_command_line(tmp_path, capsys):
    out = tmp_path / "out.yaml"
    assert main([str(NODES), str(EDGES), str(out), "My motor"]) == 0
    assert data(out)["name"] == "My motor"
    assert main([str(tmp_path / "none.csv"), str(out)]) == 1
    assert "file not found" in capsys.readouterr().err


def test_forgotten_output_does_not_overwrite_an_input(tmp_path):
    edges = tmp_path / "edges.csv"
    edges.write_bytes(EDGES.read_bytes())
    assert main([str(NODES), str(edges)]) == 2
    assert edges.read_bytes() == EDGES.read_bytes()
