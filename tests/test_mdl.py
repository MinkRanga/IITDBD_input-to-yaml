"""Checks for the library and the motor MDL. Run with:  pytest test_mdl.py"""

from pathlib import Path

import pytest
import yaml

from mdl_library import Bearing, Frame, MDLError, Motor, Sensor, Shaft, load_mdl

ROOT = Path(__file__).resolve().parent.parent
MOTOR = ROOT / "datasets" / "cwru" / "motor_mdl.yaml"


@pytest.fixture
def mdl():
    return load_mdl(MOTOR)


def load_changed(tmp_path, change):
    """Load a copy of the motor MDL after `change` has edited its data."""
    data = yaml.safe_load(MOTOR.read_text(encoding="utf-8"))
    change(data)
    path = tmp_path / "changed.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return load_mdl(path)


# --- the motor MDL is what Phase 1 agreed

def test_nodes_and_classes(mdl):
    assert {tag: type(node) for tag, node in mdl.nodes.items()} == {
        "motor": Motor, "shaft": Shaft, "de_bearing": Bearing, "fe_bearing": Bearing,
        "frame": Frame, "de_accel": Sensor, "fe_accel": Sensor}


def test_model_numbers(mdl):
    known = {tag: node.id for tag, node in mdl.nodes.items() if node.id != "unknown"}
    assert known == {"de_bearing": "SKF 6205-2RS JEM", "fe_bearing": "SKF 6203-2RS JEM"}


def test_connections(mdl):
    assert len(mdl.edges) == 10
    assert set(mdl["motor"].connections()) == {"shaft", "de_bearing", "fe_bearing", "frame"}
    assert set(mdl["shaft"].connections()) == {"motor", "de_bearing", "fe_bearing"}
    assert set(mdl["frame"].connections()) == {
        "motor", "de_bearing", "fe_bearing", "de_accel", "fe_accel"}


@pytest.mark.parametrize("tag, inches", [
    ("de_bearing", (0.9843, 2.0472, 0.5906, 0.3126, 1.537)),
    ("fe_bearing", (0.6693, 1.5748, 0.4724, 0.2656, 1.122)),
])
def test_bearing_sizes_match_cwru(mdl, tag, inches):
    b = mdl[tag]
    stored = (b.inner_d_mm, b.outer_d_mm, b.width_mm, b.ball_d_mm, b.pitch_d_mm)
    assert stored == pytest.approx([x * 25.4 for x in inches], abs=1e-4)


@pytest.mark.parametrize("tag, inner, outer", [
    ("de_bearing", 5.4152, 3.5848),
    ("fe_bearing", 4.9469, 3.0530),
])
def test_ball_count_matches_cwru_multipliers(mdl, tag, inner, outer):
    assert mdl[tag].n_balls == pytest.approx(inner + outer, abs=0.001)


# --- mistakes in the YAML file are caught

@pytest.mark.parametrize("change, message", [
    (lambda d: d["nodes"][1].update({"class": "Shfat"}), "unknown class"),
    (lambda d: d["nodes"][2].update({"bal_d_mm": 8}), "no field bal_d_mm"),
    (lambda d: d["nodes"][2].update({"ball_d_mm": -8}), "positive number"),
    (lambda d: d["nodes"][2].update({"ball_d_mm": 50}), "smaller than pitch"),
    (lambda d: d["nodes"][2].update({"ball_d_mm": float("nan")}), "positive number"),
    (lambda d: d["nodes"][2].update({"n_balls": 9.5}), "whole number"),
    (lambda d: d["nodes"][2].update({"contact_deg": "zero"}), "must be a number"),
    (lambda d: d["nodes"][1].update({"class": ["Shaft"]}), "unknown class"),
    (lambda d: d["edges"].append({"from": "shaft", "to": ["frame"]}), "no node"),
    (lambda d: d["nodes"][0].update({"confidence": 1.5}), "between 0 and 1"),
    (lambda d: d["nodes"][0].pop("source"), "missing source"),
    (lambda d: d["nodes"][3].update({"tag": "de_bearing"}), "used twice"),
    (lambda d: d["edges"].append({"from": "shaft", "to": "gearbox"}), "no node 'gearbox'"),
    (lambda d: d["edges"].append({"from": "motor", "to": "shaft"}), "listed twice"),
    (lambda d: d["edges"].append({"from": "shaft", "to": "shaft"}), "joined to itself"),
])
def test_mistakes_are_caught(tmp_path, change, message):
    with pytest.raises(MDLError, match=message):
        load_changed(tmp_path, change)


def test_broken_yaml_is_reported(tmp_path):
    path = tmp_path / "broken.yaml"
    path.write_text("nodes: [", encoding="utf-8")
    with pytest.raises(MDLError, match="not valid YAML"):
        load_mdl(path)


def test_new_node_needs_only_yaml(tmp_path):
    """A new part of a known type is added without touching the library."""
    def add_base_sensor(data):
        data["nodes"].append({"tag": "ba_accel", "class": "Sensor", "id": "unknown",
                              "source": "test", "confidence": 0.9})
        data["edges"].append({"from": "frame", "to": "ba_accel"})

    assert load_changed(tmp_path, add_base_sensor)["ba_accel"].connections() == ["frame"]
