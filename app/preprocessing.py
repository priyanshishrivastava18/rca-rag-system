import re
from typing import Dict

CLEAN_PATTERNS = [
    r"\b\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?\b",
    r"\b0x[a-fA-F0-9]+\b",
    r"request_id=[^\s]+",
    r"trace_id=[^\s]+",
    r"user_id=[^\s]+",
]


def normalize_log(record: Dict) -> Dict:
    normalized = {
        "timestamp": record.get("timestamp"),
        "service_name": record.get("service_name") or record.get("service") or "unknown",
        "log_level": record.get("log_level") or record.get("level") or "INFO",
        "error_message": record.get("error_message") or record.get("message") or "",
        "stack_trace": record.get("stack_trace") or record.get("stack") or "",
        "incident_id": record.get("incident_id") or record.get("incident") or None,
        "resolution_notes": record.get("resolution_notes") or record.get("resolution") or None,
        "metadata": record.get("metadata") or {},
    }
    normalized["error_message"] = extract_core_message(normalized["error_message"])
    if normalized["stack_trace"]:
        normalized["stack_trace"] = summarize_stack_trace(normalized["stack_trace"])
    return normalized


def extract_core_message(message: str) -> str:
    message = message.strip()
    for pattern in CLEAN_PATTERNS:
        message = re.sub(pattern, "", message)
    message = re.sub(r"\s+", " ", message)
    message = re.sub(r"^(ERROR|WARN|WARNING|INFO):\s*", "", message, flags=re.IGNORECASE)
    return message.strip()


def summarize_stack_trace(stack_trace: str, max_lines: int = 5) -> str:
    lines = [line.strip() for line in stack_trace.splitlines() if line.strip()]
    if len(lines) <= max_lines:
        return " ".join(lines)
    return " ".join(lines[:max_lines] + ["..."])
