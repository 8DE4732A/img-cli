"""Integration and CLI interface tests using Click CliRunner."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from img_cli.cli import main
from img_cli.client import GenerationResult


@pytest.fixture
def runner():
    return CliRunner()


def test_cli_help(runner: CliRunner):
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "generate" in result.output
    assert "edit" in result.output


def test_cli_generate_help(runner: CliRunner):
    result = runner.invoke(main, ["generate", "--help"])
    assert result.exit_code == 0
    assert "--model" in result.output
    assert "--size" in result.output
    assert "--quality" in result.output
    assert "--output" in result.output
    assert "--format" in result.output


def test_cli_edit_help(runner: CliRunner):
    result = runner.invoke(main, ["edit", "--help"])
    assert result.exit_code == 0
    assert "--image" in result.output
    assert "--mask" in result.output


def test_cli_missing_auth(runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("IMG_GEN_API_KEY", raising=False)
    monkeypatch.setattr("img_cli.config.AUTH_FILE", tmp_path / "non_existent.json")

    result = runner.invoke(main, ["generate", "test prompt"])
    assert result.exit_code == 1
    assert "未找到认证文件" in result.output


def test_cli_generate_success(
    runner: CliRunner,
    tmp_path: Path,
    sample_png_bytes: bytes,
    monkeypatch: pytest.MonkeyPatch,
):
    auth_file = tmp_path / "auth.json"
    auth_file.write_text('{"api_key":"sk-test"}', encoding="utf-8")
    monkeypatch.setattr("img_cli.config.AUTH_FILE", auth_file)

    log_file = tmp_path / "img.log"
    monkeypatch.setattr("img_cli.logger.LOG_FILE", log_file)

    out_dir = tmp_path / "outputs"

    mock_result = GenerationResult(
        images_bytes=[sample_png_bytes],
        revised_prompt="An enhanced prompt description",
        duration_seconds=1.23,
    )

    with patch("img_cli.cli.ImageClient") as mock_client_cls:
        mock_instance = MagicMock()
        mock_instance.generate.return_value = mock_result
        mock_client_cls.return_value = mock_instance

        result = runner.invoke(
            main,
            [
                "generate",
                "一只戴墨镜的猫",
                "-m",
                "gpt-image-2",
                "-o",
                str(out_dir),
                "--format",
                "png",
            ],
        )

        assert result.exit_code == 0
        assert "成功生成 1 张图片" in result.output
        assert "优化后的 Prompt" in result.output
        assert "An enhanced prompt description" in result.output

        # Verify file exists
        saved_files = list(out_dir.glob("img_*.png"))
        assert len(saved_files) == 1

        # Verify audit log
        assert log_file.exists()
        log_entry = json.loads(log_file.read_text(encoding="utf-8").strip())
        assert log_entry["command"] == "generate"
        assert log_entry["status"] == "success"
        assert log_entry["prompt"] == "一只戴墨镜的猫"
        assert len(log_entry["files"]) == 1


def test_cli_edit_success(
    runner: CliRunner,
    tmp_path: Path,
    sample_png_bytes: bytes,
    sample_rgba_png_bytes: bytes,
    monkeypatch: pytest.MonkeyPatch,
):
    auth_file = tmp_path / "auth.json"
    auth_file.write_text('{"api_key":"sk-test"}', encoding="utf-8")
    monkeypatch.setattr("img_cli.config.AUTH_FILE", auth_file)

    log_file = tmp_path / "img.log"
    monkeypatch.setattr("img_cli.logger.LOG_FILE", log_file)

    img_file = tmp_path / "photo.png"
    img_file.write_bytes(sample_png_bytes)

    mask_file = tmp_path / "mask.png"
    mask_file.write_bytes(sample_rgba_png_bytes)

    out_dir = tmp_path / "edit_out"

    mock_result = GenerationResult(
        images_bytes=[sample_png_bytes],
        revised_prompt=None,
        duration_seconds=2.45,
    )

    with patch("img_cli.cli.ImageClient") as mock_client_cls:
        mock_instance = MagicMock()
        mock_instance.edit.return_value = mock_result
        mock_client_cls.return_value = mock_instance

        result = runner.invoke(
            main,
            [
                "edit",
                "替换背景为星空",
                "-i",
                str(img_file),
                "--mask",
                str(mask_file),
                "-o",
                str(out_dir),
            ],
        )

        assert result.exit_code == 0
        assert "成功编辑并保存 1 张图片" in result.output

        saved_files = list(out_dir.glob("img_*.png"))
        assert len(saved_files) == 1

        # Verify audit log
        assert log_file.exists()
        log_entry = json.loads(log_file.read_text(encoding="utf-8").strip())
        assert log_entry["command"] == "edit"
        assert log_entry["status"] == "success"
        assert log_entry["input_image"] == str(img_file)
        assert log_entry["mask"] == str(mask_file)


def test_cli_api_error_handling(
    runner: CliRunner,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    auth_file = tmp_path / "auth.json"
    auth_file.write_text('{"api_key":"sk-test"}', encoding="utf-8")
    monkeypatch.setattr("img_cli.config.AUTH_FILE", auth_file)

    log_file = tmp_path / "img.log"
    monkeypatch.setattr("img_cli.logger.LOG_FILE", log_file)

    with patch("img_cli.cli.ImageClient") as mock_client_cls:
        mock_instance = MagicMock()
        mock_instance.generate.side_effect = RuntimeError("OpenAI Server Error (500)")
        mock_client_cls.return_value = mock_instance

        result = runner.invoke(main, ["generate", "error prompt"])
        assert result.exit_code == 1
        assert "生成图片失败" in result.output
        assert "OpenAI Server Error" in result.output

        # Verify audit log recorded error
        assert log_file.exists()
        log_entry = json.loads(log_file.read_text(encoding="utf-8").strip())
        assert log_entry["command"] == "generate"
        assert log_entry["status"] == "error"
        assert "OpenAI Server Error" in log_entry["error"]
