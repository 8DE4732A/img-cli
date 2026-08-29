"""Command line interface for img-cli."""

import sys
import time

import click
from rich.console import Console

from img_cli import __version__
from img_cli.client import ImageClient
from img_cli.config import AuthError, load_auth_config
from img_cli.image_utils import save_images
from img_cli.logger import create_audit_record, log_audit

console = Console()
err_console = Console(stderr=True)


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(version=__version__, message="img-cli %(version)s")
def main():
    """img-cli: 通过 OpenAI Images API 生成或编辑图片。"""


@main.command(name="generate", help="根据文字描述生成图片。")
@click.argument("prompt", type=str)
@click.option(
    "-m",
    "--model",
    default="gpt-image-2",
    show_default=True,
    help="模型名称（如 gpt-image-2, dall-e-3）",
)
@click.option(
    "-s",
    "--size",
    default="1024x1024",
    show_default=True,
    help="图片尺寸（如 1024x1024, 1536x1024, 1024x1536, auto）",
)
@click.option(
    "-q", "--quality", default=None, help="质量设置（low/medium/high/auto 或 standard/hd）"
)
@click.option("-n", "--n", default=1, type=int, show_default=True, help="生成数量")
@click.option("-o", "--output", default=".", show_default=True, help="输出目录")
@click.option(
    "--format",
    "format_",
    default="png",
    show_default=True,
    type=click.Choice(["png", "jpeg", "webp"], case_sensitive=False),
    help="输出格式",
)
def generate(
    prompt: str,
    model: str,
    size: str,
    quality: str | None,
    n: int,
    output: str,
    format_: str,
):
    """根据文字描述生成图片。"""
    start_time = time.time()
    saved_files: list[str] = []
    error_msg: str | None = None
    revised_prompt: str | None = None

    try:
        auth = load_auth_config()
    except AuthError as e:
        err_console.print(f"[bold red]{e}[/bold red]")
        sys.exit(1)

    try:
        console.print(f"[cyan]正在请求模型 [bold]{model}[/bold] 生成图片...[/cyan]")
        client = ImageClient(auth)
        result = client.generate(
            prompt=prompt,
            model=model,
            size=size,
            quality=quality,
            n=n,
        )
        revised_prompt = result.revised_prompt

        # Save images
        saved_paths = save_images(result.images_bytes, output_dir=output, format=format_)
        saved_files = [str(p) for p in saved_paths]

        duration = time.time() - start_time

        # Print revised prompt if available
        if revised_prompt:
            console.print("\n[bold yellow]优化后的 Prompt (revised_prompt):[/bold yellow]")
            console.print(f"[dim]{revised_prompt}[/dim]")

        # Print success info
        console.print(f"\n[bold green]✓ 成功生成 {len(saved_files)} 张图片:[/bold green]")
        for f in saved_files:
            console.print(f"  - [underline]{f}[/underline]")
        console.print(f"[dim]耗时: {duration:.2f} 秒[/dim]")

        # Log success audit
        audit = create_audit_record(
            command="generate",
            prompt=prompt,
            model=model,
            duration_seconds=duration,
            status="success",
            size=size,
            quality=quality,
            n=n,
            output_dir=output,
            files=saved_files,
            revised_prompt=revised_prompt,
        )
        log_audit(audit)

    except Exception as e:
        duration = time.time() - start_time
        error_msg = str(e)
        err_console.print(f"[bold red]生成图片失败:[/bold red] {error_msg}")

        # Log error audit
        audit = create_audit_record(
            command="generate",
            prompt=prompt,
            model=model,
            duration_seconds=duration,
            status="error",
            size=size,
            quality=quality,
            n=n,
            output_dir=output,
            error=error_msg,
        )
        log_audit(audit)
        sys.exit(1)


@main.command(name="edit", help="根据文字描述修改已有图片。支持本地文件路径和网络图片 URL。")
@click.argument("prompt", type=str)
@click.option("-i", "--image", "image_path", required=True, help="原图路径或 HTTP URL")
@click.option("--mask", default=None, help="蒙版图路径或 HTTP URL（PNG，透明区域为待编辑区域）")
@click.option(
    "-m",
    "--model",
    default="gpt-image-2",
    show_default=True,
    help="模型名称（如 gpt-image-2, dall-e-2）",
)
@click.option("-s", "--size", default="auto", show_default=True, help="尺寸（如 auto, 1024x1024）")
@click.option(
    "-q", "--quality", default="auto", show_default=True, help="质量（如 auto, low, medium, high）"
)
@click.option("-n", "--n", default=1, type=int, show_default=True, help="生成数量")
@click.option("-o", "--output", default=".", show_default=True, help="输出目录")
@click.option(
    "--format",
    "format_",
    default="png",
    show_default=True,
    type=click.Choice(["png", "jpeg", "webp"], case_sensitive=False),
    help="输出格式",
)
def edit(
    prompt: str,
    image_path: str,
    mask: str | None,
    model: str,
    size: str,
    quality: str,
    n: int,
    output: str,
    format_: str,
):
    """根据文字描述修改已有图片。"""
    start_time = time.time()
    saved_files: list[str] = []
    error_msg: str | None = None
    revised_prompt: str | None = None

    try:
        auth = load_auth_config()
    except AuthError as e:
        err_console.print(f"[bold red]{e}[/bold red]")
        sys.exit(1)

    try:
        console.print(f"[cyan]正在使用模型 [bold]{model}[/bold] 编辑图片...[/cyan]")
        client = ImageClient(auth)
        result = client.edit(
            prompt=prompt,
            image_source=image_path,
            mask_source=mask,
            model=model,
            size=size,
            quality=quality,
            n=n,
        )
        revised_prompt = result.revised_prompt

        # Save images
        saved_paths = save_images(result.images_bytes, output_dir=output, format=format_)
        saved_files = [str(p) for p in saved_paths]

        duration = time.time() - start_time

        # Print revised prompt if available
        if revised_prompt:
            console.print("\n[bold yellow]优化后的 Prompt (revised_prompt):[/bold yellow]")
            console.print(f"[dim]{revised_prompt}[/dim]")

        # Print success info
        console.print(f"\n[bold green]✓ 成功编辑并保存 {len(saved_files)} 张图片:[/bold green]")
        for f in saved_files:
            console.print(f"  - [underline]{f}[/underline]")
        console.print(f"[dim]耗时: {duration:.2f} 秒[/dim]")

        # Log success audit
        audit = create_audit_record(
            command="edit",
            prompt=prompt,
            model=model,
            duration_seconds=duration,
            status="success",
            size=size,
            quality=quality,
            n=n,
            output_dir=output,
            input_image=image_path,
            mask=mask,
            files=saved_files,
            revised_prompt=revised_prompt,
        )
        log_audit(audit)

    except Exception as e:
        duration = time.time() - start_time
        error_msg = str(e)
        err_console.print(f"[bold red]编辑图片失败:[/bold red] {error_msg}")

        # Log error audit
        audit = create_audit_record(
            command="edit",
            prompt=prompt,
            model=model,
            duration_seconds=duration,
            status="error",
            size=size,
            quality=quality,
            n=n,
            output_dir=output,
            input_image=image_path,
            mask=mask,
            error=error_msg,
        )
        log_audit(audit)
        sys.exit(1)


if __name__ == "__main__":
    main()
