import csv
import json
from pathlib import Path

from fastapi import APIRouter, Query

from api.schemas.analytics import AnalyticsSummary, ChartsResponse, MetricsResponse, ScoreRow

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

ROOT = Path(__file__).resolve().parent.parent.parent
OUTPUTS = ROOT / "outputs"


@router.get("/summary", response_model=AnalyticsSummary)
def get_summary():
    summary_path = OUTPUTS / "summary.json"
    if summary_path.exists():
        try:
            data = json.loads(summary_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "total_candidates" in data:
                return AnalyticsSummary(**data)
        except Exception:
            pass
    metrics_path = OUTPUTS / "metrics.json"
    if metrics_path.exists():
        try:
            mdata = json.loads(metrics_path.read_text(encoding="utf-8"))
            meta = mdata.get("meta", {}) if isinstance(mdata, dict) else {}
            return AnalyticsSummary(
                total_candidates=meta.get("candidates", 0),
                bad_ips=meta.get("bad_ips", 0),
                base_rate=meta.get("base_rate", 0.0),
                best_by_auc=meta.get("best_by_auc", ""),
                threshold=meta.get("threshold", 10),
                type_counts=meta.get("type_counts", {}) or {},
                train_windows=meta.get("train_windows", []) or [],
                test_windows=meta.get("test_windows", []) or [],
                lambda_global=meta.get("lambda_global", 0.0),
                lambda_per_type=meta.get("lambda_per_type", {}) or {},
            )
        except Exception:
            pass
    return AnalyticsSummary()


@router.get("/metrics", response_model=MetricsResponse)
def get_metrics():
    metrics_path = OUTPUTS / "metrics.json"
    if metrics_path.exists():
        try:
            data = json.loads(metrics_path.read_text(encoding="utf-8"))
            return MetricsResponse(**data)
        except Exception:
            pass
    return MetricsResponse()


@router.get("/scores", response_model=list[ScoreRow])
def get_scores(limit: int = Query(default=1000, ge=1, le=10000)):
    scores_path = OUTPUTS / "scores.csv"
    rows: list[ScoreRow] = []
    if not scores_path.exists():
        return rows
    try:
        with scores_path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                try:
                    rows.append(
                        ScoreRow(
                            ip=r.get("ip", ""),
                            type=r.get("type", ""),
                            score_no_decay=float(r.get("score_no_decay") or 0),
                            score_global_decay=float(r.get("score_global_decay") or 0),
                            score_per_type_decay=float(r.get("score_per_type_decay") or 0),
                            score_baseline_last_window=float(r.get("score_baseline_last_window") or 0),
                            train_failures=int(float(r.get("train_failures") or 0)),
                            test_failures=int(float(r.get("test_failures") or 0)),
                            bad=(str(r.get("bad", "")).lower() == "true"),
                            tier=r.get("tier", ""),
                        )
                    )
                except Exception:
                    continue
                if len(rows) >= limit:
                    break
    except Exception:
        return []
    return rows


@router.get("/ip-day-fail")
def get_ip_day_fail(limit: int = Query(default=500, ge=1, le=5000)):
    path = OUTPUTS / "ip_day_fail.csv"
    if not path.exists():
        return []
    rows = []
    try:
        with path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                rows.append(r)
                if len(rows) >= limit:
                    break
    except Exception:
        return []
    return rows


@router.get("/charts", response_model=ChartsResponse)
def get_charts():
    charts_dir = OUTPUTS / "charts"
    charts: list[str] = []
    if charts_dir.exists():
        for p in sorted(charts_dir.iterdir()):
            if p.is_file() and p.suffix.lower() == ".png":
                charts.append(p.name)
    return ChartsResponse(charts=charts)
