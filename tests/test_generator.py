"""Generator protocol and selection tests."""
from pathlib import Path

import pytest
from PIL import Image

from textual_paint.generator import generate, read_selection


def test_selection(tmp_path: Path) -> None:
    image = tmp_path / "output.png"
    Image.new("RGB", (80, 40), (10, 20, 30)).save(image)
    result = read_selection(tmp_path, str(image))
    assert result is not None
    assert (result.width, result.height) == (64, 16)
    assert result.st[0][0].bgcolor.triplet == (10, 20, 30)
    for invalid in (image.name, str(tmp_path.parent / "other.png"), str(image) + "\nextra"):
        with pytest.raises(ValueError):
            read_selection(tmp_path, invalid)


async def test_script(tmp_path: Path) -> None:
    script = tmp_path / "example script.py"
    script.write_text("pass")
    assert await generate(str(script)) is None
    script.write_text("raise SystemExit(1)")
    with pytest.raises(ValueError):
        await generate(str(script))
