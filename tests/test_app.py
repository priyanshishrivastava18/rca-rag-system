import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.preprocessing import extract_core_message, summarize_stack_trace
from app.engine import RCASystem


CLIENT = TestClient(app)


def test_preprocessing_removes_noise():
    text = "ERROR: Connection timeout in payment service request_id=abc123 trace_id=xyz"
    cleaned = extract_core_message(text)
    assert "ERROR" not in cleaned
    assert "request_id" not in cleaned
    assert "trace_id" not in cleaned
    assert "Connection timeout in payment service" in cleaned


def test_summarize_stack_trace_truncates():
    trace = "\n".join([f"line {i}" for i in range(10)])
    summary = summarize_stack_trace(trace, max_lines=3)
    assert summary.count("line") == 3
    assert summary.endswith("...")


def test_ingest_and_similar_endpoint(tmp_path):
    sample = [
        {
            "timestamp": "2026-05-01T12:15:23Z",
            "service_name": "payment-service",
            "log_level": "ERROR",
            "error_message": "ERROR: Connection timeout in payment gateway",
            "incident_id": "INC-102",
            "resolution_notes": "Restarted gateway connection pool.",
        }
    ]
    response = CLIENT.post("/ingest_logs", json={"logs": sample})
    assert response.status_code == 200
    data = response.json()
    assert data["ingested"] == 1

    response = CLIENT.get("/similar", params={"query": "Connection timeout error", "top_k": 1})
    assert response.status_code == 200
    similar = response.json()["results"]
    assert len(similar) == 1
    assert similar[0]["incident_id"] == "INC-102"


def test_analyze_returns_rca(tmp_path):
    engine = RCASystem()
    engine.ingest_logs([
        {
            "timestamp": "2026-05-01T12:15:23Z",
            "service_name": "payment-service",
            "log_level": "ERROR",
            "error_message": "ERROR: Connection timeout in payment gateway",
            "incident_id": "INC-102",
            "resolution_notes": "Restarted gateway connection pool.",
            "metadata": {"core_issue": "gateway timeout", "severity": "HIGH"},
        }
    ])
    result = engine.analyze({"error_message": "Connection timeout during payment processing"})
    assert "probable_root_cause" in result
    assert "suggested_fix" in result
    assert result["matched_incidents"]


def test_ingest_from_file(tmp_path):
    path = tmp_path / "logs.json"
    logs = [
        {
            "timestamp": "2026-05-05T13:45:00Z",
            "service_name": "api-service",
            "log_level": "ERROR",
            "error_message": "ERROR: Unexpected null pointer",
            "incident_id": "INC-200",
            "resolution_notes": "Fixed null handling path.",
        }
    ]
    path.write_text(json.dumps(logs), encoding="utf-8")
    engine = RCASystem()
    processed = engine.ingest_from_file(str(path))
    assert len(processed) == 1
    assert processed[0]["incident_id"] == "INC-200"
