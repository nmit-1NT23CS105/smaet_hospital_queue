from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.core.config import get_settings
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.routes import admin, auth, doctors, notifications, patients, queue
from app.services.bootstrap import bootstrap_service

settings = get_settings()
project_root = Path(__file__).resolve().parents[2]
frontend_dist = project_root / 'frontend' / 'dist'
frontend_assets = frontend_dist / 'assets'


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        bootstrap_service.seed_defaults(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.app_name, version='1.0.0', lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(settings.frontend_url), 'http://localhost:5173', 'http://127.0.0.1:5173'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(patients.router, prefix=settings.api_prefix)
app.include_router(doctors.router, prefix=settings.api_prefix)
app.include_router(admin.router, prefix=settings.api_prefix)
app.include_router(queue.router, prefix=settings.api_prefix)
app.include_router(notifications.router, prefix=settings.api_prefix)

if frontend_assets.exists():
    app.mount('/assets', StaticFiles(directory=frontend_assets), name='frontend-assets')


def frontend_index() -> Path | None:
    index_file = frontend_dist / 'index.html'
    return index_file if index_file.exists() else None


@app.get('/', include_in_schema=False)
async def root():
    index_file = frontend_index()
    if index_file:
        return FileResponse(index_file)
    return {
        'name': settings.app_name,
        'status': 'ok',
        'docs': '/docs',
    }


@app.get('/healthz', include_in_schema=False)
async def healthcheck():
    db = SessionLocal()
    try:
        db.execute(text('SELECT 1'))
    finally:
        db.close()

    return {
        'name': settings.app_name,
        'status': 'ok',
        'frontend_bundled': frontend_index() is not None,
    }


@app.get('/{full_path:path}', include_in_schema=False)
async def spa_fallback(full_path: str):
    if full_path.startswith('api') or full_path.startswith('docs') or full_path.startswith('openapi.json'):
        return {
            'name': settings.app_name,
            'status': 'ok',
            'docs': '/docs',
        }

    requested_path = frontend_dist / full_path
    if full_path and requested_path.exists() and requested_path.is_file():
        return FileResponse(requested_path)

    index_file = frontend_index()
    if index_file:
        return FileResponse(index_file)

    return {
        'name': settings.app_name,
        'status': 'ok',
        'docs': '/docs',
    }
