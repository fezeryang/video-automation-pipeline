"""
Step 5：渲染每段 Segment 视频（seg_xxxx.mp4）

使用 FFmpeg 渲染每段视频：
- 输入：背景图/视频 + 音频片段 + 字幕文本
- 应用镜头运动（Ken Burns / 推拉 / 平移）
- 烧录字幕
- 输出：render/segments/seg_XXXX.mp4

支持增量更新：render_hash 不变则跳过重渲。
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
    """执行 FFmpeg 命令，返回 (returncode, stdout, stderr)"""
    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True, timeout=timeout
    )
    return result.returncode, result.stdout, result.stderr


def _escape_ffmpeg_text(text: str) -> str:
    """转义 FFmpeg drawtext 特殊字符"""
    # 转义顺序很重要
    text = text.replace("\\", "\\\\")
    text = text.replace("'", "\\'")
    text = text.replace(":", "\\:")
    text = text.replace("[", "\\[").replace("]", "\\]")
    text = text.replace(",", "\\,")
    return text


# ─────────────────────────────────────────────
# 镜头运动滤镜生成
# ─────────────────────────────────────────────
def _build_motion_filter(
    preset: str,
    speed: float,
    duration: float,
    width: int,
    height: int,
) -> str:
    """
    生成 FFmpeg zoompan/crop 滤镜字符串实现镜头运动效果。
    """
    fps = 30
    total_frames = int(duration * fps)
    zoom_speed = speed * 0.0015

    if preset == "soft_kenburns":
        # 轻微放大 + 缓慢平移
        return (
            f"zoompan=z='min(zoom+{zoom_speed:.4f},1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif preset == "push_in":
        # 推进（放大）
        return (
            f"zoompan=z='min(zoom+{zoom_speed*1.5:.4f},1.3)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif preset == "zoom_out":
        # 拉远（缩小）
        return (
            f"zoompan=z='if(lte(zoom,1.0),1.3,max(zoom-{zoom_speed*1.5:.4f},1.0))'"
            f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif preset == "pan_left":
        # 向左平移
        return (
            f"zoompan=z='1.1':x='iw/2-(iw/zoom/2)+{int(width*0.05)}*on/{total_frames}'"
            f":y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif preset == "pan_right":
        # 向右平移
        return (
            f"zoompan=z='1.1':x='iw/2-(iw/zoom/2)-{int(width*0.05)}*on/{total_frames}'"
            f":y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps={fps}"
        )
    else:  # static
        return f"scale={width}:{height},setsar=1"


# ─────────────────────────────────────────────
# 字幕滤镜生成
# ─────────────────────────────────────────────
def _build_subtitle_filter(
    text: str,
    style: GlobalStyle,
    width: int,
    height: int,
) -> str:
    """生成 FFmpeg drawtext 字幕滤镜"""
    escaped = _escape_ffmpeg_text(text)
    font_size = style.font_size
    font_color = style.font_color

    # 字幕位置：底部 1/5 处
    y_pos = int(height * 0.78)
    box = 1 if style.subtitle_bg else 0
    box_color = style.subtitle_bg_color if style.subtitle_bg else "black@0"

    # 字体路径（优先系统中文字体）
    font_paths = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    font_file = ""
    for fp in font_paths:
        if Path(fp).exists():
            font_file = f":fontfile='{fp}'"
            break

    return (
        f"drawtext=text='{escaped}'"
        f":fontsize={font_size}"
        f":fontcolor={font_color}"
        f":x=(w-text_w)/2"
        f":y={y_pos}"
        f":box={box}"
        f":boxcolor={box_color}"
        f":boxborderw=12"
        f":line_spacing=8"
        f"{font_file}"
    )


# ─────────────────────────────────────────────
# 渲染单段视频
# ─────────────────────────────────────────────
def render_segment(
    segment: Segment,
    output_path: str,
    style: GlobalStyle,
    max_retries: int = 3,
) -> bool:
    """
    渲染单个 Segment 为 mp4 视频。

    :param segment: Segment 对象（含 asset_refs, audio_ref, visual_plan）
    :param output_path: 输出 mp4 路径
    :param style: 全局样式
    :param max_retries: 最大重试次数
    :return: 是否成功
    """
    width = style.resolution_w
    height = style.resolution_h
    fps = style.fps
    duration = segment.duration

    # 获取素材路径
    asset_path = None
    if segment.visual_plan and segment.visual_plan.asset_path:
        asset_path = segment.visual_plan.asset_path
    elif segment.asset_refs:
        asset_path = segment.asset_refs[0]

    # 检查素材是否存在
    if not asset_path or not Path(asset_path).exists():
        logger.warning(f"  [seg {segment.index}] 素材不存在，生成临时背景")
        from src.steps.step4_assets import generate_template_asset
        tmp_bg = str(Path(output_path).parent / f"tmp_bg_{segment.segment_id}.png")
        asset_path = generate_template_asset(tmp_bg, width, height)

    # 音频片段
    audio_ref = segment.audio_ref
    audio_path = audio_ref.path
    trim_start = audio_ref.trim_start
    trim_end = audio_ref.trim_end
    audio_duration = trim_end - trim_start if trim_end > trim_start else duration

    # 镜头运动滤镜
    motion_preset = "static"
    motion_speed = 1.0
    if segment.visual_plan:
        motion_preset = segment.visual_plan.motion.preset
        motion_speed = segment.visual_plan.motion.speed

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    for attempt in range(max_retries):
        try:
            # 判断素材类型（图片/视频）
            asset_ext = Path(asset_path).suffix.lower()
            is_video_asset = asset_ext in (".mp4", ".mov", ".avi", ".mkv")

            if is_video_asset:
                # 视频素材：直接裁剪+缩放
                video_input = (
                    f'-i "{asset_path}" '
                    f'-ss {trim_start:.3f} -i "{audio_path}" '
                )
                video_filter = (
                    f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
                    f"crop={width}:{height},setsar=1,fps={fps}[v]"
                )
            else:
                # 图片素材：应用镜头运动
                motion_filter = _build_motion_filter(
                    motion_preset, motion_speed, duration, width, height
                )
                video_input = (
                    f'-loop 1 -t {duration:.3f} -i "{asset_path}" '
                    f'-ss {trim_start:.3f} -t {audio_duration:.3f} -i "{audio_path}" '
                )
                video_filter = f"[0:v]{motion_filter},setsar=1,fps={fps}[v]"

            # 字幕滤镜
            subtitle_filter = _build_subtitle_filter(segment.text, style, width, height)
            full_filter = f"{video_filter};[v]{subtitle_filter}[vout]"

            # 构建 FFmpeg 命令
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
                # 无音频，只渲染视频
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
                logger.info(f"  [seg {segment.index}] 渲染成功: {output_path}")
                return True
            else:
                logger.warning(f"  [seg {segment.index}] 渲染失败 (attempt {attempt+1}): {stderr[-300:]}")

        except subprocess.TimeoutExpired:
            logger.warning(f"  [seg {segment.index}] 渲染超时 (attempt {attempt+1})")
        except Exception as e:
            logger.warning(f"  [seg {segment.index}] 渲染异常 (attempt {attempt+1}): {e}")

    # 所有重试失败，生成占位片段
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
    target_segment_ids: Optional[List[str]] = None,
    max_retries: int = 3,
    force_rerender: bool = False,
) -> Manifest:
    """
    执行 Step 5：渲染所有 Segment 视频

    :param manifest: 输入 Manifest
    :param output_manifest: 更新后 manifest.json 路径
    :param segments_dir: 输出 segments 目录
    :param target_segment_ids: 只渲染这些 segment_id（None=全部）
    :param max_retries: 最大重试次数
    :param force_rerender: 强制重渲（忽略缓存）
    :return: 更新后的 Manifest
    """
    logger.info("=" * 50)
    logger.info("Step 5: 渲染 Segment 视频")

    Path(segments_dir).mkdir(parents=True, exist_ok=True)
    style = manifest.global_style
    target_ids = set(target_segment_ids) if target_segment_ids else None

    success_count = 0
    skip_count = 0
    fail_count = 0

    for seg in manifest.segments:
        if target_ids and seg.segment_id not in target_ids:
            skip_count += 1
            continue

        # 输出路径
        seg_filename = f"seg_{seg.index:04d}.mp4"
        output_path = str(Path(segments_dir) / seg_filename)

        # 计算渲染哈希
        render_hash = seg.compute_render_hash()

        # 检查是否需要重渲
        if (
            not force_rerender
            and seg.render_ref.status == "done"
            and seg.render_ref.hash == render_hash
            and Path(output_path).exists()
        ):
            logger.info(f"  [seg {seg.index}] 跳过（缓存命中）: {output_path}")
            skip_count += 1
            continue

        logger.info(f"  渲染 [{seg.index}/{len(manifest.segments)}]: {seg.text[:30]}...")
        seg.render_ref.status = "building"
        seg.render_ref.retries = 0

        success = render_segment(seg, output_path, style, max_retries)

        if success:
            seg.render_ref.segment_video = output_path
            seg.render_ref.status = "done"
            seg.render_ref.hash = render_hash
            seg.render_ref.error = None
            success_count += 1
        else:
            seg.render_ref.status = "failed"
            seg.render_ref.error = "渲染失败，已使用占位片段"
            fail_count += 1

    logger.info(f"Step 5 完成: 成功 {success_count}, 跳过 {skip_count}, 失败 {fail_count}")

    Path(output_manifest).parent.mkdir(parents=True, exist_ok=True)
    manifest.save(output_manifest)
    logger.info(f"Manifest 已更新: {output_manifest}")

    return manifest
