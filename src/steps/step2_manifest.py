"""
Step 2：SRT → Manifest 生成（v2）

关键变更：
  - Segment 标识策略升级为 content_key + occurrence_index
  - segment_key = content_key + '#' + occurrence_index
  - 不使用 start_time 作为主键
  - 支持短字幕合并（< min_duration）和长字幕拆分（> max_duration）
"""
from __future__ import annotations
import os
from typing import List, Optional, Dict
from datetime import datetime

from src.core.models import Manifest, Segment, AudioRef, GlobalStyle
from src.utils.srt_utils import (
    parse_srt,
    SRTEntry,
    estimate_text_width_px,
    split_text_deterministic,
    _get_safe_subtitle_width,
)
from src.utils.logger import get_logger

logger = get_logger("step2_manifest")

# 默认时长限制
DEFAULT_MIN_DURATION = 1.5   # 秒：低于此值自动合并到前/后段
DEFAULT_MAX_DURATION = 8.0   # 秒：超过此值自动拆段


def _assign_occurrence_index(entries: List[SRTEntry]) -> List[Dict]:
    """
    为每个 SRT 条目分配 occurrence_index（同 content_key 的第几次出现）。
    返回 [{entry, content_key, occurrence_index}, ...]
    """
    count: Dict[str, int] = {}
    result = []
    for entry in entries:
        ck = Segment.compute_content_key(entry.text)
        count[ck] = count.get(ck, 0) + 1
        result.append({
            "entry": entry,
            "content_key": ck,
            "occurrence_index": count[ck],
        })
    return result


def _merge_short_entries(
    items: List[Dict],
    min_duration: float,
    safe_width_px: int,
    font_size: int,
    max_duration: float,
) -> List[Dict]:
    """
    合并过短的条目（< min_duration）到相邻段。
    合并规则：优先合并到前一段；若是第一段则合并到后一段。
    """
    if not items:
        return items

    merged = []
    i = 0
    while i < len(items):
        item = items[i]
        entry = item["entry"]
        duration = entry.end - entry.start

        if duration < min_duration and len(items) > 1:
            if merged:
                # 合并到前一段
                prev = merged[-1]
                prev_entry = prev["entry"]
                merged_text = f"{prev_entry.text} {entry.text}".strip()
                merged_duration = entry.end - prev_entry.start
                if (
                    estimate_text_width_px(merged_text, font_size) <= safe_width_px
                    and merged_duration <= max_duration
                ):
                    prev_entry.end = entry.end
                    prev_entry.text = merged_text
                    prev["content_key"] = Segment.compute_content_key(prev_entry.text)
                    logger.debug(f"  合并短段 [{entry.text[:20]}] → 前一段")
                else:
                    merged.append(item)
            elif i + 1 < len(items):
                # 合并到后一段
                next_item = items[i + 1]
                next_entry = next_item["entry"]
                merged_text = f"{entry.text} {next_entry.text}".strip()
                merged_duration = next_entry.end - entry.start
                if (
                    estimate_text_width_px(merged_text, font_size) <= safe_width_px
                    and merged_duration <= max_duration
                ):
                    next_entry.start = entry.start
                    next_entry.text = merged_text
                    next_item["content_key"] = Segment.compute_content_key(next_entry.text)
                    logger.debug(f"  合并短段 [{entry.text[:20]}] → 后一段")
                else:
                    merged.append(item)
        else:
            merged.append(item)
        i += 1

    return merged


def _split_long_entries(
    items: List[Dict],
    max_duration: float,
    safe_width_px: int,
    font_size: int,
) -> List[Dict]:
    """
    拆分过长的条目（> max_duration）。
    """
    result = []
    for item in items:
        entry = item["entry"]
        duration = entry.end - entry.start
        width_px = estimate_text_width_px(entry.text, font_size)

        if duration <= max_duration and width_px <= safe_width_px:
            result.append(item)
            continue

        sentences = split_text_deterministic(
            text=entry.text,
            safe_width_px=safe_width_px,
            font_size=font_size,
        )

        if len(sentences) <= 1:
            n = max(2, int(duration / max_duration) + 1)
            text_value = entry.text.strip() or "[split]"
            sentences = [text_value] * n

        if len(sentences) >= 2:
            n = len(sentences)
            seg_dur = duration / n
            for j, sent in enumerate(sentences):
                new_entry = SRTEntry(
                    index=entry.index,
                    start=round(entry.start + j * seg_dur, 3),
                    end=round(entry.end if j == n - 1 else (entry.start + (j + 1) * seg_dur), 3),
                    text=sent,
                )
                ck = Segment.compute_content_key(sent)
                result.append({"entry": new_entry, "content_key": ck, "occurrence_index": 0})
            logger.debug(f"  拆分长段 [{entry.text[:20]}...] → {n} 段")

    # 重新分配 occurrence_index
    count: Dict[str, int] = {}
    for item in result:
        ck = item["content_key"]
        count[ck] = count.get(ck, 0) + 1
        item["occurrence_index"] = count[ck]

    return result


def srt_to_manifest(
    srt_path: str,
    audio_path: str,
    project_id: str,
    global_style: Optional[GlobalStyle] = None,
    min_duration: float = DEFAULT_MIN_DURATION,
    max_duration: float = DEFAULT_MAX_DURATION,
) -> Manifest:
    """
    将 SRT 文件解析为 Manifest（v2，使用 segment_key 策略）。
    """
    if global_style is None:
        global_style = GlobalStyle()

    logger.info("=" * 50)
    logger.info("Step 2: SRT → Manifest 生成 (v2)")
    logger.info(f"  SRT: {srt_path}")
    logger.info(f"  音频: {audio_path}")
    logger.info("=" * 50)

    entries = parse_srt(srt_path)
    if not entries:
        raise ValueError(f"SRT 文件为空或解析失败: {srt_path}")
    logger.info(f"  解析 SRT: {len(entries)} 条")

    safe_width_px = _get_safe_subtitle_width(global_style.resolution_w, global_style.font_size)

    items = _assign_occurrence_index(entries)
    items = _merge_short_entries(
        items,
        min_duration=min_duration,
        safe_width_px=safe_width_px,
        font_size=global_style.font_size,
        max_duration=max_duration,
    )
    logger.info(f"  合并短段后: {len(items)} 条")
    items = _split_long_entries(
        items,
        max_duration=max_duration,
        safe_width_px=safe_width_px,
        font_size=global_style.font_size,
    )
    logger.info(f"  拆分长段后: {len(items)} 条")

    segments: List[Segment] = []
    for idx, item in enumerate(items, start=1):
        entry = item["entry"]
        content_key = item["content_key"]
        occurrence_index = item["occurrence_index"]
        segment_key = Segment.compute_segment_key(content_key, occurrence_index)

        seg = Segment(
            segment_key=segment_key,
            content_key=content_key,
            index=idx,
            start=entry.start,
            end=entry.end,
            duration=round(entry.end - entry.start, 3),
            text=entry.text,
            audio_ref=AudioRef(
                type="full",
                path=audio_path,
                trim_start=entry.start,
                trim_end=entry.end,
            ),
        )
        segments.append(seg)
        logger.debug(
            f"  Segment [{idx:03d}] key={segment_key[:20]} "
            f"{entry.start:.2f}→{entry.end:.2f}s '{entry.text[:30]}'"
        )

    manifest = Manifest(
        project_id=project_id,
        build_id=datetime.utcnow().isoformat() + "Z",
        global_style=global_style,
        segments=segments,
        audio_path=audio_path,
        build_status="pending",
    )

    logger.info(f"  生成 Manifest: {len(segments)} 段")
    if segments:
        total_dur = segments[-1].end - segments[0].start
        avg_dur = sum(s.duration for s in segments) / len(segments)
        logger.info(f"  总时长: {total_dur:.1f}s，平均段时长: {avg_dur:.2f}s")

    return manifest


def run_step2(
    srt_path: str,
    audio_path: str,
    project_id: str,
    output_manifest: str,
    global_style: Optional[GlobalStyle] = None,
    min_duration: float = DEFAULT_MIN_DURATION,
    max_duration: float = DEFAULT_MAX_DURATION,
) -> Manifest:
    """Step 2 完整执行：SRT → Manifest，并保存到文件。"""
    manifest = srt_to_manifest(
        srt_path=srt_path,
        audio_path=audio_path,
        project_id=project_id,
        global_style=global_style,
        min_duration=min_duration,
        max_duration=max_duration,
    )
    os.makedirs(os.path.dirname(output_manifest), exist_ok=True)
    manifest.save(output_manifest)
    logger.info(f"  Manifest 已保存: {output_manifest}")
    return manifest
