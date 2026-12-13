import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.ai.llm import LLMError
from src.grading.router import router

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

app = FastAPI(
    title="WAEC Essay Grader API",
    version="1.0.0",
    description="Grades WAEC essay-style answers against a marking scheme.",
)
app.include_router(router)


@app.exception_handler(LLMError)
async def handle_llm_error(request: Request, error: LLMError) -> JSONResponse:
    """A failed model call is reported, never replaced with a made-up score."""
    logging.getLogger(__name__).error("Grading failed: %s", error)
    return JSONResponse(
        status_code=502,
        content={"status": "failure", "message": "Grading is temporarily unavailable.",
                 "err_code": "llm_unavailable"},
    )
