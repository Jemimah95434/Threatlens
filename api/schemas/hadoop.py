from pydantic import BaseModel


class HadoopIpSummary(BaseModel):
    ip: str
    total_requests: int
    failed_requests: int

