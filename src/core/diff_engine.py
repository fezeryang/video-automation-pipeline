"""
增量更新 Diff 引擎

对比 old_manifest 与 new_manifest，找出：
- added：新增段落
- removed：删除段落
- changed：文本或时间变动
- unchanged：完全不变（可复用所有产物）

判定规则：
- text 变化（normalize 后）→ changed
- start/end 变化超过阈值（默认 0.2s）→ changed
- style_version 变化 → 全部 changed
"""
from __future__ import annotations
from typing import Dict, List, Optional
from pathlib import Path

from src.core.models import Manifest, Segment, DiffResult
from src.utils.logger import get_logger

logger = get_logger("diff_engine")


def compute_diff(
    old_manifest: Manifest,
    new_manifest: Manifest,
    time_threshold: float = 0.2,
) -> DiffResult:
    """
    计算两个 Manifest 之间的差异。

    :param old_manifest: 旧版本 Manifest
    :param new_manifest: 新版本 Manifest
    :param time_threshold: 时间变化阈值（秒）
    :return: DiffResult
    """
    diff = DiffResult()

    old_by_id: Dict[str, Segment] = {s.segment_id: s for s in old_manifest.segments}
    new_by_id: Dict[str, Segment] = {s.segment_id: s for s in new_manifest.segments}

    old_ids = set(old_by_id.keys())
    new_ids = set(new_by_id.keys())

    # 新增
    diff.added = sorted(new_ids - old_ids)

    # 删除
    diff.removed = sorted(old_ids - new_ids)

    # 检查全局样式变化（触发全量重渲）
    style_changed = (
        old_manifest.global_style.style_version != new_manifest.global_style.style_version
    )
    if style_changed:
        logger.warning(f"全局样式版本变化: {old_manifest.global_style.style_version} → {new_manifest.global_style.style_version}")
        logger.warning("所有段落将被标记为 changed")

    # 对比共有段落
    common_ids = old_ids & new_ids
    for seg_id in sorted(common_ids):
        old_seg = old_by_id[seg_id]
        new_seg = new_by_id[seg_id]

        if style_changed:
            diff.changed.append(seg_id)
            continue

        # 文本变化（normalize 后）
        old_norm = Segment.normalize_text(old_seg.text)
        new_norm = Segment.normalize_text(new_seg.text)
        text_changed = old_norm != new_norm

        # 时间变化
        start_changed = abs(old_seg.start - new_seg.start) > time_threshold
        end_changed = abs(old_seg.end - new_seg.end) > time_threshold
        duration_changed = abs(old_seg.duration - new_seg.duration) > time_threshold

        if text_changed or start_changed or end_changed or duration_changed:
            diff.changed.append(seg_id)
            reasons = []
            if text_changed:
                reasons.append(f"text: '{old_seg.text[:20]}' → '{new_seg.text[:20]}'")
            if start_changed:
                reasons.append(f"start: {old_seg.start:.2f} → {new_seg.start:.2f}")
            if duration_changed:
                reasons.append(f"duration: {old_seg.duration:.2f} → {new_seg.duration:.2f}")
            logger.debug(f"  changed [{seg_id[:8]}]: {', '.join(reasons)}")
        else:
            diff.unchanged.append(seg_id)

    logger.info(
        f"Diff 结果: added={len(diff.added)}, removed={len(diff.removed)}, "
        f"changed={len(diff.changed)}, unchanged={len(diff.unchanged)}"
    )
    return diff


def apply_diff_to_new_manifest(
    old_manifest: Manifest,
    new_manifest: Manifest,
    diff: DiffResult,
    segments_dir: str,
) -> Manifest:
    """
    将旧 manifest 的产物状态（render_ref、visual_plan、asset_refs）
    复制到新 manifest 的 unchanged 段落，实现缓存复用。

    :param old_manifest: 旧版本 Manifest
    :param new_manifest: 新版本 Manifest（将被修改）
    :param diff: DiffResult
    :param segments_dir: segments 目录（用于检查文件是否存在）
    :return: 更新后的 new_manifest
    """
    old_by_id = {s.segment_id: s for s in old_manifest.segments}
    unchanged_ids = set(diff.unchanged)

    for seg in new_manifest.segments:
        if seg.segment_id not in unchanged_ids:
            continue

        old_seg = old_by_id.get(seg.segment_id)
        if not old_seg:
            continue

        # 复用旧的 visual_plan（如果存在）
        if old_seg.visual_plan and seg.visual_plan is None:
            seg.visual_plan = old_seg.visual_plan

        # 复用旧的 asset_refs
        if old_seg.asset_refs:
            seg.asset_refs = old_seg.asset_refs

        # 复用旧的 render_ref（如果文件存在）
        old_seg_video = str(Path(segments_dir) / f"seg_{old_seg.index:04d}.mp4")
        new_seg_video = str(Path(segments_dir) / f"seg_{seg.index:04d}.mp4")

        if old_seg.render_ref.status == "done" and Path(old_seg_video).exists():
            # 如果 index 变了，需要复制文件
            if old_seg.index != seg.index and not Path(new_seg_video).exists():
                import shutil
                shutil.copy2(old_seg_video, new_seg_video)
                logger.debug(f"  复制片段: seg_{old_seg.index:04d} → seg_{seg.index:04d}")

            seg.render_ref.segment_video = new_seg_video
            seg.render_ref.status = "done"
            seg.render_ref.hash = old_seg.render_ref.hash
            logger.debug(f"  复用产物: [{seg.segment_id[:8]}] seg_{seg.index:04d}.mp4")

    return new_manifest


def get_segments_to_rebuild(
    manifest: Manifest,
    diff: DiffResult,
) -> List[str]:
    """
    获取需要重建的 segment_id 列表（added + changed）
    """
    return diff.added + diff.changed
