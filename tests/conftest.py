"""Pytest fixtures for img-cli tests."""

import io
from pathlib import Path

import pytest
from PIL import Image


@pytest.fixture
def sample_png_bytes() -> bytes:
    """Generate a minimal valid 10x10 PNG image in bytes."""
    img = Image.new("RGB", (10, 10), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def sample_rgba_png_bytes() -> bytes:
    """Generate a minimal valid 10x10 RGBA PNG image with transparent center."""
    img = Image.new("RGBA", (10, 10), color=(255, 0, 0, 255))
    # make center transparent
    for x in range(3, 7):
        for y in range(3, 7):
            img.putpixel((x, y), (0, 0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def sample_jpeg_bytes() -> bytes:
    """Generate a minimal valid 10x10 JPEG image in bytes."""
    img = Image.new("RGB", (10, 10), color="green")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture
def temp_auth_file(tmp_path: Path) -> Path:
    """Create a temporary auth.json file."""
    auth_dir = tmp_path / ".img_gen"
    auth_dir.mkdir(parents=True, exist_ok=True)
    auth_file = auth_dir / "auth.json"
    auth_file.write_text(
        '{"api_key": "sk-test-key-12345", "api_base": "https://api.openai.com/v1"}',
        encoding="utf-8",
    )
    return auth_file
