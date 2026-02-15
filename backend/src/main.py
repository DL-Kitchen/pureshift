from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes.dashboard import router as dashboard_router
from src.api.routes.explorer import router as explorer_router
from src.api.routes.solutions import router as solutions_router
from src.api.routes.verification import router as verification_router
from src.config import settings
from src.db.local import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""## PureShift API

AI-powered platform for generating verified decontamination solutions.

### Features
- Generate decontamination solutions from problem descriptions
- Iterate solutions with feedback
- Scientific verification (literature, economics, protocols, environmental impact)
- Browse and search verified solutions
- Rate and review solutions

### Usage
Local use: No authentication or rate limits required.
""",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "solutions", "description": "Generate and manage decontamination solutions"},
        {"name": "verification", "description": "Scientific verification and scoring"},
        {"name": "explorer", "description": "Browse, search, and rate solutions"},
        {"name": "dashboard", "description": "Session history and analytics"},
    ],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_api_version_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-API-Version"] = settings.app_version
    return response


app.include_router(solutions_router)
app.include_router(verification_router)
app.include_router(explorer_router)
app.include_router(dashboard_router)


@app.get("/health")
async def health():
    return {"status": "ok", "app": settings.app_name, "version": settings.app_version}


@app.get("/disclaimer")
async def disclaimer():
    return {
        "disclaimer": (
            "Solutions are AI-generated proposals and do not constitute professional advice. "
            "Verify independently before implementing any solution."
        ),
        "data_policy": (
            "Local use only. All data stored in local SQLite database. "
            "No personal data is transmitted to third parties beyond AI API calls "
            "for solution generation."
        ),
        "license": "Apache 2.0",
    }
