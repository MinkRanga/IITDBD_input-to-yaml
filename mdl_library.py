"""MDL library: what each type of machine part is, and how a machine is loaded.

The library (this file) defines the TYPES of parts. The machine itself is
described in a YAML file, such as motor_mdl.yaml.

    from mdl_library import load_mdl
    mdl = load_mdl("motor_mdl.yaml")
    mdl["de_bearing"].id          # 'SKF 6205-2RS JEM'

Run this file directly to print a summary of motor_mdl.yaml.

Conventions
- Lengths are in mm, speed in rpm, power in kW.
- None means "not known". Values are never guessed.
- Edges have no function yet. Their names and equations come in Phase 4.
"""

import math
from dataclasses import dataclass, field, fields
from pathlib import Path

import yaml


class MDLError(ValueError):
    """The YAML file describes something the library cannot accept."""


# ---------------------------------------------------------------- base classes

@dataclass(kw_only=True)
class Component:
    """Any part of the machine. Every node is a Component."""

    tag: str                        # unique name of the node inside the MDL
    id: str                         # model number, or "unknown"
    source: str                     # where the information comes from
    confidence: float               # 0 to 1, see the scale in the YAML file
    name: str | None = None         # readable name
    mass_kg: float | None = None
    material: str | None = None
    edges: list = field(default_factory=list, repr=False, compare=False)

    def __post_init__(self):
        for key in ("tag", "id", "source"):
            value = getattr(self, key)
            if not isinstance(value, str) or not value.strip():
                raise MDLError(f"{self.tag}: '{key}' must be non-empty text")
        if not _is_number(self.confidence) or not 0 <= self.confidence <= 1:
            raise MDLError(f"{self.tag}: confidence must be between 0 and 1")
        for f in fields(self):
            value = getattr(self, f.name)
            if f.name.endswith(("_mm", "_kg", "_kw", "_rpm", "_hz")) or f.name in ("n_balls", "poles"):
                if value is not None and (not _is_number(value) or value <= 0):
                    raise MDLError(f"{self.tag}: '{f.name}' must be a positive number")
            if f.type == int | None and value is not None and value != int(value):
                raise MDLError(f"{self.tag}: '{f.name}' must be a whole number")
            if f.type == float | None and value is not None and not _is_number(value):
                raise MDLError(f"{self.tag}: '{f.name}' must be a number")

    def connections(self):
        """Tags of all nodes joined to this one, in either direction."""
        return [e.target.tag if e.source is self else e.source.tag for e in self.edges]


@dataclass(kw_only=True)
class Rotating(Component):
    """A part that turns, or that carries a turning part."""

    speed_rpm: float | None = None


# --------------------------------------------------------------- child classes

@dataclass(kw_only=True)
class Motor(Component):
    power_kw: float | None = None
    poles: int | None = None


@dataclass(kw_only=True)
class Shaft(Rotating):
    length_mm: float | None = None
    diameter_mm: float | None = None


@dataclass(kw_only=True)
class Bearing(Rotating):
    designation: str | None = None  # basic size, such as "6205"
    n_balls: int | None = None
    ball_d_mm: float | None = None
    pitch_d_mm: float | None = None
    contact_deg: float | None = None
    inner_d_mm: float | None = None
    outer_d_mm: float | None = None
    width_mm: float | None = None

    def __post_init__(self):
        super().__post_init__()
        if self.ball_d_mm and self.pitch_d_mm and self.ball_d_mm >= self.pitch_d_mm:
            raise MDLError(f"{self.tag}: ball diameter must be smaller than pitch diameter")


@dataclass(kw_only=True)
class Frame(Component):
    pass


@dataclass(kw_only=True)
class Sensor(Component):
    measures: str | None = None
    location: str | None = None
    sample_rate_hz: float | None = None
    data_key: str | None = None     # ending of the signal's name in the .mat files


# ----------------------------------------------------------------------- edges

@dataclass(kw_only=True)
class Relation:
    """An edge from one node to another. Phase 4 adds a child class per function."""

    source: Component
    target: Component


# ------------------------------------------------------------- the MDL, loader

CLASSES = {c.__name__: c for c in (Motor, Shaft, Bearing, Frame, Sensor)}


class MDL:
    """A machine: its nodes (by tag) and the edges between them."""

    def __init__(self, name, nodes, edges):
        self.name = name
        self.nodes = nodes
        self.edges = edges

    def __getitem__(self, tag):
        return self.nodes[tag]

    def summary(self):
        lines = [f"{self.name}: {len(self.nodes)} nodes, {len(self.edges)} edges", ""]
        w = max([18] + [len(str(n.id)) for n in self.nodes.values()]) + 2

        lines.append(f"{'tag':<12}{'class':<10}{'id (model number)':<{w}}{'conf.':<7}connected to")

        for n in self.nodes.values():
            lines.append(
                f"{n.tag:<12}{type(n).__name__:<10}{n.id:<{w}}{n.confidence:<7}"
                f"{', '.join(n.connections())}"
            )

        return "\n".join(lines)


def load_mdl(path):
    """Read a YAML file, check it, and return the MDL."""
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise MDLError(f"the file is not valid YAML: {error}") from error
    if not isinstance(data, dict) or not data.get("nodes") or not isinstance(data["nodes"], list):
        raise MDLError("the file has no 'nodes' list")

    nodes = {}
    for entry in data["nodes"]:
        node = _build_node(entry)
        if node.tag in nodes:
            raise MDLError(f"tag '{node.tag}' is used twice")
        nodes[node.tag] = node

    edges, seen = [], set()
    for entry in data.get("edges") or []:
        if not isinstance(entry, dict) or set(entry) != {"from", "to"}:
            raise MDLError(f"an edge needs exactly 'from' and 'to': {entry}")
        pair = (entry["from"], entry["to"])
        for tag in pair:
            if not isinstance(tag, str) or tag not in nodes:
                raise MDLError(f"edge {pair[0]} -> {pair[1]}: there is no node '{tag}'")
        if pair[0] == pair[1]:
            raise MDLError(f"node '{pair[0]}' is joined to itself")
        if pair in seen:
            raise MDLError(f"edge {pair[0]} -> {pair[1]} is listed twice")
        seen.add(pair)
        edge = Relation(source=nodes[pair[0]], target=nodes[pair[1]])
        edge.source.edges.append(edge)
        edge.target.edges.append(edge)
        edges.append(edge)
    return MDL(data.get("name", Path(path).stem), nodes, edges)


def _build_node(entry):
    if not isinstance(entry, dict):
        raise MDLError(f"a node must be a set of fields: {entry}")
    values = dict(entry)
    label = values.get("tag", "a node with no tag")
    class_name = values.pop("class", None)
    if not isinstance(class_name, str) or class_name not in CLASSES:
        raise MDLError(f"{label}: unknown class '{class_name}'. Use one of {', '.join(CLASSES)}")
    cls = CLASSES[class_name]
    allowed = {f.name for f in fields(cls)} - {"edges"}
    unknown = set(values) - allowed
    if unknown:
        raise MDLError(f"{label}: {class_name} has no field {', '.join(sorted(map(str, unknown)))}")
    missing = {"tag", "id", "source", "confidence"} - set(values)
    if missing:
        raise MDLError(f"{label}: missing {', '.join(sorted(missing))}")
    return cls(**values)


def _is_number(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


if __name__ == "__main__":
    print(load_mdl(Path(__file__).with_name("motor_mdl.yaml")).summary())
