from typing import List, Optional
from pydantic import BaseModel, Field


class LogRecord(BaseModel):
    timestamp: Optional[str] = None
    service_name: Optional[str] = None
    log_level: Optional[str] = Field(None, alias="log_level")
    error_message: str
    stack_trace: Optional[str] = None
    incident_id: Optional[str] = None
    resolution_notes: Optional[str] = None
    metadata: Optional[dict] = None


class IngestRequest(BaseModel):
    logs: Optional[List[LogRecord]] = None
    file_path: Optional[str] = None


class AnalyzeRequest(BaseModel):
    error_message: str
    service_name: Optional[str] = None
    stack_trace: Optional[str] = None
    log_level: Optional[str] = None


class SimilarIncident(BaseModel):
    incident_id: Optional[str] = None
    service_name: Optional[str] = None
    log_level: Optional[str] = None
    error_message: str
    stack_trace: Optional[str] = None
    resolution_notes: Optional[str] = None
    similarity: float


class SimilarResponse(BaseModel):
    query: str
    results: List[SimilarIncident]


class RCAOutput(BaseModel):
    probable_root_cause: str
    severity: str
    suggested_fix: str
    confidence_score: float
    matched_incidents: List[SimilarIncident]
