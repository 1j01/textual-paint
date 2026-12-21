"""Optional local image generator for Paste. No canvas data is sent."""
import asyncio
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

from textual_paint.ansi_art_document import AnsiArtDocument


def read_selection(folder: Path, output: str) -> AnsiArtDocument | None:
    """Load one local bitmap, compensating for tall terminal cells."""
    if not output.strip():
        return None
    path = Path(output.strip())
    if not path.is_absolute() or path.parent != folder or path.is_symlink() or not path.is_file():
        raise ValueError("Expected a file beside the generator")
    with Image.open(path, formats=["PNG", "JPEG", "WEBP"]) as image:
        if image.width * image.height > 24_000_000:
            raise ValueError("Image too large")
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        scale = min(1, 64 / max(rgb.size))
        size = (max(1, round(rgb.width * scale)), max(1, round(rgb.height * scale / 2)))
        buffer = BytesIO()
        rgb.resize(size, Image.Resampling.LANCZOS).save(buffer, "PNG")
        return AnsiArtDocument.from_image_format(buffer.getvalue())


async def generate(script: str) -> AnsiArtDocument | None:
    """Run a trusted Python script. Empty stdout means cancellation."""
    path = Path(script)
    if not path.is_absolute() or not path.is_file():
        raise ValueError("Expected an absolute generator path")
    process = await asyncio.create_subprocess_exec(
        sys.executable, "-I", "-X", "utf8", script, cwd=path.parent,
        stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        stdout, _ = await process.communicate()
    except asyncio.CancelledError:
        if process.returncode is None:
            process.kill()
        await process.wait()
        raise
    if process.returncode:
        raise ValueError("Generator failed")
    return await asyncio.to_thread(read_selection, path.parent, stdout.decode("utf8"))
