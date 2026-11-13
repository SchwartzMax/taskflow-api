import logging
import time

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import API_TITLE, API_VERSION, LOG_FORMAT, LOG_LEVEL
from app.database import get_session
from app.errors import integrity_error_handler
from app.logging_setup import setup_logging
from app.routers import comments, labels, projects, tasks, users

setup_logging(LOG_LEVEL, LOG_FORMAT)
log = logging.getLogger("taskflow.http")
log.info("TaskFlow API %s, уровень логов %s", API_VERSION, LOG_LEVEL)

app = FastAPI(title=API_TITLE, version=API_VERSION)
app.add_exception_handler(IntegrityError, integrity_error_handler)


@app.middleware("http")
async def log_requests(request: Request, call_next) -> Response:
    started = time.perf_counter()
    log.debug("-> %s %s", request.method, request.url.path)
    try:
        response = await call_next(request)
    except Exception:
        log.exception("необработанная ошибка: %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "internal server error"})

    elapsed_ms = (time.perf_counter() - started) * 1000
    level = logging.INFO
    if response.status_code >= 500:
        level = logging.ERROR
    elif response.status_code >= 400:
        level = logging.WARNING
    log.log(
        level,
        "%s %s -> %s (%.1f мс)",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response


app.include_router(users.router, prefix="/v1")
app.include_router(projects.router, prefix="/v1")
app.include_router(labels.router, prefix="/v1")
app.include_router(tasks.router, prefix="/v1")
app.include_router(comments.router, prefix="/v1")


@app.get("/health", tags=["service"])
def health(session: Session = Depends(get_session)):
    try:
        session.execute(text("select 1"))
    except SQLAlchemyError:
        logging.getLogger("taskflow.health").critical("база данных недоступна", exc_info=True)
        return JSONResponse(status_code=503, content={"status": "database unavailable"})
    return {"status": "ok"}
