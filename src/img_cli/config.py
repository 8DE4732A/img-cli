"""Configuration and authentication management for img-cli."""

import json
import os
from dataclasses import dataclass
from pathlib import Path

AUTH_DIR = Path.home() / ".img_gen"
AUTH_FILE = AUTH_DIR / "auth.json"
DEFAULT_API_BASE = "https://api.openai.com/v1"


class AuthError(Exception):
    """Raised when authentication credentials cannot be found or are invalid."""


@dataclass
class AuthConfig:
    api_key: str
    api_base: str = DEFAULT_API_BASE


def load_auth_config(custom_auth_file: Path | None = None) -> AuthConfig:
    """Load authentication credentials from auth.json or environment variables.

    Loading precedence:
    1. ~/.img_gen/auth.json (or custom_auth_file if specified)
    2. Environment variables (OPENAI_API_KEY / IMG_GEN_API_KEY, OPENAI_BASE_URL / OPENAI_API_BASE)

    Raises:
        AuthError: If no valid credentials can be found.
    """
    target_file = custom_auth_file or AUTH_FILE
    api_key: str | None = None
    api_base: str | None = None

    if target_file.exists() and target_file.is_file():
        try:
            with open(target_file, encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    api_key = data.get("api_key")
                    api_base = data.get("api_base") or data.get("base_url")
        except Exception as e:
            raise AuthError(f"读取认证文件失败 ({target_file}): {e}") from e

    # Fallback to environment variables if not found in file
    if not api_key:
        api_key = os.environ.get("IMG_GEN_API_KEY") or os.environ.get("OPENAI_API_KEY")

    if not api_base:
        api_base = (
            os.environ.get("IMG_GEN_API_BASE")
            or os.environ.get("OPENAI_BASE_URL")
            or os.environ.get("OPENAI_API_BASE")
            or DEFAULT_API_BASE
        )

    if not api_key or not api_key.strip():
        error_msg = (
            "未找到认证文件\n"
            "请创建配置文件 ~/.img_gen/auth.json：\n"
            "  mkdir -p ~/.img_gen\n"
            '  echo \'{"api_key":"sk-xxx","api_base":"https://api.openai.com/v1"}\' > ~/.img_gen/auth.json'
        )
        raise AuthError(error_msg)

    # Normalize api_base (strip trailing slash)
    api_base = api_base.rstrip("/")

    return AuthConfig(api_key=api_key.strip(), api_base=api_base)
