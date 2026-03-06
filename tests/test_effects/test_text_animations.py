from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.effects.text_animations import (
    generate_fade,
    generate_scale,
    generate_slide,
    generate_text_animation,
)


def _font_config() -> dict[str, object]:
    return {
        "font_paths": [
            "/missing/primary-font.ttc",
            "/usr/share/fonts/truetype/arphic/uming.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    }


def test_generate_fade_builds_alpha_expression_and_cjk_text() -> None:
    text_filter = generate_fade(
        text="测试文字动画",
        start=1.0,
        duration=3.0,
        color="0xFFFFFF",
        font_size=56,
        x="(w-text_w)/2",
        y="(h-text_h)/2",
        config=_font_config(),
    )

    assert "drawtext=text='测试文字动画'" in text_filter
    assert ":fontcolor_expr=" in text_filter
    assert "0xFFFFFF" in text_filter
    assert "0x00" in text_filter
    assert "0xFF" in text_filter


def test_generate_slide_contains_enter_and_exit_position_expressions() -> None:
    text_filter = generate_slide(
        text="slide demo",
        start=2.0,
        duration=4.0,
        color="0x00FF00",
        font_size=48,
        x="(w-text_w)/2",
        y="h*0.78",
        axis="x",
        distance=300,
        config=_font_config(),
    )

    assert "if(lt(t,2.5)" in text_filter
    assert "if(gt(t,5.5)" in text_filter
    assert ":y=h*0.78" in text_filter


def test_generate_scale_contains_small_to_large_to_small_fontsize_expr() -> None:
    text_filter = generate_scale(
        text="scale demo",
        start=0.5,
        duration=3.0,
        color="0xFFAA00",
        font_size=60,
        x="(w-text_w)/2",
        y="h*0.78",
        min_scale=0.6,
        max_scale=1.3,
        config=_font_config(),
    )

    assert ":fontsize='if(lt(t,2.0)" in text_filter
    assert "36.0" in text_filter
    assert "78.0" in text_filter


def test_generate_text_animation_dispatches_presets() -> None:
    fade_filter = generate_text_animation(
        animation="fade",
        text="fade",
        start=0.0,
        duration=2.0,
        color="0xFFFFFF",
        font_size=40,
        x="10",
        y="20",
        config=_font_config(),
    )
    slide_filter = generate_text_animation(
        animation="slide",
        text="slide",
        start=0.0,
        duration=2.0,
        color="0xFFFFFF",
        font_size=40,
        x="10",
        y="20",
        config=_font_config(),
    )
    scale_filter = generate_text_animation(
        animation="scale",
        text="scale",
        start=0.0,
        duration=2.0,
        color="0xFFFFFF",
        font_size=40,
        x="10",
        y="20",
        config=_font_config(),
    )

    assert ":fontcolor_expr=" in fade_filter
    assert "if(lt(t," in slide_filter
    assert ":fontsize='if(lt(t," in scale_filter


def test_generate_text_animation_rejects_unknown_preset() -> None:
    with pytest.raises(ValueError):
        generate_text_animation(
            animation="spin",
            text="bad",
            start=0.0,
            duration=2.0,
            color="0xFFFFFF",
            font_size=40,
            x="10",
            y="20",
            config=_font_config(),
        )


def test_picks_font_from_config_cascade(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_exists(path: str) -> bool:
        return path == "/usr/share/fonts/truetype/arphic/uming.ttc"

    monkeypatch.setattr("src.effects.text_animations.Path.exists", lambda p: fake_exists(str(p)))

    text_filter = generate_fade(
        text="测试文字动画",
        start=0.0,
        duration=2.0,
        color="0x112233",
        font_size=40,
        x="10",
        y="20",
        config=_font_config(),
    )

    assert ":fontfile='/usr/share/fonts/truetype/arphic/uming.ttc'" in text_filter
