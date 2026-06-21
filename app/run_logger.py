from __future__ import annotations
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

from app.schema import PrescriptionRecord


def get_hardware_info() -> dict:
    """Return a dict of OS, Python, CPU, and GPU info for run metadata."""
    return {
        "os": platform.system(),
        "os_version": platform.version()[:80],
        "python": platform.python_version(),
        "machine": platform.machine(),
        "processor": (platform.processor() or "unknown")[:80],
    }


class RunLogger:
    """Appends per-run metadata to a JSONL file for auditing and latency tracking."""

    def __init__(self, log_path: str | Path = "data/run_log.jsonl"):
        """Create or open the JSONL log at log_path."""
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, record: PrescriptionRecord) -> None:
        """Append a one-line JSON entry for this record to the log file."""
        entry = {
            "logged_at": datetime.now(timezone.utc).isoformat(),
            "record_id": record.record_id,
            "source_file": record.source_file,
            "model_name": record.run_metadata.model_name,
            "model_version": record.run_metadata.model_version,
            "runtime": record.run_metadata.runtime.value,
            "latency_ms": record.run_metadata.latency_ms,
            "prompt_template": record.run_metadata.prompt_template,
            "parse_success": record.run_metadata.parse_success,
            "hardware": record.run_metadata.hardware_info,
            "review_status": record.review.status.value,
        }
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def read_all(self) -> list[dict]:
        """Return all log entries as a list of dicts, oldest first."""
        if not self.log_path.exists():
            return []
        entries = []
        for line in self.log_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                entries.append(json.loads(line))
        return entries

    def count(self) -> int:
        """Return the total number of log entries."""
        return len(self.read_all())
