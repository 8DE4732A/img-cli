"""Tests for config and authentication loading."""

from pathlib import Path

import pytest

from img_cli.config import AuthError, load_auth_config


def test_load_auth_from_file(temp_auth_file: Path):
    auth = load_auth_config(custom_auth_file=temp_auth_file)
    assert auth.api_key == "sk-test-key-12345"
    assert auth.api_base == "https://api.openai.com/v1"


def test_load_auth_with_base_url_key(tmp_path: Path):
    auth_file = tmp_path / "auth.json"
    auth_file.write_text(
        '{"api_key": "sk-custom-123", "base_url": "https://custom.api.endpoint/v1/"}',
        encoding="utf-8",
    )
    auth = load_auth_config(custom_auth_file=auth_file)
    assert auth.api_key == "sk-custom-123"
    assert auth.api_base == "https://custom.api.endpoint/v1"  # trailing slash stripped


def test_load_auth_from_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    non_existent = tmp_path / "does_not_exist.json"
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env-key-6789")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://env.api.openai.com/v1/")

    auth = load_auth_config(custom_auth_file=non_existent)
    assert auth.api_key == "sk-env-key-6789"
    assert auth.api_base == "https://env.api.openai.com/v1"


def test_load_auth_from_img_gen_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    non_existent = tmp_path / "does_not_exist.json"
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    monkeypatch.setenv("IMG_GEN_API_KEY", "sk-imggen-key")
    monkeypatch.setenv("IMG_GEN_API_BASE", "https://custom-gateway.io/v1")

    auth = load_auth_config(custom_auth_file=non_existent)
    assert auth.api_key == "sk-imggen-key"
    assert auth.api_base == "https://custom-gateway.io/v1"


def test_missing_auth_raises_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    non_existent = tmp_path / "does_not_exist.json"
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("IMG_GEN_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)

    with pytest.raises(AuthError) as exc_info:
        load_auth_config(custom_auth_file=non_existent)

    assert "未找到认证文件" in str(exc_info.value)
    assert "mkdir -p ~/.img_gen" in str(exc_info.value)


def test_corrupt_json_file(tmp_path: Path):
    corrupt_file = tmp_path / "auth.json"
    corrupt_file.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(AuthError) as exc_info:
        load_auth_config(custom_auth_file=corrupt_file)

    assert "读取认证文件失败" in str(exc_info.value)
