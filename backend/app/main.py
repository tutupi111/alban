from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.routes import auth, children, assets, albums, events, tags, shares, exports
from app.seed import seed_database

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_database()
    yield


app = FastAPI(
    title="Family Album API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(children.router)
app.include_router(assets.router)
app.include_router(albums.router)
app.include_router(events.router)
app.include_router(tags.router)
app.include_router(shares.router)
app.include_router(exports.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "family-album", "version": "0.1.0"}


def _serve_spa(path: str = ""):
    if not FRONTEND_DIR.exists():
        raise HTTPException(
            status_code=503,
            detail="Frontend not built. Run: cd frontend && npm install && npm run build",
        )
    if path:
        file_path = (FRONTEND_DIR / path).resolve()
        if not str(file_path).startswith(str(FRONTEND_DIR.resolve())):
            raise HTTPException(status_code=404, detail="Not found")
        if file_path.is_file():
            return FileResponse(file_path)
    index = FRONTEND_DIR / "index.html"
    if not index.exists():
        raise HTTPException(status_code=503, detail="Frontend index.html missing")
    return FileResponse(index)


if FRONTEND_DIR.exists() and (FRONTEND_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="frontend-assets")


@app.get("/")
def serve_root():
    return _serve_spa()


@app.get("/{full_path:path}")
def serve_spa_routes(full_path: str):
    reserved = ("api", "health", "docs", "redoc", "openapi.json", "s")
    if full_path.split("/")[0] in reserved:
        raise HTTPException(status_code=404, detail="Not found")
    return _serve_spa(full_path)
