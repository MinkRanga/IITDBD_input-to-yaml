# IITDBD Input-to-YAML: Machine Description Library

A Python-based tool for converting machine documentation into structured YAML descriptions using a Machine Description Library (MDL).

The project represents a machine as a graph, where individual machine components are represented as **nodes** and their physical connections as **edges**.

It supports multiple input formats (CSV, DOCX and PDF) and validates the generated machine descriptions using a library of predefined component classes.

## 1. Project Overview

The objective is to develop a reusable pipeline that converts machine information from different documentation formats into a standardized YAML-based Machine Description Language (MDL).

### How It Works

```text
 CSV / DOCX / PDF
        |
        v
  generate_yaml.py
  (Input extraction
   and validation)
        |
        v
    YAML Output
        |
        v
   mdl_library.py
  (Component classes
   and validation)
        |
        v
  Machine Description
       (MDL)
```

- **generate_yaml.py:** Extracts machine information from supported input formats and generates YAML.
- **mdl_library.py:** Defines machine component classes, validates machine descriptions and loads YAML files.
- **YAML:** Stores machine components, their properties and their connections.

## 2. Datasets

Two datasets are currently used to test the pipeline.

### A. Case Western Reserve University (CWRU)

Source: [CWRU Bearing Data Center](https://engineering.case.edu/bearingdatacenter)

The CWRU bearing test rig is used to develop and test the initial motor MDL.

The current model contains:

| Component | Class |
|---|---|
| Motor | Motor |
| Shaft | Shaft |
| Drive-end bearing | Bearing |
| Fan-end bearing | Bearing |
| Frame | Frame |
| Drive-end accelerometer | Sensor |
| Fan-end accelerometer | Sensor |

**Model structure:** 7 nodes and 10 edges.

The model includes the motor, shaft, bearings, frame and accelerometers.

### B. Paderborn University (PU)

Source: [Paderborn University Bearing Dataset](https://mb.uni-paderborn.de/kat/forschung/datacenter/bearing-datacenter)

The Paderborn bearing dataset is used as an alternative machine configuration to test whether the MDL pipeline can handle a different machine structure.

The current test model contains:

| Component | Class |
|---|---|
| Drive motor | Motor |
| Drive shaft | Shaft |
| Test bearing (FAG example) | Bearing |
| Bearing test module | Frame |
| Housing accelerometer | Sensor |

**Model structure:** 5 nodes and 4 edges.

The model uses the FAG 6203 bearing example and the documented test-rig configuration.

The model describes the machine structure, not the vibration recordings themselves.

## 3. Supported Input Formats

The converter currently supports:

| Format | Input |
|---|---|
| CSV | Separate nodes and edges tables |
| DOCX | Word document containing structured tables |
| PDF | PDF document containing structured tables |

The three formats were tested using the Paderborn machine description.

All three generated YAML files were compared and found to contain identical data.

**Note:** PDF and Word extraction currently relies on structured tables. Ordinary unstructured text and scanned documents are not supported.

## 4. Project Structure

```text
IITDBD_input-to-yaml/
│
├── datasets/
│   ├── cwru/
│   │   ├── nodes.csv
│   │   ├── edges.csv
│   │   ├── motor_input.docx
│   │   ├── motor_input.pdf
│   │   └── motor_mdl.yaml
│   │
│   └── paderborn/
│       ├── pu_nodes.csv
│       ├── pu_edges.csv
│       ├── paderborn_input.docx
│       ├── paderborn_input.pdf
│       └── paderborn_mdl.yaml
│
├── docs/
│
├── outputs/
│   ├── paderborn_from_csv.yaml
│   ├── paderborn_from_docx.yaml
│   └── paderborn_from_pdf.yaml
│
├── tests/
│   ├── test_mdl.py
│   ├── test_generate_yaml.py
│   └── test_paderborn.py
│
├── generate_yaml.py
├── mdl_library.py
├── requirements.txt
├── README.md
└── .gitignore
```

## 5. Installation

Requirements: Python 3.10 or newer.

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

## 6. Running the Converter

Run commands from the project root directory.

### CSV Input

```bash
python generate_yaml.py datasets/paderborn/pu_nodes.csv datasets/paderborn/pu_edges.csv outputs/paderborn_from_csv.yaml "Paderborn bearing test rig"
```

### DOCX Input

```bash
python generate_yaml.py datasets/paderborn/paderborn_input.docx outputs/paderborn_from_docx.yaml "Paderborn bearing test rig"
```

### PDF Input

```bash
python generate_yaml.py datasets/paderborn/paderborn_input.pdf outputs/paderborn_from_pdf.yaml "Paderborn bearing test rig"
```

The generated YAML files can be loaded using:

```python
from mdl_library import load_mdl

mdl = load_mdl("outputs/paderborn_from_csv.yaml")

print(mdl.summary())
```

## 7. Input Data Structure

### Nodes Table

Each row represents one machine component.

| Column | Description |
|---|---|
| tag | Unique component identifier |
| class | Component type |
| name | Component name |
| id | Model number or identifier |
| source | Information source |
| confidence | Confidence score between 0 and 1 |

Additional properties can describe component-specific information, such as:

- Motor power and speed.
- Bearing dimensions and ball count.
- Shaft rotational speed.
- Sensor measurement type and sampling frequency.

Unknown values are left empty rather than assumed.

### Edges Table

The edges table defines physical connections between components.

It contains two columns:

- `from`: Starting component.
- `to`: Connected component.

Each connection references the tags defined in the nodes table.

## 8. Testing and Validation

The project uses pytest for automated testing.

Run all tests:

```bash
python -m pytest -v
```

### Current Test Results

**37 automated tests passed.**

The tests cover:

- Machine component classes and properties.
- YAML loading and validation.
- Component connections and graph structure.
- CSV, DOCX and PDF input processing.
- Invalid inputs and error handling.
- Paderborn bearing fault-frequency calculations.
- Adding new machine components through YAML.

### Input Format Consistency

The Paderborn dataset was processed independently using CSV, DOCX and PDF inputs.

All three generated YAML files were compared.

**Result: All three outputs were identical.**

Each output contained 5 nodes and 4 edges.

### Paderborn Bearing Validation

A separate test checks the calculated bearing fault frequencies using the documented bearing geometry and a shaft speed of 1500 rpm.

This validates the structural model's bearing parameters against the selected reference frequency values. It does not validate actual vibration recordings.

### AI4I 2020 Dataset

The AI4I 2020 Predictive Maintenance Dataset was examined as an additional test dataset. It contains 10,000 observations with operating parameters such as air temperature, process temperature, rotational speed, torque, and tool wear, along with machine failure labels.

Unlike CWRU and Paderborn, AI4I does not provide an explicit machine-component graph or physical connection information. Therefore, it is not directly compatible with the current structural MDL converter. It is considered a potential future input for extending MDL to represent operational and condition-monitoring data.

## 9. Current Limitations

- Only five component classes are currently implemented: Motor, Shaft, Bearing, Frame and Sensor.
- New component types require additional class definitions in `mdl_library.py`.
- PDF and DOCX processing requires structured tables.
- Scanned documents and arbitrary unstructured text are not currently supported.
- The current implementation describes machine structure and connections; it does not process vibration signal files such as `.mat` or CSV recordings.
- Dataset-specific properties and component configurations require appropriate documentation and validation.

## 10. Future Work

- Extend the component library to support additional machine parts.
- Test the converter on more machine configurations and datasets.
- Improve extraction from unstructured technical documentation.
- Integrate vibration signal processing and analysis.
- Explore automated extraction of machine components and relationships from technical documents.
- Improve validation using additional documented machine configurations.

## 11. References

1. [CWRU Bearing Data Center](https://engineering.case.edu/bearingdatacenter)
2. [CWRU Apparatus and Procedures](https://engineering.case.edu/bearingdatacenter/apparatus-and-procedures)
3. [CWRU Bearing Information](https://engineering.case.edu/bearingdatacenter/bearing-information)
4. [Paderborn University Bearing Dataset](https://mb.uni-paderborn.de/kat/forschung/datacenter/bearing-datacenter)
5. Lessmeier et al. (2016), Paderborn University bearing dataset documentation.