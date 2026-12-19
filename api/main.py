from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.routes.hadoop import router as hadoop_router
from api.routes.analytics import router as analytics_router

app = FastAPI(
    title="ThreatLens API",
    description="Web-Log Threat Scoring with MongoDB MapReduce & Hadoop Streaming",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "http://localhost:5176",
        "http://127.0.0.1:5176",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(hadoop_router)
app.include_router(analytics_router)

# Mount outputs directory for charts/visuals
root = Path(__file__).resolve().parent.parent
outputs_dir = root / "outputs"
if outputs_dir.exists():
    app.mount("/outputs", StaticFiles(directory=str(outputs_dir)), name="outputs")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
