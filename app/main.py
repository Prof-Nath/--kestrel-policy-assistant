
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.answering import answer_question


app = FastAPI(
    title="Kestrel Policy Q&A Assistant",
    description="A policy-grounded question answering API with citations.",
    version="1.0.0",
)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/ask")
async def ask(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"error": "Request body must contain valid JSON."},
        )

    if not isinstance(payload, dict):
        return JSONResponse(
            status_code=400,
            content={"error": "Request body must be a JSON object."},
        )

    question = payload.get("question")

    if not isinstance(question, str):
        return JSONResponse(
            status_code=422,
            content={"error": "A question string is required."},
        )

    question = question.strip()

    if not question:
        return JSONResponse(
            status_code=422,
            content={"error": "Question cannot be empty."},
        )

    if len(question) > 1000:
        return JSONResponse(
            status_code=422,
            content={"error": "Question must not exceed 1000 characters."},
        )

    try:
        result = answer_question(question)
        return JSONResponse(status_code=200, content=result)

    except Exception:
        return JSONResponse(
            status_code=500,
            content={"error": "An internal error occurred while processing the question."},
        )
