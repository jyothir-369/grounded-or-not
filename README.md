# Grounded or Not — Take-Home Assessment

A lightweight, transparent, and explainable checker for customer-support AI assistant answers against reference policy documents.

## Overview

When customer-support AI assistants generate responses, it is critical to ensure their claims are grounded in official policy documents and do not hallucinate unauthorized promises, deadlines, or terms. 

This tool evaluates AI answers **claim by claim**, providing explicit verdicts (`SUPPORTED`, `PARTIALLY_SUPPORTED`, or `UNSUPPORTED`), human-readable explanations, and corresponding reference evidence.

---

## Repository Layout

```text
grounded-or-not/
├── README.md
├── checker.py              # Core checker implementation & CLI
├── examples/
│   └── cases.json          # Example test cases (supported, unsupported, partially supported)
└── tests/
    └── test_checker.py     # Automated unit tests
```

---

## Requirements & Setup

- **Python**: Python 3.8+ (no external dependencies required; uses Python standard library only).

---

## Running the Checker & Tests

### 1. Run Automated Tests
Execute all unit tests and validate the example cases with:
```bash
python -m unittest discover -s tests
```

### 2. Run Example Cases via CLI
To evaluate the predefined example cases (`examples/cases.json`) and output JSON results:
```bash
python checker.py --cases examples/cases.json
```

### 3. Evaluate Custom Reference and Answer Files
```bash
python checker.py --ref path/to/policy.txt --ans path/to/answer.txt
```

---

## Design Choices

1. **Claim-by-Claim Breakdown**: Rather than assigning a single monolithic score to an entire answer, `checker.py` splits multi-sentence answers into individual reviewable claims. This ensures precise fault localization.
2. **Deterministic & Dependency-Free**: Built entirely with Python's standard library, avoiding heavy NLP libraries or paid LLM APIs. This ensures high reproducibility, zero setup friction, and instant execution.
3. **Explainable Evidence Matching**: Combines content-word overlap, token normalization (including heuristic stemming for pluralization), and entity/number validation (detecting unverified deadlines, numbers, or specific terms) to assign transparent verdicts with exact reference text spans.

---

## Verdict Definitions

| Verdict | Meaning |
|---|---|
| `SUPPORTED` | The reference document provides explicit supporting evidence for the full claim. |
| `PARTIALLY_SUPPORTED` | The reference supports part of the claim or general context, but specific numbers, conditions, or claims extend beyond the evidence. |
| `UNSUPPORTED` | No adequate supporting evidence is found in the reference, or the claim introduces unverified/contradictory terms or deadlines. |

---

## Known Limitations

- **Paraphrase Sensitivity**: As a deterministic keyword/overlap matcher, it can miss valid semantic paraphrases where the wording differs significantly from the policy text.
- **Literal Matching Over Entailment**: Lexical overlap does not guarantee strict logical entailment. Contextual negation or complex logical conditions (e.g., conditional clauses) may require semantic entailment models for 100% accuracy.

---

## Acceptance Checklist

- [x] A function or CLI accepts a reference document and an AI answer.
- [x] The answer is evaluated claim by claim.
- [x] Each claim receives a supported, partially supported, or unsupported verdict.
- [x] Results include a concise reason and relevant evidence where available.
- [x] Three original examples cover supported, unsupported, and partially supported cases.
- [x] Automated tests exercise the examples.
- [x] The project runs with one clearly documented command.
- [x] README explains design choices and at least one limitation.
- [x] Public Git repository contains only assessment work and no secrets.
