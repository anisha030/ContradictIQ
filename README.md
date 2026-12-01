<div align="center">

<img src="assets/banner.svg" alt="ContradictIQ banner" width="100%">

# ContradictIQ

### Document Consistency & Verification System

**Find inconsistencies. Trace the evidence. Keep human judgement in control.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Interface-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![NLP](https://img.shields.io/badge/Focus-NLP%20%7C%20NLI-7057ff)
![Status](https://img.shields.io/badge/Project-Academic%20Prototype-0e8a6a)

</div>

---

## What is ContradictIQ?

ContradictIQ is an academic project focused on **cross-document consistency analysis**. It is designed to help users identify statements in different documents that may conflict, inspect the evidence behind those findings, and make informed review decisions.

The project approach described in the supplied documentation combines source-aware document ingestion, lexical and semantic claim retrieval, Natural Language Inference (NLI), and transparent rule-based checks for selected temporal, numerical, polarity, quantifier, modality, condition, and population-scope patterns.

> ContradictIQ is a decision-support prototype, not an authority on which document is correct. Findings require human verification against the original sources.

## At a glance

- **Document formats described:** PDF, DOCX, and TXT.
- **Candidate retrieval described:** TF-IDF and Sentence-Transformer embeddings.
- **Relationship analysis described:** Hugging Face NLI and specialised reasoning heuristics.
- **Evidence approach:** source statements and document references are retained where supported by extraction.
- **Human review:** findings can be reviewed; feedback is not used to automatically train or alter a model.
- **Interface:** Streamlit.

## How the documented workflow fits together

```mermaid
flowchart TD
    A["PDF · DOCX · TXT"] --> B["Document extraction"]
    B --> C["Sentence and linguistic processing"]
    C --> D["Candidate claim identification"]
    D --> E["Lexical + semantic retrieval"]
    E --> F["Contextual claim matching"]
    F --> G["NLI + specialised reasoning rules"]
    G --> H["Evidence-linked findings"]
    H --> I["Human review"]
```

### Reasoning dimensions described in the project

| Dimension | Intended analysis |
|---|---|
| Temporal | Dates, event timing, and possible revision language |
| Numerical | Comparable quantities, units, currencies, percentages, ranges, and periods |
| Negation and polarity | Positive/negative statements and qualified negation |
| Quantifier | Selected universal and existential patterns |
| Modality | Obligation, permission, possibility, recommendation, and prohibition |
| Conditions | Common conditional connectors and prerequisite clauses |
| Population scope | Selected broad and restricted population references |

These are specialised heuristics over extracted claim information. They are not a complete formal logic engine.

## Technology

The supplied dependency list includes:

| Technology | Role |
|---|---|
| Python | Main programming language |
| Streamlit | Web application interface |
| PyMuPDF, pypdf, pdfplumber | PDF processing |
| python-docx | Word document processing |
| spaCy | Linguistic processing |
| scikit-learn | TF-IDF and related machine-learning utilities |
| Sentence Transformers | Semantic sentence embeddings |
| Hugging Face Transformers | NLI model inference |
| PyTorch | Model execution |
| dateparser | Date parsing |
| Pint | Unit handling |

The project documentation describes `sentence-transformers/all-mpnet-base-v2` as the default embedding model, `sentence-transformers/all-MiniLM-L6-v2` as a lighter fallback, `facebook/bart-large-mnli` as the default NLI model, and `typeform/distilbert-base-uncased-mnli` as a lighter option.

## Repository contents

This repository package contains the files supplied for preparation:

| File | Purpose |
|---|---|
| `app.py` | Streamlit entry point and page routing |
| `config.py` | Application settings, navigation labels, and paths |
| `document_correction.py` | Correction issue structures and document correction/export utilities |
| `requirements.txt` | Runtime Python dependencies |
| `pytest.ini` | Pytest configuration |
| `README.md` | Project overview and repository guide |

**Important completeness note:** the supplied `app.py` imports `utils.logger` and `visualization.dashboard`, and reads `assets/styles.css`. Those modules/assets were not present in the supplied files. The README and configuration also describe a larger project structure, but those source folders were not included in the upload. Therefore, this prepared repository is an honest, polished packaging of the files provided; it is **not yet a verified, standalone runnable application**. Missing project modules have deliberately not been fabricated.

## Setup

### Requirements

- Python 3.11 is recommended by the supplied project documentation.
- Git.
- Internet access for package and model downloads.
- Additional memory and storage may be needed for transformer models.

### Create a virtual environment

**Windows PowerShell**
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### Application launch

The intended launch command in the supplied project documentation is:

```bash
streamlit run app.py
```

**Run-readiness warning:** with only the files supplied here, this command is expected to stop because `utils/`, `visualization/`, and `assets/styles.css` are absent. Add the original project modules/assets before presenting the application as runnable.

## Testing

The supplied `pytest.ini` configures `tests/` as the test directory and defines an optional `real_model` marker. No `tests/` folder or test files were included in the supplied ZIP.

Once the original tests are available, run:

```bash
pytest
```

Do not interpret the absence of test files as a passing test suite.

## Model outputs and responsible interpretation

- Similarity and candidate-relevance scores are ranking signals, **not calibrated probabilities**.
- NLI softmax scores are not calibrated confidence estimates.
- Rule-based signals may miss complex coreference, logical scope, ambiguous dates, or unusual unit and quantifier relationships.
- The system does not determine which document is authoritative.
- Scanned/image-only PDFs require OCR; OCR is not included in the documented pipeline.
- The documented evaluation is a small controlled synthetic pilot and does not establish real-world accuracy.
- The document question-answering feature is described as extractive and deterministic, not as a generative LLM assistant.
- Knowledge Graph, Timeline, and PDF report export are described as not implemented as user-facing analysis features; version comparison is experimental.

For high-impact or consequential decisions, do not use this prototype as the sole basis for action. Inspect the original documents and obtain qualified human review.

## Project status

This is an academic prototype. The supplied files are a partial source snapshot, so the complete application cannot be built or tested from this repository package alone. The next repository milestone is to add the original supporting modules, assets, and tests if they become available.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidance on proposed changes, bug reports, and pull requests.

---

<div align="center">

**ContradictIQ** · Evidence first. Human judgement always.

</div>
