"""
Step 5：渲染每段 Segment 视频（v2）

关键变更：
  - 输出路径：render/segments/{content_key}_{render_hash}.mp4
  - render_hash = hash(plan_hash + start/end + subtitle_style + motion + asset_hashes)
  - render_hash 相同 → 直接复用旧 seg mp4（不重渲）
  - 支持只渲染指定 segment_keys（增量更新时只处理 need_rerender）
  - RenderRef 字段对齐 v2 模型（segment_video_path / render_hash / status: ok）
"""
from __future__ import annotations
import os
import subprocess
import hashlib
import shutil
from pathlib import Path
from typing import List, Optional, Tuple

from src.core.models import Manifest, Segment, RenderRef, GlobalStyle
from src.utils.logger import get_logger

logger = get_logger("step5_render")


# ─────────────────────────────────────────────
# FFmpeg 工具函数
# ─────────────────────────────────────────────
def _run_ffmpeg(cmd: str, timeout: int = 120) -> Tuple[int, str, str]:
    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True, timeout=timeout
    )
    return result.returncode, result.stdout, result.stderr


def _escape_ffmpeg_text(text: str) -> str:
    text = text.replace("\\", "\\\\")
    text = text.replace("'", "\\'")
    text = text.replace(":", "\\:")
    text = text.replace("[", "\\[").replace("]", "\\]")
    text = text.replace(",", "\\,")
    return text


# ─────────────────────────────────────────────
# 镜头运动滤镜
# ─────────────────────────────────────────────
def _build_motion_filter(
    preset: str,
    speed: float,
    duration: float,
    width: int,
    height: int,
) -> str:
    fps = 30
    total_frames = max(1, int(duration * fps))
    zoom_speed = speed * 0.0015

    if preset == "soft_kenburns":
        return (
            f"zoompan=z='min(zoom+{zoom_speed:.4f},1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif preset == "push_in":
        return (
            f"zoompan=z='min(zoom+{zoom_speed*1.5:.4f},1.3)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif preset == "zoom_out":
        return (
            f"zoompan=z='if(lte(zoom,1.0),1.3,max(zoom-{zoom_speed*1.5:.4f},1.0))'"
            f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif preset == "pan_left":
        return (
            f"zoompan=z='1.1':x='iw/2-(iw/zoom/2)+{int(width*0.05)}*on/{total_frames}'"
            f":y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif preset == "pan_right":
        return (
            f"zoompan=z='1.1':x='iw/2-(iw/zoom/2)-{int(width*0.05)}*on/{total_frames}'"
            f":y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps={fps}"
        )
    else:  # static
        return f"scale={width}:{height},setsar=1"


# ─────────────────────────────────────────────
# 字幕滤镜
# ─────────────────────────────────────────────
def _build_subtitle_filter(text: str, style: GlobalStyle, width: int, height: int) -> str:
    escaped = _escape_ffmpeg_text(text)
    y_pos = int(height * 0.78)
    box = 1 if style.subtitle_bg else 0
    box_color = style.subtitle_bg_color if style.subtitle_bg else "black@0"

    font_paths = [
        "/usr/share/fonts/truetype/arphic/uming.ttc",
        "/usr/share/fonts/truetype/arphic-gbsn00lp/gbsn00lp.ttf",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    ]
    font_file = ""
    for fp in font_paths:
        if Path(fp).exists():
            font_file = f":fontfile='{fp}'"
            break

    return (
        f"drawtext=text='{escaped}'"
        f":fontsize={style.font_size}"
        f":fontcolor={style.font_color}"
        f":x=(w-text_w)/2"
        f":y={y_pos}"
        f":box={box}"
        f":boxcolor={box_color}"
        f":boxborderw=12"
        f":line_spacing=8"
        f"{font_file}"
    )


# ─────────────────────────────────────────────
# 渲染缓存检查
# ─────────────────────────────────────────────
def _check_render_cache(
    segment: Segment,
    global_style: GlobalStyle,
    segments_dir: str,
) -> Optional[str]:
    """
    检查渲染缓存。
    缓存路径：render/segments/{content_key}_{render_hash}.mp4
    """
    render_hash = segment.compute_render_hash(global_style.render_related_fields())
    cache_path = os.path.join(segments_dir, f"{segment.content_key}_{render_hash}.mp4")
    if os.path.exists(cache_path):
        return cache_path
    return None


# ─────────────────────────────────────────────
# 渲染单段视频
# ─────────────────────────────────────────────
def render_segment(
    segment: Segment,
    output_path: str,
    style: GlobalStyle,
    max_retries: int = 3,
) -> bool:
    """渲染单个 Segment 为 mp4 视频。"""
    width = style.resolution_w
    height = style.resolution_h
    fps = style.fps
    duration = segment.duration

    # 获取素材路径
    asset_path = None
    if segment.visual_plan and segment.visual_plan.asset_path:
        asset_path = segment.visual_plan.asset_path
    elif segment.asset_refs:
        asset_path = segment.asset_refs[0].path if segment.asset_refs else None

    if not asset_path or not Path(asset_path).exists():
        logger.warning(f"  [seg {segment.index}] 素材不存在，生成临时背景")
        from src.steps.step4_assets import generate_template_asset
        tmp_bg = str(Path(output_path).parent / f"tmp_bg_{segment.content_key}.png")
        asset_path = generate_template_asset(tmp_bg, width, height)

    audio_ref = segment.audio_ref
    audio_path = audio_ref.path
    trim_start = audio_ref.trim_start
    trim_end = audio_ref.trim_end
    audio_duration = trim_end - trim_start if trim_end > trim_start else duration

    motion_preset = "static"
    motion_speed = 1.0
    if segment.visual_plan:
        motion_preset = segment.visual_plan.motion.preset
        motion_speed = segment.visual_plan.motion.speed

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    for attempt in range(max_retries):
        try:
            asset_ext = Path(asset_path).suffix.lower()
            is_video_asset = asset_ext in (".mp4", ".mov", ".avi", ".mkv")

            if is_video_asset:
                video_input = (
                    f'-i "{asset_path}" '
                    f'-ss {trim_start:.3f} -i "{audio_path}" '
                )
                video_filter = (
                    f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
                    f"crop={width}:{height},setsar=1,fps={fps}[v]"
                )
            else:
                motion_filter = _build_motion_filter(
                    motion_preset, motion_speed, duration, width, height
                )
                video_input = (
                    f'-loop 1 -t {duration:.3f} -i "{asset_path}" '
                    f'-ss {trim_start:.3f} -t {audio_duration:.3f} -i "{audio_path}" '
                )
                video_filter = f"[0:v]{motion_filter},setsar=1,fps={fps}[v]"

            subtitle_filter = _build_subtitle_filter(segment.text, style, width, height)
            full_filter = f"{video_filter};[v]{subtitle_filter}[vout]"

            if Path(audio_path).exists():
                cmd = (
                    f'ffmpeg -y '
                    f'{video_input}'
                    f'-filter_complex "{full_filter}" '
                    f'-map "[vout]" -map 1:a '
                    f'-t {duration:.3f} '
                    f'-c:v libx264 -preset fast -crf 23 '
                    f'-c:a aac -b:a 128k '
                    f'-pix_fmt yuv420p '
                    f'"{output_path}" -loglevel warning'
                )
            else:
                cmd = (
                    f'ffmpeg -y '
                    f'-loop 1 -t {duration:.3f} -i "{asset_path}" '
                    f'-filter_complex "{full_filter}" '
                    f'-map "[vout]" '
                    f'-t {duration:.3f} '
                    f'-c:v libx264 -preset fast -crf 23 '
                    f'-pix_fmt yuv420p '
                    f'"{output_path}" -loglevel warning'
                )

            logger.debug(f"  FFmpeg: {cmd[:120]}...")
            rc, stdout, stderr = _run_ffmpeg(cmd, timeout=180)

            if rc == 0 and Path(output_path).exists():
                logger.info(f"  [seg {segment.index}] 渲染成功: {os.path.basename(output_path)}")
                return True
            else:
                logger.warning(f"  [seg {segment.index}] 渲染失败 (attempt {attempt+1}): {stderr[-200:]}")

        except subprocess.TimeoutExpired:
            logger.warning(f"  [seg {segment.index}] 渲染超时 (attempt {attempt+1})")
        except Exception as e:
            logger.warning(f"  [seg {segment.index}] 渲染异常 (attempt {attempt+1}): {e}")

    logger.error(f"  [seg {segment.index}] 所有重试失败，生成占位片段")
    _render_placeholder(segment, output_path, style)
    return False


def _render_placeholder(segment: Segment, output_path: str, style: GlobalStyle) -> None:
    """生成占位片段（黑色背景+字幕）"""
    width = style.resolution_w
    height = style.resolution_h
    duration = segment.duration
    escaped_text = _escape_ffmpeg_text(segment.text)

    cmd = (
        f'ffmpeg -y '
        f'-f lavfi -i color=c=black:size={width}x{height}:rate={style.fps} '
        f'-t {duration:.3f} '
        f'-vf "drawtext=text=\'{escaped_text}\':fontsize=40:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2" '
        f'-c:v libx264 -preset fast -crf 28 -pix_fmt yuv420p '
        f'"{output_path}" -loglevel error'
    )
    _run_ffmpeg(cmd, timeout=60)


# ─────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────
def run_step5(
    manifest: Manifest,
    output_manifest: str,
    segments_dir: str,
    target_segment_keys: Optional[List[str]] = None,
    max_retries: int = 3,
    force_rerender: bool = False,
) -> Manifest:
    """
    执行 Step 5：渲染所有 Segment 视频（v2）

    缓存策略：
      - 输出路径：render/segments/{content_key}_{render_hash}.mp4
      - render_hash 相同 → 直接复用旧 seg mp4

    :param manifest: 输入 Manifest
    :param output_manifest: 更新后 manifest.json 路径
    :param segments_dir: 输出 segments 目录
    :param target_segment_keys: 只渲染这些 segment_key（None=全部）
    :param max_retries: 最大重试次数
    :param force_rerender: 强制重渲（忽略缓存）
    :return: 更新后的 Manifest
    """
    logger.info("=" * 50)
    logger.info("Step 5: 渲染 Segment 视频 (v2)")

    Path(segments_dir).mkdir(parents=True, exist_ok=True)
    style = manifest.global_style
    target_keys = set(target_segment_keys) if target_segment_keys else None

    success_count = 0
    skip_count = 0
    fail_count = 0

    for seg in manifest.segments:
        if target_keys and seg.segment_key not in target_keys:
            skip_count += 1
            continue

        # 计算 render_hash
        render_hash = seg.compute_render_hash(style.render_related_fields())

        # 缓存路径：{content_key}_{render_hash}.mp4
        output_path = os.path.join(segments_dir, f"{seg.content_key}_{render_hash}.mp4")

        # 检查渲染缓存
        if not force_rerender and os.path.exists(output_path):
            logger.info(f"  [seg {seg.index}] 渲染缓存命中: {os.path.basename(output_path)}")
            seg.render_ref = RenderRef(
                segment_video_path=output_path,
                render_hash=render_hash,
                status="ok",
            )
            skip_count += 1
            continue

        logger.info(f"  渲染 [{seg.index}/{len(manifest.segments)}]: {seg.text[:30]}...")

        success = render_segment(seg, output_path, style, max_retries)

        if success:
            seg.render_ref = RenderRef(
                segment_video_path=output_path,
                render_hash=render_hash,
                status="ok",
                error=None,
            )
            success_count += 1
        else:
            seg.render_ref = RenderRef(
                segment_video_path=output_path,
                render_hash=render_hash,
                status="failed",
                error="渲染失败，已使用占位片段",
            )
            fail_count += 1

    logger.info(f"Step 5 完成: 成功 {success_count}, 跳过 {skip_count}, 失败 {fail_count}")

    os.makedirs(os.path.dirname(output_manifest), exist_ok=True)
    manifest.save(output_manifest)
    logger.info(f"Manifest 已更新: {output_manifest}")

    return manifest
