"""Image utilities for fetching, format conversion, and saving."""

import io
from datetime import datetime
from pathlib import Path

import httpx
from PIL import Image


class ImageFetchError(Exception):
    """Raised when an image cannot be fetched or read."""


def fetch_image_data(source: str, timeout: float = 60.0) -> bytes:
    """Fetch image bytes from a local path or a remote HTTP/HTTPS URL.

    Args:
        source: Local file path (e.g. ~/Desktop/img.png) or URL (http/https).
        timeout: Request timeout for URL downloads in seconds.

    Returns:
        Image bytes.

    Raises:
        ImageFetchError: If the file does not exist or URL download fails.
    """
    if source.startswith(("http://", "https://")):
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                response = client.get(source)
                response.raise_for_status()
                return response.content
        except httpx.HTTPStatusError as e:
            raise ImageFetchError(f"下载图片失败 (HTTP {e.response.status_code}): {source}") from e
        except Exception as e:
            raise ImageFetchError(f"下载图片失败: {source} ({e})") from e
    else:
        path = Path(source).expanduser().resolve()
        if not path.exists():
            raise ImageFetchError(f"图片文件不存在: {source}")
        if not path.is_file():
            raise ImageFetchError(f"指定路径不是文件: {source}")
        try:
            return path.read_bytes()
        except Exception as e:
            raise ImageFetchError(f"读取图片文件失败 ({path}): {e}") from e


def ensure_png_bytes(image_data: bytes, force_rgba: bool = False) -> bytes:
    """Ensure the given image data is in valid PNG format (required by OpenAI Edit API).

    Args:
        image_data: Raw image bytes.
        force_rgba: If True, convert image mode to RGBA.

    Returns:
        PNG image bytes.
    """
    try:
        img = Image.open(io.BytesIO(image_data))
        # If it's already PNG and mode matches, check if conversion needed
        if img.format == "PNG" and (not force_rgba or img.mode == "RGBA"):
            return image_data

        target_mode = "RGBA" if (force_rgba or "A" in img.mode) else "RGB"
        if img.mode != target_mode:
            img = img.convert(target_mode)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception as e:
        raise ValueError(f"处理图片格式失败: {e}") from e


def convert_and_save_image(
    image_data: bytes,
    target_path: Path,
    target_format: str = "png",
) -> Path:
    """Save image bytes to target_path, converting format if requested."""
    fmt = target_format.lower().strip(".")
    if fmt == "jpg":
        fmt = "jpeg"

    try:
        img = Image.open(io.BytesIO(image_data))
        orig_fmt = (img.format or "").lower()
        if orig_fmt == "jpg":
            orig_fmt = "jpeg"

        # If formats already match, write directly
        if orig_fmt == fmt:
            target_path.write_bytes(image_data)
            return target_path

        # Handle RGBA conversion for JPEG
        if fmt == "jpeg" and img.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "RGBA":
                background.paste(img, mask=img.split()[3])
            else:
                background.paste(img.convert("RGBA"))
            background.save(target_path, format="JPEG", quality=95)
        else:
            save_format = "JPEG" if fmt == "jpeg" else fmt.upper()
            img.save(target_path, format=save_format)

        return target_path
    except Exception:
        # Fallback to direct bytes write if Pillow fails
        target_path.write_bytes(image_data)
        return target_path


def save_images(
    images_data: list[bytes],
    output_dir: str | Path = ".",
    format: str = "png",
) -> list[Path]:
    """Save a list of image byte buffers to output directory with standard naming.

    File naming format: img_<timestamp>_<index>.<format>
    Example: img_20260829_210700_1.png

    Args:
        images_data: List of raw image data bytes.
        output_dir: Directory path to save files into.
        format: Target image extension/format ('png', 'jpeg', 'webp').

    Returns:
        List of absolute Paths of the saved images.
    """
    out_dir = Path(output_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    fmt = format.lower().strip(".")
    ext = "jpg" if fmt == "jpeg" else fmt

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_paths: list[Path] = []

    for i, data in enumerate(images_data, start=1):
        filename = f"img_{timestamp}_{i}.{ext}"
        target_path = out_dir / filename

        # Handle conflict if file already exists in current second
        if target_path.exists():
            counter = 1
            while target_path.exists():
                filename = f"img_{timestamp}_{i}_{counter}.{ext}"
                target_path = out_dir / filename
                counter += 1

        saved_file = convert_and_save_image(data, target_path, target_format=fmt)
        saved_paths.append(saved_file)

    return saved_paths
