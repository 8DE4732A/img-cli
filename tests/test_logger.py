"""Tests for audit logger."""

import json
from pathlib import Path

from img_cli.logger import create_audit_record, log_audit


def test_log_audit_success(tmp_path: Path):
    log_file = tmp_path / "img.log"
    record = create_audit_record(
        command="generate",
        prompt="一只可爱的猫",
        model="gpt-image-2",
        duration_seconds=3.1415,
        status="success",
        size="1024x1024",
        quality="high",
        n=1,
        output_dir=str(tmp_path),
        files=[str(tmp_path / "img_20260829_210000_1.png")],
        revised_prompt="A cute cat on a table",
    )

    log_audit(record, custom_log_file=log_file)

    assert log_file.exists()
    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1

    entry = json.loads(lines[0])
    assert entry["command"] == "generate"
    assert entry["prompt"] == "一只可爱的猫"
    assert entry["model"] == "gpt-image-2"
    assert entry["status"] == "success"
    assert entry["duration_seconds"] == 3.14
    assert entry["size"] == "1024x1024"
    assert entry["quality"] == "high"
    assert len(entry["files"]) == 1
    assert entry["revised_prompt"] == "A cute cat on a table"
    assert entry["error"] is None


def test_log_audit_multiple_and_error(tmp_path: Path):
    log_file = tmp_path / "img.log"

    # Record 1
    r1 = create_audit_record(
        command="generate",
        prompt="prompt 1",
        model="dall-e-3",
        duration_seconds=1.2,
        status="success",
    )
    log_audit(r1, custom_log_file=log_file)

    # Record 2: Edit with Error
    r2 = create_audit_record(
        command="edit",
        prompt="prompt 2",
        model="gpt-image-2",
        duration_seconds=0.5,
        status="error",
        input_image="input.png",
        mask="mask.png",
        error="Network timeout",
    )
    log_audit(r2, custom_log_file=log_file)

    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2

    entry2 = json.loads(lines[1])
    assert entry2["command"] == "edit"
    assert entry2["status"] == "error"
    assert entry2["input_image"] == "input.png"
    assert entry2["mask"] == "mask.png"
    assert entry2["error"] == "Network timeout"
