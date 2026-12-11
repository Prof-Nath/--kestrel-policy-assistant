
# Kestrel Policy Q&A Assistant

A policy-grounded question-answering REST API built with Python and FastAPI. It retrieves relevant evidence from company policy documents, generates answers with source citations, and refuses questions that cannot be answered from the available documents.

## Features

- Loads and processes Markdown policy documents.
- Splits policies into section-based chunks.
- Retrieves relevant policy evidence for employee questions.
- Returns answers with document IDs, section numbers and supporting quotations.
- Refuses unsupported questions instead of inventing policy information.
- Exposes REST endpoints through FastAPI.
- Includes an automated evaluation script and CSV results.

## Technology Stack

- Python
- FastAPI
- Uvicorn
- Pydantic
- NumPy
- python-dotenv

## Project Structure

```text
kestrel-policy-assistant/
├── app/
│   ├── __init__.py
│   ├── policy_store.py
│   ├── rag.py
│   ├── answering.py
│   └── main.py
├── policies/
│   └── 10 Markdown policy documents
├── evaluate.py
├── results.csv
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/Prof-Nath/--kestrel-policy-assistant.git kestrel-policy-assistant
cd kestrel-policy-assistant```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the API

```bash
uvicorn app.main:app --reload --port 8000
```

The API will be available at:

- Health: http://127.0.0.1:8000/health
- Interactive API documentation: http://127.0.0.1:8000/docs

## API Contract

### GET /health

Returns:

```json
{
  "status": "ok"
}
```

### POST /ask

Request:

```json
{
  "question": "How many days of annual leave do I receive?"
}
```

A successful answer contains the question, answer status, answer text and citations.

Each citation identifies:
- `doc_id`: policy filename without its extension.
- `section`: source section number.
- `quote`: supporting text from the policy.

When the policies do not contain the answer, the assistant returns a refusal with an empty citations list.

## Retrieval and Design Decisions

The system uses section-based document chunking to preserve policy structure and source metadata.

The retrieval component ranks policy chunks against the employee's question. The answering component uses retrieved policy evidence and topic-specific answer handling to produce responses and citations.

No external LLM or embedding model is configured in this version. This keeps the implementation lightweight, reproducible and independent of paid API credentials.

The refusal mechanism is designed to avoid answering unsupported questions using unrelated policy sections.

## Evaluation

Run:

```bash
python -m evaluate
```

The evaluation script tests 15 supplied assessment questions and generates `results.csv`.

### Recorded evaluation results

| Metric | Result |
|---|---:|
| Total questions | 15 |
| Correct | 12 |
| Correct refusals | 3 |
| Partially correct | 0 |
| Incorrect | 0 |
| Wrong refusals | 0 |
| Missed refusals | 0 |
| Execution failures | 0 |

These are the recorded automated evaluator classifications. They should not be interpreted as an independent human audit of every answer and citation.

## Limitations

- Answers are limited to the supplied policy documents.
- The current version does not use a generative language model.
- Retrieval quality depends on the wording of the question and available policy evidence.
- The evaluation covers the supplied 15-question test set, not every possible employee question.

## Future Improvements

- Add semantic embeddings and hybrid retrieval.
- Introduce a configurable language model for grounded answer generation.
- Expand evaluation with more paraphrased and adversarial questions.
- Add automated citation verification and broader API tests.

## Security

- Do not commit `.env` files or credentials.
- Keep private keys and API tokens outside the repository.
- Only use approved policy documents as the knowledge source.
