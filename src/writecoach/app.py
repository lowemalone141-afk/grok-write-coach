"""FastAPI web app serving the editor UI and a JSON review endpoint."""
from __future__ import annotations

from importlib.resources import files

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .core import review_text
from .grok_client import GrokClient, GrokError

app = FastAPI(title="Grok Write Coach", version="0.1.0")


class ReviewRequest(BaseModel):
    text: str = Field(..., description="English text to review")
    tone: str = Field("keep", description="formal | casual | persuasive | keep")


def get_client() -> GrokClient:
    try:
        return GrokClient()
    except GrokError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return files("writecoach").joinpath("static/index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/review")
def review(req: ReviewRequest, client: GrokClient = Depends(get_client)) -> dict:
    try:
        return review_text(req.text, req.tone, client=client).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except GrokError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def main() -> None:
    import argparse

    import uvicorn

    parser = argparse.ArgumentParser(description="Run the Grok Write Coach web app")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
