"""img-cli: CLI tool for OpenAI-compatible Image Generation and Editing."""

try:
    from img_cli._version import __version__, __version_tuple__
except ImportError:
    try:
        from importlib.metadata import version

        __version__ = version("img-cli")
        __version_tuple__ = (0, 0, 0)
    except Exception:
        __version__ = "0.0.0.dev0"
        __version_tuple__ = (0, 0, 0, "dev0")
