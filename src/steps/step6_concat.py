"""
Step 6：拼接合成（segments → final.mp4）

将所有 seg_*.mp4 按 index 拼接：
- 合并视频片段
- 叠加整段旁白音轨（voice_full）
- 可选：加 BGM（自动 ducking）
- 响度归一化（loudnorm）
"""
from __future__ import annotations
import os
import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional

from src.core.models import Manifest
from src.utils.logger import get_logger

logger = get_logger("step6_concat")


def _run_ffmpeg(cmd: str, timeout: int = 600) -> tuple:
    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True, timeout=timeout
    )
    return result.returncode, result.stdout, result.stderr


# ─────────────────────────────────────────────
# 生成 FFmpeg concat list 文件
# ─────────────────────────────────────────────
def _write_concat_list(segment_paths: List[str], list_path: str) -> None:
    with open(list_path, "w", encoding="utf-8") as f:
        for p in segment_paths:
            # FFmpeg concat 格式要求绝对路径，且特殊字符需转义
            abs_p = str(Path(p).resolve()).replace("'", "'\\''")
            f.write(f"file '{abs_p}'\n")


# ─────────────────────────────────────────────
# 拼接视频片段
# ─────────────────────────────────────────────
def concat_segments(
    segment_paths: List[str],
    output_path: str,
    fps: int = 30,
) -> bool:
    """
    使用 FFmpeg concat demuxer 拼接视频片段。
    """
    if not segment_paths:
        logger.error("没有可拼接的片段")
        return False

    # 写入 concat list
    list_path = str(Path(output_path).parent / "_concat_list.txt")
    _write_concat_list(segment_paths, list_path)

    cmd = (
        f'ffmpeg -y '
        f'-f concat -safe 0 -i "{list_path}" '
        f'-c:v libx264 -preset fast -crf 22 '
        f'-c:a aac -b:a 192k '
        f'-pix_fmt yuv420p '
        f'-r {fps} '
        f'"{output_path}" -loglevel warning'
    )

    logger.info(f"拼接 {len(segment_paths)} 个片段...")
    rc, stdout, stderr = _run_ffmpeg(cmd, timeout=600)

    if rc == 0 and Path(output_path).exists():
        logger.info(f"拼接成功: {output_path}")
        # 清理临时文件
        try:
            Path(list_path).unlink()
        except Exception:
            pass
        return True
    else:
        logger.error(f"拼接失败: {stderr[-500:]}")
        return False


# ─────────────────────────────────────────────
# 替换/混合音轨
# ─────────────────────────────────────────────
def mix_audio(
    video_path: str,
    voice_path: str,
    output_path: str,
    bgm_path: Optional[str] = None,
    bgm_volume: float = 0.15,
    bgm_ducking: bool = True,
    normalize_loudness: bool = True,
) -> bool:
    """
    将整段旁白音轨与视频合并，可选混入 BGM。

    :param video_path: 拼接后的视频（含各段音频）
    :param voice_path: 整段旁白音频（voice_full.wav）
    :param output_path: 输出路径
    :param bgm_path: BGM 文件路径（可选）
    :param bgm_volume: BGM 音量比例
    :param bgm_ducking: 旁白时自动降低 BGM 音量
    :param normalize_loudness: 响度归一化
    """
    if bgm_path and Path(bgm_path).exists():
        # 有 BGM：混合旁白 + BGM
        if bgm_ducking:
            # 使用 sidechaincompress 做 ducking
            audio_filter = (
                f"[1:a]aformat=fltp,apad[voice];"
                f"[2:a]aloop=loop=-1:size=2e+09,volume={bgm_volume}[bgm];"
                f"[bgm][voice]sidechaincompress=threshold=0.02:ratio=10:attack=200:release=1000[bgm_ducked];"
                f"[voice][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=3[aout]"
            )
            cmd = (
                f'ffmpeg -y '
                f'-i "{video_path}" '
                f'-i "{voice_path}" '
                f'-i "{bgm_path}" '
                f'-filter_complex "{audio_filter}" '
                f'-map 0:v -map "[aout]" '
                f'-c:v copy -c:a aac -b:a 192k '
                f'"{output_path}" -loglevel warning'
            )
        else:
            audio_filter = (
                f"[1:a]aformat=fltp,apad[voice];"
                f"[2:a]aloop=loop=-1:size=2e+09,volume={bgm_volume}[bgm];"
                f"[voice][bgm]amix=inputs=2:duration=first[aout]"
            )
            cmd = (
                f'ffmpeg -y '
                f'-i "{video_path}" '
                f'-i "{voice_path}" '
                f'-i "{bgm_path}" '
                f'-filter_complex "{audio_filter}" '
                f'-map 0:v -map "[aout]" '
                f'-c:v copy -c:a aac -b:a 192k '
                f'"{output_path}" -loglevel warning'
            )
    else:
        # 无 BGM：直接替换音轨为旁白
        cmd = (
            f'ffmpeg -y '
            f'-i "{video_path}" '
            f'-i "{voice_path}" '
            f'-map 0:v -map 1:a '
            f'-c:v copy -c:a aac -b:a 192k '
            f'-shortest '
            f'"{output_path}" -loglevel warning'
        )

    logger.info("混合音轨...")
    rc, stdout, stderr = _run_ffmpeg(cmd, timeout=300)

    if rc == 0 and Path(output_path).exists():
        if normalize_loudness:
            return _normalize_loudness(output_path)
        return True
    else:
        logger.error(f"音轨混合失败: {stderr[-300:]}")
        return False


def _normalize_loudness(video_path: str, target_lufs: float = -16.0) -> bool:
    """响度归一化（EBU R128，适合视频号/抖音）"""
    tmp_path = str(Path(video_path).with_suffix(".tmp.mp4"))

    cmd = (
        f'ffmpeg -y -i "{video_path}" '
        f'-af "loudnorm=I={target_lufs}:TP=-1.5:LRA=11" '
        f'-c:v copy -c:a aac -b:a 192k '
        f'"{tmp_path}" -loglevel warning'
    )

    rc, _, stderr = _run_ffmpeg(cmd, timeout=300)
    if rc == 0 and Path(tmp_path).exists():
        Path(video_path).unlink()
        Path(tmp_path).rename(video_path)
        logger.info(f"响度归一化完成: {target_lufs} LUFS")
        return True
    else:
        logger.warning(f"响度归一化失败（跳过）: {stderr[-200:]}")
        try:
            Path(tmp_path).unlink(missing_ok=True)
        except Exception:
            pass
        return True  # 不阻塞流程


# ─────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────
def run_step6(
    manifest: Manifest,
    output_manifest: str,
    segments_dir: str,
    output_video: str,
    bgm_path: Optional[str] = None,
    bgm_volume: float = 0.15,
    bgm_ducking: bool = True,
    normalize_loudness: bool = True,
) -> bool:
    """
    执行 Step 6：拼接合成 final.mp4

    :param manifest: 输入 Manifest
    :param output_manifest: 更新后 manifest.json 路径
    :param segments_dir: segments 目录
    :param output_video: 输出 final.mp4 路径
    :param bgm_path: BGM 文件路径（可选）
    :param bgm_volume: BGM 音量
    :param bgm_ducking: 是否 ducking
    :param normalize_loudness: 是否响度归一化
    :return: 是否成功
    """
    logger.info("=" * 50)
    logger.info("Step 6: 拼接合成 final.mp4")

    # 收集已渲染的片段（按 index 排序）
    done_segments = [
        seg for seg in manifest.segments
        if seg.render_ref.status in ("done", "failed")  # failed 也有占位片段
    ]
    done_segments.sort(key=lambda s: s.index)

    segment_paths = []
    for seg in done_segments:
        seg_path = str(Path(segments_dir) / f"seg_{seg.index:04d}.mp4")
        if Path(seg_path).exists():
            segment_paths.append(seg_path)
        else:
            logger.warning(f"  [seg {seg.index}] 片段文件不存在: {seg_path}")

    if not segment_paths:
        logger.error("没有可拼接的片段文件")
        return False

    logger.info(f"  共 {len(segment_paths)} 个片段待拼接")

    Path(output_video).parent.mkdir(parents=True, exist_ok=True)

    # 先拼接视频
    concat_tmp = str(Path(output_video).with_suffix(".concat.mp4"))
    if not concat_segments(segment_paths, concat_tmp, fps=manifest.global_style.fps):
        return False

    # 混合音轨（使用整段旁白）
    voice_path = manifest.audio_path
    if voice_path and Path(voice_path).exists():
        success = mix_audio(
            video_path=concat_tmp,
            voice_path=voice_path,
            output_path=output_video,
            bgm_path=bgm_path,
            bgm_volume=bgm_volume,
            bgm_ducking=bgm_ducking,
            normalize_loudness=normalize_loudness,
        )
        # 清理临时文件
        try:
            Path(concat_tmp).unlink(missing_ok=True)
        except Exception:
            pass
    else:
        # 无旁白，直接使用拼接结果
        logger.warning("  未找到旁白音频，使用各段自带音频")
        Path(concat_tmp).rename(output_video)
        success = True

    if success and Path(output_video).exists():
        size_mb = Path(output_video).stat().st_size / 1024 / 1024
        logger.info(f"  final.mp4 生成成功: {output_video} ({size_mb:.1f} MB)")
        manifest.final_video = output_video
        manifest.build_status = "done"
    else:
        manifest.build_status = "failed"

    Path(output_manifest).parent.mkdir(parents=True, exist_ok=True)
    manifest.save(output_manifest)
    logger.info(f"Manifest 已更新: {output_manifest}")

    return success
