"""
FastAPI app. Run with:
    uvicorn main:app --reload

Endpoints:
    GET  /health          -> simple check
    POST /query           -> {"question": "..."} -> full pipeline result
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from pipeline import answer_question

app = FastAPI(title="SQL Genie — Hallucination-Resistant Text-to-SQL")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class QuestionRequest(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/query")
def query(req: QuestionRequest):
    result = answer_question(req.question)
    return result


# Serve the simple frontend at /
app.mount("/", StaticFiles(directory="static", html=True), name="static")
