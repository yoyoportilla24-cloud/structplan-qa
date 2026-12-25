# StructPlanQA

**Deterministic Structural Drawing QA Rule Engine, Spatial Tiler & Eval-Driven Harness**

[![CI](https://github.com/yoyoportilla24-cloud/structplan-qa/actions/workflows/ci.yml/badge.svg)](https://github.com/yoyoportilla24-cloud/structplan-qa/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)

## Why This Exists

Feeding full A1/D-size structural drawing sheets directly into multimodal LLMs breaks down on dense annotations: downsampling erases rebar callouts, weld symbols, small dimension strings, and cross-sheet references, causing hallucinations on exact arithmetic and graph-integrity checks.

**StructPlanQA** separates what **must be deterministic Python code** from what later benefits from bounded vision/LLM reasoning:

- Zero external dependencies for the core rule engine and evaluation harness (pure Python 3.11+ standard library).
- Versioned `DrawingSet` JSON contract (`schemas/drawing_set.schema.json`) decoupling geometry extraction from verification rules.
- Eval-driven regression testing against synthetic Golden Datasets (`Precision`, `Recall`, `F1`).

## Architecture

```mermaid
flowchart LR
    A["Layer 1: Deterministic Ingestion\n(ezdxf / PyMuPDF + Spatial Tiling)"] --> B["Layer 2: Structured Contract\n(DrawingSet JSON Schema)"]
    B --> C["Layer 3: Deterministic Rule Engine\n(SPQA-001 .. SPQA-005)"]
    C --> D["Layer 4: Eval-Driven Harness\n(Golden Dataset: Precision / Recall / F1)"]
    A -. "Future v0.3: High-Res Tiles" .-> E["Bounded VLM Procedural Rules"]
    E -.-> D
```

## Implemented Rules (`v0.1.0`)

| Rule ID | Check Name | What It Verifies Deterministically |
|---|---|---|
| `SPQA-001` | `callout_graph_integrity` | Every section/detail callout resolves to an existing target sheet and declared detail ID. |
| `SPQA-002` | `dimension_chain_consistency` | Sum of partial dimensions matches overall dimension within tolerance. |
| `SPQA-003` | `material_spec_consistency` | Concrete (`fc_mpa`) and steel (`fy_mpa`) specs match across sheets for each element group. |
| `SPQA-004` | `title_block_completeness` | Required title block fields (`scale`, `revision`, `date`, `checked_by`) are populated. |
| `SPQA-005` | `level_elevation_consistency` | Named structural levels (e.g., `L2`, `ROOF`) share consistent elevations across plans and sections. |

## Quickstart

Clone and run directly with Python 3.11+ (no third-party installation required for core QA & eval):

```bash
# Audit a structured drawing set
PYTHONPATH=src python -m structplan_qa audit fixtures/synthetic_rc_frame/drawing_set.json

# Score rules against a golden ground-truth fixture
PYTHONPATH=src python -m structplan_qa eval fixtures/synthetic_rc_frame

# Run the unit test suite
PYTHONPATH=src python -m unittest discover -s tests -v
```

On Windows PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m structplan_qa eval fixtures/synthetic_rc_frame
python -m unittest discover -s tests -v
```

Optional extras for PDF vector extraction and CAD ingestion:

```bash
pip install -e ".[pdf,cad,dev]"
```

## Repository Structure

```text
structplan-qa/
├── .github/workflows/ci.yml
├── fixtures/synthetic_rc_frame/
│   ├── drawing_set.json
│   └── ground_truth.json
├── schemas/
│   └── drawing_set.schema.json
├── src/structplan_qa/
│   ├── cli.py
│   ├── models.py
│   ├── eval/harness.py
│   ├── ingest/pdf_vector.py
│   └── rules/engine.py
└── tests/
    ├── test_eval_harness.py
    ├── test_pdf_tiler.py
    └── test_rules_engine.py
```

## Roadmap

- **v0.1.0 (Current):** Core `DrawingSet` schema, deterministic rule engine (`SPQA-001`..`SPQA-005`), overlapping spatial tile planner, lazy `PyMuPDF` vector text extractor, synthetic golden benchmark, CLI, and CI.
- **v0.2.0:** Native DXF entity extractor (`ezdxf`) for layers, text coordinates, dimension chains, and block attributes, outputting validated `DrawingSet` JSON.
- **v0.3.0:** High-resolution PDF spatial tiling exporter + bounded VLM procedural-rule runner with citation enforcement (`sheet + zone + rule_id`).
- **v0.4.0:** Closed-loop parametric DXF generator & automated text/dimension collision checker.

## License

MIT — see [LICENSE](LICENSE).
