"""Tests for ImageClient wrapper."""

import base64
from unittest.mock import MagicMock, patch

import pytest

from img_cli.client import ImageClient
from img_cli.config import AuthConfig


@pytest.fixture
def auth_config() -> AuthConfig:
    return AuthConfig(api_key="sk-mock-key", api_base="https://api.openai.com/v1")


def test_generate_b64(auth_config: AuthConfig, sample_png_bytes: bytes):
    b64_str = base64.b64encode(sample_png_bytes).decode("utf-8")

    mock_item = MagicMock()
    mock_item.b64_json = b64_str
    mock_item.url = None
    mock_item.revised_prompt = "Revised prompt text"

    mock_resp = MagicMock()
    mock_resp.data = [mock_item]

    client = ImageClient(auth_config)
    with patch.object(client.client.images, "generate", return_value=mock_resp) as mock_gen:
        result = client.generate(
            prompt="一只小狗",
            model="gpt-image-2",
            size="1024x1024",
            quality="high",
            n=1,
        )

        assert len(result.images_bytes) == 1
        assert result.images_bytes[0] == sample_png_bytes
        assert result.revised_prompt == "Revised prompt text"
        assert result.duration_seconds >= 0

        mock_gen.assert_called_once_with(
            model="gpt-image-2",
            prompt="一只小狗",
            size="1024x1024",
            quality="high",
            n=1,
            response_format="b64_json",
        )


def test_generate_dalle3_parameters(auth_config: AuthConfig, sample_png_bytes: bytes):
    b64_str = base64.b64encode(sample_png_bytes).decode("utf-8")
    mock_item = MagicMock()
    mock_item.b64_json = b64_str
    mock_item.url = None
    mock_item.revised_prompt = None

    mock_resp = MagicMock()
    mock_resp.data = [mock_item]

    client = ImageClient(auth_config)
    with patch.object(client.client.images, "generate", return_value=mock_resp) as mock_gen:
        client.generate(
            prompt="cyberpunk city",
            model="dall-e-3",
            size="auto",
            quality="hd",
            n=4,  # Should be forced to 1 for dall-e-3
        )

        mock_gen.assert_called_once_with(
            model="dall-e-3",
            prompt="cyberpunk city",
            size="1024x1024",
            quality="hd",
            n=1,
            response_format="b64_json",
        )


def test_edit_image(
    auth_config: AuthConfig,
    sample_png_bytes: bytes,
    sample_rgba_png_bytes: bytes,
    tmp_path,
):
    img_file = tmp_path / "origin.png"
    img_file.write_bytes(sample_png_bytes)

    mask_file = tmp_path / "mask.png"
    mask_file.write_bytes(sample_rgba_png_bytes)

    b64_str = base64.b64encode(sample_png_bytes).decode("utf-8")
    mock_item = MagicMock()
    mock_item.b64_json = b64_str
    mock_item.url = None
    mock_item.revised_prompt = None

    mock_resp = MagicMock()
    mock_resp.data = [mock_item]

    client = ImageClient(auth_config)
    with patch.object(client.client.images, "edit", return_value=mock_resp) as mock_edit:
        result = client.edit(
            prompt="加一顶帽子",
            image_source=str(img_file),
            mask_source=str(mask_file),
            model="gpt-image-2",
            size="auto",
            quality="auto",
            n=1,
        )

        assert len(result.images_bytes) == 1
        mock_edit.assert_called_once()
        call_kwargs = mock_edit.call_args[1]
        assert call_kwargs["model"] == "gpt-image-2"
        assert call_kwargs["prompt"] == "加一顶帽子"
        assert "image" in call_kwargs
        assert "mask" in call_kwargs
