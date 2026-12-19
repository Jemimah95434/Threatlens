from fastapi import APIRouter, HTTPException, Query

from api.schemas.hadoop import HadoopIpSummary

router = APIRouter(prefix="/api/hadoop", tags=["hadoop"])


@router.get("/ip-summary", response_model=list[HadoopIpSummary])
def ip_summary(limit: int = Query(default=100, ge=1, le=10000)) -> list[HadoopIpSummary]:
    try:
        from api.utils.mongo import database

        documents = database["hadoop_ip_summary"].find(
            {}, {"_id": 0, "ip": 1, "total_requests": 1, "failed_requests": 1}
        ).sort("failed_requests", -1).limit(limit)
        return [HadoopIpSummary(**document) for document in documents]
    except Exception:
        return []


@router.get("/ip-summary/{ip}", response_model=HadoopIpSummary)
def ip_summary_for_ip(ip: str) -> HadoopIpSummary:
    try:
        from api.utils.mongo import database

        document = database["hadoop_ip_summary"].find_one(
            {"ip": ip}, {"_id": 0, "ip": 1, "total_requests": 1, "failed_requests": 1}
        )
        if document is None:
            raise HTTPException(status_code=404, detail="IP summary not found")
        return HadoopIpSummary(**document)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=404, detail="IP summary not found")
