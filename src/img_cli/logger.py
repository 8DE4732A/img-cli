"""Audit logging for img-cli operations (JSON Lines format)."""

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

LOG_DIR = Path.home() / ".img_gen"
LOG_FILE = LOG_DIR / "img.log"


@dataclass
class AuditRecord:
    timestamp: str
    command: str
    prompt: str
    model: str
    size: str | None = None
    quality: str | None = None
    n: int = 1
    output_dir: str = "."
    input_image: str | None = None
    mask: str | None = None
    status: str = "success"
    duration_seconds: float = 0.0
    files: list[str] | None = None
    revised_prompt: str | None = None
    error: str | None = None


def log_audit(
    record: AuditRecord,
    custom_log_file: Path | None = None,
) -> None:
    """Append an audit record to the JSON Lines log file.

    Args:
        record: The AuditRecord to serialize and write.
        custom_log_file: Optional path override for testing.
    """
    target_file = custom_log_file or LOG_FILE
    try:
        target_file.parent.mkdir(parents=True, exist_ok=True)
        data = asdict(record)
        # Ensure files is a list
        if data.get("files") is None:
            data["files"] = []

        line = json.dumps(data, ensure_ascii=False)
        with open(target_file, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        # Non-fatal: logging failure should not crash the command
        pass


def create_audit_record(
    command: str,
    prompt: str,
    model: str,
    duration_seconds: float,
    status: str = "success",
    size: str | None = None,
    quality: str | None = None,
    n: int = 1,
    output_dir: str = ".",
    input_image: str | None = None,
    mask: str | None = None,
    files: list[str] | None = None,
    revised_prompt: str | None = None,
    error: str | None = None,
) -> AuditRecord:
    """Helper to create an AuditRecord with current UTC timestamp."""
    return AuditRecord(
        timestamp=datetime.now(timezone.utc).isoformat(),
        command=command,
        prompt=prompt,
        model=model,
        size=size,
        quality=quality,
        n=n,
        output_dir=output_dir,
        input_image=input_image,
        mask=mask,
        status=status,
        duration_seconds=round(duration_seconds, 2),
        files=files or [],
        revised_prompt=revised_prompt,
        error=error,
    )
