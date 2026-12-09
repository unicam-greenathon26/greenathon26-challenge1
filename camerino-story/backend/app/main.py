import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from .api import admin, story
from .config import settings
from .db import get_conn


@asynccontextmanager
async def lifespan(app: FastAPI):
    # i crawl vivono in memoria: dopo un riavvio le sorgenti rimaste 'crawling'/'queued' sono orfane
    try:
        with get_conn() as conn:
            conn.execute(
                "UPDATE sources SET status='error', error='Interrotto da un riavvio del server: usa Ricrawla', "
                "updated_at=now() WHERE status IN ('crawling','queued')"
            )
    except Exception as e:  # il DB potrebbe non essere ancora su: l'app parte comunque
        logging.getLogger("main").warning("pulizia sorgenti orfane saltata: %s", e)
    yield


app = FastAPI(title="Greenathon Camerino Story", lifespan=lifespan)
app.include_router(story.router, prefix="/api")
app.include_router(admin.router, prefix="/api")

settings.images_path.mkdir(parents=True, exist_ok=True)
app.mount("/images", StaticFiles(directory=settings.images_path), name="images")

ADMIN_HTML = Path(__file__).parent / "static" / "admin.html"


@app.get("/admin", include_in_schema=False)
async def admin_page():
    if ADMIN_HTML.exists():
        return FileResponse(ADMIN_HTML)
    return HTMLResponse("<h1>Admin</h1><p>Placeholder: admin.html non ancora creato.</p>")
