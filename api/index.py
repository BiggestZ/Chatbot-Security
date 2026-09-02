import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.responses import FileResponse  # noqa: E402

from app.main import app  # noqa: E402

# Vercel now routes every request for this project straight to this
# function (no static file serving alongside it), so the frontend has to
# be served from the same FastAPI app rather than sitting next to it as a
# plain static file. Added here rather than in app/main.py so local
# `uvicorn app.main:app` runs (and the test suite) stay a pure API.
_INDEX_HTML = ROOT / "index.html"


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(_INDEX_HTML)
