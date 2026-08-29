"""OpenAI Images API client wrapper for generate and edit operations."""

import base64
import time
from dataclasses import dataclass

from openai import OpenAI

from img_cli.config import AuthConfig
from img_cli.image_utils import ensure_png_bytes, fetch_image_data


@dataclass
class GenerationResult:
    images_bytes: list[bytes]
    revised_prompt: str | None = None
    duration_seconds: float = 0.0


class ImageClient:
    """Wrapper around OpenAI Images API."""

    def __init__(self, auth: AuthConfig, timeout: float = 300.0):
        self.auth = auth
        self.client = OpenAI(
            api_key=auth.api_key,
            base_url=auth.api_base,
            timeout=timeout,
        )

    def _extract_images(self, response_data: list) -> tuple[list[bytes], str | None]:
        """Extract raw image bytes and revised_prompt from API response data."""
        images_bytes: list[bytes] = []
        revised_prompt: str | None = None

        for item in response_data:
            if hasattr(item, "revised_prompt") and item.revised_prompt:
                revised_prompt = item.revised_prompt

            if getattr(item, "b64_json", None):
                images_bytes.append(base64.b64decode(item.b64_json))
            elif getattr(item, "url", None):
                # Download image from URL
                data = fetch_image_data(item.url)
                images_bytes.append(data)
            else:
                raise ValueError("API 响应中未包含有效的 b64_json 或 url 数据")

        return images_bytes, revised_prompt

    def generate(
        self,
        prompt: str,
        model: str = "gpt-image-2",
        size: str | None = "1024x1024",
        quality: str | None = None,
        n: int = 1,
        response_format: str = "b64_json",
    ) -> GenerationResult:
        """Generate images from prompt.

        Args:
            prompt: Text description of the image.
            model: Model name (gpt-image-2, dall-e-3, etc.).
            size: Image dimensions (e.g. 1024x1024, auto).
            quality: Quality setting (low/medium/high/auto or standard/hd).
            n: Number of images to generate.
            response_format: 'b64_json' or 'url'.
        """
        start_time = time.time()
        kwargs: dict = {
            "model": model,
            "prompt": prompt,
            "n": n,
        }

        # Size handling
        if size and size.lower() != "auto":
            kwargs["size"] = size
        elif model.startswith("gpt-image"):
            # gpt-image models support 'auto' size
            kwargs["size"] = size or "1024x1024"
        elif size and size.lower() == "auto":
            # For dall-e models, 'auto' is not accepted, fallback to 1024x1024
            kwargs["size"] = "1024x1024"

        # Quality handling
        if quality:
            if model == "dall-e-3":
                # dall-e-3 only accepts standard or hd
                if quality.lower() in ("hd", "high"):
                    kwargs["quality"] = "hd"
                else:
                    kwargs["quality"] = "standard"
            elif model == "dall-e-2":
                # dall-e-2 does not support quality
                pass
            else:
                kwargs["quality"] = quality

        # Response format
        if response_format:
            kwargs["response_format"] = response_format

        # For dall-e-3, n must be 1
        if model == "dall-e-3":
            kwargs["n"] = 1

        response = self.client.images.generate(**kwargs)
        duration = time.time() - start_time

        images_bytes, revised_prompt = self._extract_images(response.data)
        return GenerationResult(
            images_bytes=images_bytes,
            revised_prompt=revised_prompt,
            duration_seconds=duration,
        )

    def edit(
        self,
        prompt: str,
        image_source: str,
        mask_source: str | None = None,
        model: str = "gpt-image-2",
        size: str | None = "auto",
        quality: str | None = "auto",
        n: int = 1,
        response_format: str = "b64_json",
    ) -> GenerationResult:
        """Edit an existing image using text prompt and optional mask.

        Args:
            prompt: Text description of the modification.
            image_source: Local path or HTTP URL of the input image.
            mask_source: Optional local path or HTTP URL of the mask image.
            model: Model name.
            size: Size parameter.
            quality: Quality parameter.
            n: Number of images.
            response_format: 'b64_json' or 'url'.
        """
        start_time = time.time()

        # Fetch and prepare base image
        raw_image = fetch_image_data(image_source)
        png_image = ensure_png_bytes(raw_image)

        kwargs: dict = {
            "model": model,
            "prompt": prompt,
            "image": ("image.png", png_image, "image/png"),
            "n": n,
        }

        # Mask handling
        if mask_source:
            raw_mask = fetch_image_data(mask_source)
            png_mask = ensure_png_bytes(raw_mask, force_rgba=True)
            kwargs["mask"] = ("mask.png", png_mask, "image/png")

        # Size handling
        if size and size.lower() != "auto":
            kwargs["size"] = size
        elif model.startswith("gpt-image"):
            if size:
                kwargs["size"] = size
        elif size and size.lower() == "auto":
            # For dall-e-2, size must be explicit
            kwargs["size"] = "1024x1024"

        # Quality handling
        if quality and quality.lower() != "auto":
            if model != "dall-e-2":
                kwargs["quality"] = quality
        elif quality and model.startswith("gpt-image"):
            kwargs["quality"] = quality

        if response_format:
            kwargs["response_format"] = response_format

        response = self.client.images.edit(**kwargs)
        duration = time.time() - start_time

        images_bytes, revised_prompt = self._extract_images(response.data)
        return GenerationResult(
            images_bytes=images_bytes,
            revised_prompt=revised_prompt,
            duration_seconds=duration,
        )
