# Motor MDL

A model of an electric motor as a graph. Each machine part is a **node**, and each connection between two parts is an **edge**.

The motor is the 2 hp Reliance Electric motor from the [Case Western Reserve University (CWRU) bearing test rig](https://engineering.case.edu/bearingdatacenter). This version covers the motor only. The rest of the rig will be added later.

## How it works

```
CSV / Word / PDF  ->  generate_yaml.py  ->  YAML  ->  mdl_library.py  ->  MDL
   (your input)       (convert, check)     (data)     (part types)      (model)
```

- The **library** defines the types of parts, such as what a bearing is.
- The **YAML file** describes one machine: which parts it has and how they connect.

## The motor

```mermaid
graph TD
    motor -.-> shaft
    motor -.-> de_bearing
    motor -.-> fe_bearing
    motor -.-> frame
    shaft --> de_bearing
    shaft --> fe_bearing
    de_bearing --> frame
    fe_bearing --> frame
    frame --> de_accel
    frame --> fe_accel
```

Dashed edges link the motor to its own parts.

| Tag | Part | Class | Model number |
|---|---|---|---|
| `motor` | Reliance Electric motor, 2 hp | Motor | Unknown |
| `shaft` | Motor shaft | Shaft | Unknown |
| `de_bearing` | Drive-end bearing | Bearing | SKF 6205-2RS JEM |
| `fe_bearing` | Fan-end bearing | Bearing | SKF 6203-2RS JEM |
| `frame` | Motor frame (housing) | Frame | Unknown |
| `de_accel` | Drive-end accelerometer | Sensor | Unknown |
| `fe_accel` | Fan-end accelerometer | Sensor | Unknown |

"Unknown" means we found no published model number. The proof for each node is in `Motor MDL Nodes and Evidence.pdf`.

## Setup

Needs Python 3.10 or newer.

```
python -m pip install -r requirements.txt
```

## Use

Show the motor MDL:

```
python mdl_library.py
```

Make a YAML file from your own tables. The last argument, the machine name, is optional:

```
python generate_yaml.py nodes.csv edges.csv my_motor.yaml "My motor"
```

If the output file already exists, it is replaced. If the input has a mistake, the program reports it and writes nothing.

Use the MDL in Python:

```python
from mdl_library import load_mdl

mdl = load_mdl("motor_mdl.yaml")
print(mdl["de_bearing"].id)             # SKF 6205-2RS JEM
print(mdl["de_bearing"].connections())  # ['motor', 'shaft', 'frame']
```

Run the tests:

```
python -m pytest
```

## Input format

**Nodes:** one row per node. These columns are required:

| Column | Meaning |
|---|---|
| `tag` | Unique name of the node |
| `class` | `Motor`, `Shaft`, `Bearing`, `Frame` or `Sensor` |
| `id` | Model number, or `unknown` |
| `source` | Where the information comes from |
| `confidence` | 0 to 1 (see below) |

Other columns, such as `ball_d_mm` or `speed_rpm`, are optional. Leave a cell empty if the value is not known. Lengths are in mm, speed in rpm and power in kW.

**Edges:** two columns, `from` and `to`, holding node tags.

Word (`.docx`) and PDF files also work if they contain these tables. Ordinary text and scanned pages are not read.

A new type of part, such as a dynamometer, needs a new class in `mdl_library.py` first.

### Confidence

This is our own rating of the evidence, not a probability.

| Value | Meaning |
|---|---|
| 1.0 | CWRU names the part and gives its model number |
| 0.9 | CWRU names the part but gives no model number |

## Files

| File | Purpose |
|---|---|
| `mdl_library.py` | The part classes and the YAML loader |
| `motor_mdl.yaml` | The motor: 7 nodes and 10 edges |
| `generate_yaml.py` | Makes a YAML file from CSV, Word or PDF tables |
| `nodes.csv`, `edges.csv` | The motor's data as tables |
| `test_mdl.py` | Tests for the library and the motor data |
| `requirements.txt` | Python packages needed |
| `Motor MDL Nodes and Evidence.pdf` | Why each node was chosen, with sources |

## Status

| Phase | Work | Status |
|---|---|---|
| 1. Nodes | Identify the motor's parts, with proof | Done |
| 2. Language | Python for the library, YAML for the MDL | Done |
| 3. Library | Part classes, motor data and loader | Done |
| 4. Functions | Name each edge and define its equation | Next |
| 5. Validation | Compare the results with measured vibration | To do |

The edges have no functions yet, so the model does not calculate anything at this stage.

## Assumptions

- CWRU's bearing page does not state the number of balls. We worked out 9 (drive end) and 8 (fan end) from its fault-frequency multipliers.
- The bearing contact angle is assumed to be 0 degrees.
- The shaft speed of 1772 rpm is the nominal value at 1 hp. Each recording has its own speed.

## Sources

- [CWRU Bearing Data Center](https://engineering.case.edu/bearingdatacenter)
- [Apparatus and procedures](https://engineering.case.edu/bearingdatacenter/apparatus-and-procedures)
- [Bearing information](https://engineering.case.edu/bearingdatacenter/bearing-information)
- [Dataset on Kaggle](https://www.kaggle.com/datasets/brjapon/cwru-bearing-datasets)