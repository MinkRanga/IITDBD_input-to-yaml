"""Make an MDL YAML file from tables in CSV, Word (.docx) or PDF files.

    python generate_yaml.py nodes.csv edges.csv my_motor.yaml "My motor"
    python generate_yaml.py motor.docx my_motor.yaml

The input needs a nodes table (tag, class, id, source, confidence, ...) and an
edges table (from, to). They may be in one file or in several. A 'notes' column
is for people only and is not copied. The result is checked with the library
before it is saved, so a mistake never replaces a good file.
"""

import csv
import math
import os
import sys
import tempfile
from dataclasses import fields
from pathlib import Path

import yaml

from mdl_library import CLASSES, MDLError, load_mdl

NODE_COLUMNS = {"tag", "class", "id", "source", "confidence"}
EDGE_COLUMNS = {"from", "to"}
IGNORED_COLUMNS = {"notes"}
FIELD_TYPES = {f.name: f.type for cls in CLASSES.values() for f in fields(cls)}


# -------------------------------------------------- readers: file -> raw tables

def _read_csv(path):
    # utf-8-sig also accepts the invisible mark that Excel puts at the start
    with open(path, encoding="utf-8-sig", newline="") as file:
        return [list(csv.reader(file))]


def _read_docx(path):
    import docx
    return [[[cell.text for cell in row.cells] for row in table.rows]
            for table in docx.Document(str(path)).tables]


def _read_pdf(path):
    import pdfplumber
    tables = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for position, rows in enumerate(page.extract_tables()):
                continues = (position == 0 and page.page_number > 1 and tables and rows
                             and _kind(rows[0]) is None and _kind(tables[-1][0])
                             and len(rows[0]) == len(tables[-1][0]))
                if continues:       # a long table that runs on from the page before
                    tables[-1].extend(rows)
                elif rows:
                    tables.append(rows)
    return tables


READERS = {".csv": _read_csv, ".docx": _read_docx, ".pdf": _read_pdf}


def _read_tables(path):
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise MDLError(f"{path.name}: cannot read this file type. Use {', '.join(READERS)}")
    if not path.is_file():
        raise MDLError(f"{path}: file not found")
    try:
        return reader(path)
    except ImportError as error:
        raise MDLError(f"{path.name}: package '{error.name}' is missing. "
                       "Run: python -m pip install -r requirements.txt") from error
    except UnicodeDecodeError as error:
        raise MDLError(f"{path.name}: save the file as 'CSV UTF-8'") from error
    except Exception as error:      # damaged file: each package has its own errors
        raise MDLError(f"{path.name}: cannot read the file ({error})") from error


# --------------------------------------------------- raw tables -> nodes, edges

def _column_names(row):
    return ["".join((cell or "").split()).lower() for cell in row]


def _kind(header):
    """'nodes', 'edges', or None for a table that is something else."""
    names = set(_column_names(header))
    if {"tag", "class"} <= names:
        return "nodes"
    if EDGE_COLUMNS <= names:
        return "edges"
    return None


def _records(rows, kind, where):
    """Turn a table into one dict per row, leaving out the empty cells."""
    header = _column_names(rows[0])
    named = [name for name in header if name]
    if len(named) != len(set(named)):
        raise MDLError(f"{where}: a column name is used twice")
    missing = (NODE_COLUMNS if kind == "nodes" else EDGE_COLUMNS) - set(named)
    if missing:
        raise MDLError(f"{where}: missing column {', '.join(sorted(missing))}")

    records = []
    for number, row in enumerate(rows[1:], start=2):
        cells = [" ".join((cell or "").split()) for cell in row]
        if not any(cells):
            continue
        if len(cells) > len(header):
            raise MDLError(f"{where}, row {number}: more cells than columns. "
                           "Put quotes around text that contains a comma")
        record = {}
        for name, cell in zip(header, cells):
            if cell and not name:
                raise MDLError(f"{where}, row {number}: '{cell}' is in a column with no name")
            if cell and name not in IGNORED_COLUMNS:
                record[name] = cell
        records.append(record)
    return records


def _convert(name, text, label):
    """Give a cell the type that the library expects for its field."""
    kind = FIELD_TYPES.get(name, str)
    if kind in (int, int | None):
        whole = True
    elif kind in (float, float | None):
        whole = False
    else:
        return text
    try:
        number = float(text)
    except ValueError:
        number = math.nan
    if not math.isfinite(number):
        raise MDLError(f"{label}: '{name}' must be a number, not '{text}'")
    if whole and not number.is_integer():
        raise MDLError(f"{label}: '{name}' must be a whole number, not '{text}'")
    return int(number) if number.is_integer() else number


def _collect(paths):
    found = {"nodes": [], "edges": []}
    seen = set()
    for path in paths:
        for rows in _read_tables(path):
            kind = _kind(rows[0]) if rows else None
            if kind:
                seen.add(kind)
                found[kind] += _records(rows, kind, f"{path.name}, {kind} table")
            elif path.suffix.lower() == ".csv":
                raise MDLError(f"{path.name}: the first row must name the columns of a "
                               "nodes table (tag, class, ...) or an edges table (from, to)")
    for kind, columns in (("nodes", "tag, class, ..."), ("edges", "from, to")):
        if kind not in seen:
            raise MDLError(f"the input has no {kind} table (columns {columns})")
    nodes = [{name: _convert(name, text, record.get("tag", "a node with no tag"))
              for name, text in record.items()} for record in found["nodes"]]
    return nodes, found["edges"]


# ------------------------------------------------------------------- YAML output

def generate(inputs, output, name=None):
    """Write the MDL in the `inputs` files to `output`, and return the MDL."""
    output = Path(output)
    nodes, edges = _collect([Path(path) for path in inputs])
    if output.suffix.lower() not in (".yaml", ".yml"):
        raise MDLError(f"{output.name}: the output file must end in .yaml or .yml")
    if not output.parent.is_dir():
        raise MDLError(f"{output.parent}: folder not found")

    data = {"name": name or output.stem, "nodes": nodes, "edges": edges}
    text = ("# Made by generate_yaml.py. A field that is left out is not known.\n\n"
            + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=1000))

    # Check a temporary copy first; replace the real file only if it is good.
    handle, temporary = tempfile.mkstemp(suffix=".yaml", dir=output.parent)
    try:
        with open(handle, "w", encoding="utf-8") as file:
            file.write(text)
        mdl = load_mdl(temporary)
        os.replace(temporary, output)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return mdl


def main(args):
    # inputs come before the .yaml file, the optional machine name after it
    at = next((i for i, a in enumerate(args) if a.lower().endswith((".yaml", ".yml"))), None)
    if not at or len(args) > at + 2:
        print('Usage: python generate_yaml.py INPUT [INPUT ...] OUTPUT.yaml ["Machine name"]',
              file=sys.stderr)
        return 2
    try:
        mdl = generate(args[:at], args[at], *args[at + 1:])
    except (MDLError, OSError) as error:
        print(f"Error: {error}\nNothing was written.", file=sys.stderr)
        return 1
    print(f"Wrote {args[at]}: {len(mdl.nodes)} nodes, {len(mdl.edges)} edges")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
