from pydantic import BaseModel, Field
from typing import Any


class AnalyticsSummary(BaseModel):
    total_candidates: int = 0
    bad_ips: int = 0
    base_rate: float = 0.0
    best_by_auc: str = ""
    threshold: int = 10
    type_counts: dict[str, int] = {}
    train_windows: list[str] = []
    test_windows: list[str] = []
    lambda_global: float = 0.0
    lambda_per_type: dict[str, float] = {}


class MetricsEntry(BaseModel):
    auc: float | None = None
    precision_at_10: float | None = Field(default=None, alias="precision@10")
    precision_at_50: float | None = Field(default=None, alias="precision@50")
    precision_at_100: float | None = Field(default=None, alias="precision@100")

    model_config = {"populate_by_name": True}


class MetricsResponse(BaseModel):
    metrics: dict[str, Any] = {}
    meta: dict[str, Any] = {}


class ScoreRow(BaseModel):
    ip: str
    type: str = ""
    score_no_decay: float = 0.0
    score_global_decay: float = 0.0
    score_per_type_decay: float = 0.0
    score_baseline_last_window: float = 0.0
    train_failures: int = 0
    test_failures: int = 0
    bad: bool = False
    tier: str = ""


class ChartsResponse(BaseModel):
    charts: list[str] = []
