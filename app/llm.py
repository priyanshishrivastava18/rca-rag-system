import os
import re
import textwrap
from typing import List, Optional

try:
    import requests
except ImportError:
    requests = None


class RCAEngine:
    def __init__(self, model: str = "llama2", ollama_url: str = None):
        self.model = os.getenv("OLLAMA_MODEL", model)
        self.ollama_url = ollama_url or os.getenv("OLLAMA_URL") or self._build_ollama_url()
        self.ollama_timeout = float(os.getenv("OLLAMA_TIMEOUT", "60"))
        self.use_ollama = requests is not None

    def generate(self, query: str, retrieved: List[dict]) -> dict:
        if self.use_ollama:
            return self._generate_with_ollama(query, retrieved)
        return self._generate_with_template(query, retrieved)

    def _generate_with_ollama(self, query: str, retrieved: List[dict]) -> dict:
        try:
            prompt = self._build_prompt(query, retrieved)
            response = requests.post(
                self.ollama_url,
                json={"model": self.model, "prompt": prompt, "stream": False, "temperature": 0.2},
                timeout=self.ollama_timeout,
            )
            if response.status_code == 200:
                text = response.json().get("response", "").strip()
                return self._parse_response(text)
        except Exception as e:
            pass
        return self._generate_with_template(query, retrieved)

    def _build_ollama_url(self) -> str:
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        return f"{base_url}/api/generate"

    def _generate_with_template(self, query: str, retrieved: List[dict]) -> dict:
        if not retrieved:
            return {
                "probable_root_cause": "Unable to determine root cause from history.",
                "severity": "UNKNOWN",
                "suggested_fix": "Investigate the service and check recent error patterns.",
                "confidence_score": 0.1,
            }
        top = retrieved[0]
        metadata = top["metadata"]
        incident_id = metadata.get("incident_id") or "unknown"
        resolution = metadata.get("resolution_notes") or "No resolution notes available."
        core_issue = metadata.get('core_issue', 'a service failure')
        service_name = metadata.get('service_name', 'the service')
        probable_root_cause = f"This error appears similar to incident {incident_id}, likely caused by {core_issue} in {service_name}."
        severity = metadata.get("severity", "MEDIUM")
        suggested_fix = f"Review the resolution for incident {incident_id}. Previously, the issue was resolved by: {resolution}"
        confidence = min(0.99, max(0.15, top["score"]))
        return {
            "probable_root_cause": probable_root_cause,
            "severity": severity,
            "suggested_fix": suggested_fix,
            "confidence_score": round(confidence, 2),
        }

    def _build_prompt(self, query: str, retrieved: List[dict]) -> str:
        lines = [f"New error: {query}\n"]
        lines.append("Similar past incidents:")
        for hit in retrieved:
            m = hit["metadata"]
            lines.append(f"- Incident {m.get('incident_id', 'N/A')} | Service: {m.get('service_name')} | Level: {m.get('log_level')} | Message: {hit['document']} | Resolution: {m.get('resolution_notes', 'None')}")
        lines.append("\nGenerate a short analysis with: probable root cause, severity level, suggested fix, and confidence score.")
        return textwrap.dedent("\n".join(lines))

    def _parse_response(self, text: str) -> dict:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        result = {
            "probable_root_cause": "",
            "severity": "UNKNOWN",
            "suggested_fix": "",
            "confidence_score": 0.0,
        }
        for line in lines:
            if line.lower().startswith("probable root cause"):
                result["probable_root_cause"] = line.split(":", 1)[-1].strip()
            elif line.lower().startswith("severity"):
                result["severity"] = line.split(":", 1)[-1].strip()
            elif line.lower().startswith("suggested fix"):
                result["suggested_fix"] = line.split(":", 1)[-1].strip()
            elif "confidence" in line.lower():
                try:
                    result["confidence_score"] = float(re.search(r"\d+(?:\.\d+)?", line).group(0))
                except Exception:
                    pass
        if not result["probable_root_cause"]:
            result["probable_root_cause"] = text
        if result["confidence_score"] == 0.0:
            result["confidence_score"] = 0.75
        return result
