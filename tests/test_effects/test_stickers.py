from __future__ import annotations

import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.effects.stickers import (
    calculate_position,
    generate_overlay_filter,
    validate_gif,
)


def _create_gif(path: Path, size: tuple[int, int]) -> None:
    image = Image.new("RGBA", size, (255, 0, 0, 180))
    image.save(path, format="GIF")


def test_validate_gif_accepts_valid_gif(tmp_path: Path) -> None:
    gif_path = tmp_path / "ok.gif"
    _create_gif(gif_path, (320, 240))

    result = validate_gif(str(gif_path))

    assert result["valid"] is True
    assert result["format"] == "GIF"
    assert result["width"] == 320
    assert result["height"] == 240


def test_validate_gif_rejects_non_gif(tmp_path: Path) -> None:
    png_path = tmp_path / "bad.png"
    Image.new("RGB", (64, 64), (0, 0, 0)).save(png_path, format="PNG")

    result = validate_gif(str(png_path))

    assert result["valid"] is False
    assert "gif" in result["error"].lower()


def test_validate_gif_rejects_large_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    gif_path = tmp_path / "large.gif"
    _create_gif(gif_path, (320, 240))

    monkeypatch.setattr("src.effects.stickers.os.path.getsize", lambda _: 10 * 1024 * 1024 + 1)

    result = validate_gif(str(gif_path))

    assert result == {
        "valid": False,
        "error": "File exceeds 10MB limit",
    }


def test_validate_gif_rejects_large_resolution(tmp_path: Path) -> None:
    gif_path = tmp_path / "huge.gif"
    _create_gif(gif_path, (1921, 1080))

    result = validate_gif(str(gif_path))

    assert result["valid"] is False
    assert "resolution" in result["error"].lower()


@pytest.mark.parametrize(
    ("anchor", "expected"),
    [
        ("top-left", (0, 0)),
        ("top-center", (440, 0)),
        ("top-right", (880, 0)),
        ("center-left", (0, 910)),
        ("center", (440, 910)),
        ("center-right", (880, 910)),
        ("bottom-left", (0, 1820)),
        ("bottom-center", (440, 1820)),
        ("bottom-right", (880, 1820)),
    ],
)
def test_calculate_anchor_position(anchor: str, expected: tuple[int, int]) -> None:
    assert calculate_position(anchor, 1080, 1920, 200, 100) == expected


def test_calculate_anchor_position_rejects_unknown_anchor() -> None:
    with pytest.raises(ValueError):
        calculate_position("unknown", 1080, 1920, 200, 100)


def test_build_overlay_filter_contains_enable_between_expression() -> None:
    filter_text = generate_overlay_filter(
        sticker_stream="[1:v]",
        base_stream="[0:v]",
        output_stream="[vout]",
        anchor="center",
        start_time=1.0,
        duration=2.5,
        scale=0.5,
        transparency=0.8,
        video_width=1080,
        video_height=1920,
        sticker_width=200,
        sticker_height=100,
    )

    assert "enable='between(t,1.0,3.5)'" in filter_text


def test_build_overlay_filter_contains_scale_and_transparency() -> None:
    filter_text = generate_overlay_filter(
        sticker_stream="[1:v]",
        base_stream="[0:v]",
        output_stream="[vout]",
        anchor="top-right",
        start_time=0.0,
        duration=1.0,
        scale=0.75,
        transparency=0.45,
        video_width=1080,
        video_height=1920,
        sticker_width=200,
        sticker_height=100,
    )

    assert "format=rgba" in filter_text
    assert "scale=iw*0.75:ih*0.75" in filter_text
    assert "colorchannelmixer=aa=0.45" in filter_text
    assert "overlay=930:0" in filter_text


def test_build_overlay_filter_rejects_zero_duration() -> None:
    with pytest.raises(ValueError):
        generate_overlay_filter(
            sticker_stream="[1:v]",
            base_stream="[0:v]",
            output_stream="[vout]",
            anchor="center",
            start_time=1.0,
            duration=0.0,
            scale=1.0,
            transparency=1.0,
            video_width=1080,
            video_height=1920,
            sticker_width=200,
            sticker_height=100,
        )
