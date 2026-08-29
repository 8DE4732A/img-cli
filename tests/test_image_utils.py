"""Tests for image utilities."""

import io
from pathlib import Path

import pytest
import respx
from PIL import Image

from img_cli.image_utils import (
    ImageFetchError,
    ensure_png_bytes,
    fetch_image_data,
    save_images,
)


def test_fetch_local_image(tmp_path: Path, sample_png_bytes: bytes):
    img_path = tmp_path / "test.png"
    img_path.write_bytes(sample_png_bytes)

    data = fetch_image_data(str(img_path))
    assert data == sample_png_bytes


def test_fetch_nonexistent_local_image(tmp_path: Path):
    non_existent = tmp_path / "not_found.png"
    with pytest.raises(ImageFetchError) as exc_info:
        fetch_image_data(str(non_existent))
    assert "图片文件不存在" in str(exc_info.value)


@respx.mock
def test_fetch_remote_image_success(sample_png_bytes: bytes):
    url = "https://example.com/test_image.png"
    respx.get(url).respond(status_code=200, content=sample_png_bytes)

    data = fetch_image_data(url)
    assert data == sample_png_bytes


@respx.mock
def test_fetch_remote_image_404():
    url = "https://example.com/not_found.png"
    respx.get(url).respond(status_code=404)

    with pytest.raises(ImageFetchError) as exc_info:
        fetch_image_data(url)
    assert "404" in str(exc_info.value)


def test_ensure_png_bytes_with_jpeg(sample_jpeg_bytes: bytes):
    png_bytes = ensure_png_bytes(sample_jpeg_bytes)
    img = Image.open(io.BytesIO(png_bytes))
    assert img.format == "PNG"


def test_ensure_png_bytes_with_rgba(sample_rgba_png_bytes: bytes):
    png_bytes = ensure_png_bytes(sample_rgba_png_bytes, force_rgba=True)
    img = Image.open(io.BytesIO(png_bytes))
    assert img.format == "PNG"
    assert img.mode == "RGBA"


def test_save_images_png(tmp_path: Path, sample_png_bytes: bytes):
    out_dir = tmp_path / "output_png"
    saved = save_images([sample_png_bytes, sample_png_bytes], output_dir=out_dir, format="png")

    assert len(saved) == 2
    for p in saved:
        assert p.exists()
        assert p.suffix == ".png"
        assert p.name.startswith("img_")
        assert "_1.png" in saved[0].name
        assert "_2.png" in saved[1].name


def test_save_images_jpeg(tmp_path: Path, sample_rgba_png_bytes: bytes):
    out_dir = tmp_path / "output_jpeg"
    saved = save_images([sample_rgba_png_bytes], output_dir=out_dir, format="jpeg")

    assert len(saved) == 1
    assert saved[0].exists()
    assert saved[0].suffix == ".jpg"
    img = Image.open(saved[0])
    assert img.format == "JPEG"


def test_save_images_webp(tmp_path: Path, sample_png_bytes: bytes):
    out_dir = tmp_path / "output_webp"
    saved = save_images([sample_png_bytes], output_dir=out_dir, format="webp")

    assert len(saved) == 1
    assert saved[0].exists()
    assert saved[0].suffix == ".webp"
    img = Image.open(saved[0])
    assert img.format == "WEBP"
