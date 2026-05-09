import json
import os
from typing import Any, Dict, List, Optional

from sentence_transformers import SentenceTransformer

from app.llm import RCAEngine
from app.preprocessing import normalize_log
from app.vector_store import LogVectorStore


class RCASystem:
    def __init__(self):
        self.model = SentenceTransformer(os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"))
        self.vector_store = LogVectorStore(self.embed_text)
        self.logs: List[Dict[str, Any]] = []
        self.llm = RCAEngine()

    def embed_text(self, text: str) -> List[float]:
        return self.model.encode(text, show_progress_bar=False, normalize_embeddings=True).tolist()

    def ingest_logs(self, logs: List[Dict[str, Any]]):
        processed = []
        for raw in logs:
            normalized = normalize_log(raw)
            metadata = {
                "incident_id": normalized.get("incident_id"),
                "service_name": normalized.get("service_name"),
                "log_level": normalized.get("log_level"),
                "resolution_notes": normalized.get("resolution_notes"),
                "core_issue": normalized.get("metadata", {}).get("core_issue", "backend failure"),
                "severity": normalized.get("metadata", {}).get("severity", self._infer_severity(normalized)),
            }
            item_id = normalized.get("incident_id") or f"log-{len(self.logs) + 1}"
            self.logs.append({**normalized, "metadata": metadata, "item_id": item_id})
            self.vector_store.add(item_id, normalized["error_message"], metadata)
            processed.append(normalized)
        return processed

    def ingest_from_file(self, path: str):
        if not os.path.exists(path):
            raise FileNotFoundError(f"Log path not found: {path}")
        with open(path, "r", encoding="utf-8") as stream:
            content = stream.read().strip()
            if not content:
                return []
            if content.startswith("["):
                data = json.loads(content)
            else:
                data = [json.loads(line) for line in content.splitlines() if line.strip()]
        return self.ingest_logs(data)

    def get_similar(self, query_text: str, top_k: int = 5) -> List[Dict[str, Any]]:
        hits = self.vector_store.query(query_text, top_k=top_k)
        results = []
        for hit in hits:
            metadata = hit["metadata"]
            record = next((log for log in self.logs if log.get("item_id") == hit["id"]), {})
            results.append({
                "incident_id": metadata.get("incident_id"),
                "service_name": metadata.get("service_name"),
                "log_level": metadata.get("log_level"),
                "error_message": record.get("error_message", hit["document"]),
                "stack_trace": record.get("stack_trace"),
                "resolution_notes": metadata.get("resolution_notes"),
                "similarity": round(hit["score"], 4),
                "metadata": metadata,
            })
        return results

    def analyze(self, query: Dict[str, Any], top_k: int = 5) -> Dict[str, Any]:
        normalized = normalize_log(query)
        similar = self.get_similar(normalized["error_message"], top_k=top_k)
        rca = self.llm.generate(normalized["error_message"], [
            {"metadata": item.get("metadata", {}), "score": item["similarity"], "document": item["error_message"]}
            for item in similar
        ])
        return {
            "probable_root_cause": rca["probable_root_cause"],
            "severity": rca["severity"],
            "suggested_fix": rca["suggested_fix"],
            "confidence_score": rca["confidence_score"],
            "matched_incidents": similar,
        }

    def _infer_severity(self, normalized: Dict[str, Any]) -> str:
        level = (normalized.get("log_level") or "INFO").upper()
        if "ERROR" in level:
            return "HIGH"
        if "WARN" in level or "WARNING" in level:
            return "MEDIUM"
        return "LOW"
