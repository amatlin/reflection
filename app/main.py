from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routes import checkout, events, join, pages, query, umap
from app.sandbox import check_sandbox

# In the agent sandbox, refuse to start if any setting points at production.
check_sandbox(settings)

app = FastAPI(title="Reflection")

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(pages.router)
app.include_router(join.router)
app.include_router(events.router)
app.include_router(query.router)
if not settings.sandbox:
    # No shop in the sandbox: agents must never reach checkout.
    app.include_router(checkout.router)
app.include_router(umap.router)
