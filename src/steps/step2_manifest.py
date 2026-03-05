"""
Step 2：SRT → Manifest（分段工程清单）生成

将 subtitle.srt 解析为 manifest.json，每段记录：
- 时间范围、文本、音频引用、segment_id（稳定哈希）
- visual_plan（初始为 null，Step 3 填充）
- render_ref（初始 pending）
"""
from __future__ import annotations
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from src.core.models import (
    Manifest, Segment, AudioRef, GlobalStyle, SRTEntry
)
from src.core.config import ProjectConfig, BuildParams
from src.utils.srt_utils import parse_srt
from src.utils.logger import get_logger

logger = get_logger("step2_manifest")


def srt_to_manifest(
    srt_path: str,
    audio_path: str,
    project_id: str,
    global_style: Optional[GlobalStyle] = None,
) -> Manifest:
    """
    将 SRT 文件转换为 Manifest 对象。

    :param srt_path: SRT 文件路径
    :param audio_path: 整段音频路径（用于 audio_ref）
    :param project_id: 项目 ID
    :param global_style: 全局样式配置
    :return: Manifest 对象
    """
    entries: List[SRTEntry] = parse_srt(srt_path)
    if not entries:
        raise ValueError(f"SRT 文件为空或解析失败: {srt_path}")

    style = global_style or GlobalStyle()
    segments: List[Segment] = []

    for entry in entries:
        seg_id = Segment.compute_id(entry.text, entry.start)
        audio_ref = AudioRef(
            type="full",
            path=audio_path,
            trim_start=entry.start,
            trim_end=entry.end,
        )
        seg = Segment(
            segment_id=seg_id,
            index=entry.index,
            start=entry.start,
            end=entry.end,
            duration=entry.duration,
            text=entry.text,
            audio_ref=audio_ref,
        )
        segments.append(seg)

    manifest = Manifest(
        project_id=project_id,
        version=datetime.utcnow().isoformat() + "Z",
        global_style=style,
        segments=segments,
        audio_path=audio_path,
    )

    logger.info(f"Manifest 生成完成: {len(segments)} 段, project_id={project_id}")
    return manifest


def run_step2(
    srt_path: str,
    audio_path: str,
    output_manifest: str,
    project_id: str,
    global_style: Optional[GlobalStyle] = None,
) -> Manifest:
    """
    执行 Step 2：SRT → Manifest

    :param srt_path: 输入 SRT 路径
    :param audio_path: 整段音频路径
    :param output_manifest: 输出 manifest.json 路径
    :param project_id: 项目 ID
    :param global_style: 全局样式（可选）
    :return: Manifest 对象
    """
    logger.info("=" * 50)
    logger.info("Step 2: SRT → Manifest 生成")
    logger.info(f"  SRT: {srt_path}")
    logger.info(f"  音频: {audio_path}")
    logger.info(f"  输出: {output_manifest}")
    logger.info("=" * 50)

    manifest = srt_to_manifest(srt_path, audio_path, project_id, global_style)

    Path(output_manifest).parent.mkdir(parents=True, exist_ok=True)
    manifest.save(output_manifest)
    logger.info(f"Manifest 已保存: {output_manifest}")

    # 打印摘要
    logger.info(f"  总段数: {len(manifest.segments)}")
    if manifest.segments:
        total_dur = manifest.segments[-1].end - manifest.segments[0].start
        logger.info(f"  总时长: {total_dur:.1f}s ({total_dur/60:.1f} 分钟)")
        avg_dur = sum(s.duration for s in manifest.segments) / len(manifest.segments)
        logger.info(f"  平均段时长: {avg_dur:.2f}s")

    return manifest
