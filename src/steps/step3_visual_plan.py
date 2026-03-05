"""
Step 3：字幕段 → 镜头/素材计划（Visual Plan 自动生成）

使用 LLM（GPT-4.1-mini）为每个 Segment 生成结构化 VisualPlan：
- 画面类型（pdf_chart / broll / ai_image / kinetic_text / template）
- 搜索关键词
- AI 生成提示词
- 镜头运动参数
- 叠加元素

支持缓存：plan_hash 不变则直接复用。
"""
from __future__ import annotations
import json
import hashlib
from pathlib import Path
from typing import List, Optional, Dict, Any

from openai import OpenAI

from src.core.models import Manifest, Segment, VisualPlan, MotionConfig, OverlayItem
from src.utils.logger import get_logger

logger = get_logger("step3_visual_plan")

# ─────────────────────────────────────────────
# LLM 提示词模板
# ─────────────────────────────────────────────
SYSTEM_PROMPT = """你是一位专业的短视频导演和视觉策划师。
你的任务是为每一条字幕文本生成一个结构化的"视觉计划"（visual_plan），用于指导视频制作。

输出必须是严格的 JSON 格式，包含以下字段：
{
  "type": "画面类型（从以下选择：pdf_chart/broll/ai_image/kinetic_text/template）",
  "keywords": ["搜索关键词1", "搜索关键词2", "搜索关键词3"],
  "prompt": "AI 图片生成提示词（英文，简洁描述画面内容和风格）",
  "motion": {
    "preset": "镜头运动（soft_kenburns/push_in/pan_left/pan_right/zoom_out/static）",
    "speed": 0.8
  },
  "overlay": [
    {"kind": "highlight/arrow/text", "target": "center/top/bottom", "strength": 0.6}
  ]
}

画面类型选择规则：
- pdf_chart：字幕涉及数据、图表、统计、报告内容
- broll：字幕涉及场景、人物、活动、地点
- ai_image：字幕涉及概念、抽象、情感、品牌
- kinetic_text：字幕是口号、标题、数字强调
- template：通用背景+字幕（兜底选项）

视频风格：科技感、简洁、9:16 竖屏，适合微信视频号/抖音。
"""

USER_PROMPT_TEMPLATE = """字幕文本："{text}"
时长：{duration:.1f}秒
上下文（前一句）："{prev_text}"
上下文（后一句）："{next_text}"

请生成该字幕的 visual_plan JSON："""


# ─────────────────────────────────────────────
# 缓存管理
# ─────────────────────────────────────────────
def _plan_cache_key(text: str, style_version: str) -> str:
    raw = f"{text.strip()}|{style_version}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


def _load_plan_cache(cache_dir: str, cache_key: str) -> Optional[Dict[str, Any]]:
    path = Path(cache_dir) / f"{cache_key}.json"
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def _save_plan_cache(cache_dir: str, cache_key: str, plan_dict: Dict[str, Any]) -> None:
    Path(cache_dir).mkdir(parents=True, exist_ok=True)
    path = Path(cache_dir) / f"{cache_key}.json"
    path.write_text(json.dumps(plan_dict, ensure_ascii=False, indent=2), encoding="utf-8")


# ─────────────────────────────────────────────
# 单段 Visual Plan 生成
# ─────────────────────────────────────────────
def generate_visual_plan_for_segment(
    segment: Segment,
    prev_text: str = "",
    next_text: str = "",
    style_version: str = "v1",
    cache_dir: Optional[str] = None,
    llm_model: str = "gpt-4.1-mini",
) -> VisualPlan:
    """
    为单个 Segment 生成 VisualPlan（带缓存）。
    """
    cache_key = _plan_cache_key(segment.text, style_version)

    # 尝试缓存命中
    if cache_dir:
        cached = _load_plan_cache(cache_dir, cache_key)
        if cached:
            logger.debug(f"  [seg {segment.index}] 命中缓存: {cache_key}")
            return VisualPlan.from_dict(cached)

    # 调用 LLM
    client = OpenAI()
    user_msg = USER_PROMPT_TEMPLATE.format(
        text=segment.text,
        duration=segment.duration,
        prev_text=prev_text,
        next_text=next_text,
    )

    try:
        response = client.chat.completions.create(
            model=llm_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
        )
        plan_dict = json.loads(response.choices[0].message.content)
        logger.debug(f"  [seg {segment.index}] LLM 生成 visual_plan: type={plan_dict.get('type')}")
    except Exception as e:
        logger.warning(f"  [seg {segment.index}] LLM 调用失败: {e}，使用 template 兜底")
        plan_dict = {
            "type": "template",
            "keywords": segment.text[:20].split(),
            "prompt": f"clean background with text: {segment.text[:50]}",
            "motion": {"preset": "static", "speed": 1.0},
            "overlay": [],
        }

    # 构建 VisualPlan 对象
    motion = MotionConfig(
        preset=plan_dict.get("motion", {}).get("preset", "soft_kenburns"),
        speed=plan_dict.get("motion", {}).get("speed", 0.8),
    )
    overlay = [
        OverlayItem(**o) for o in plan_dict.get("overlay", [])
        if isinstance(o, dict) and "kind" in o
    ]
    vp = VisualPlan(
        type=plan_dict.get("type", "template"),
        keywords=plan_dict.get("keywords", []),
        prompt=plan_dict.get("prompt", ""),
        motion=motion,
        overlay=overlay,
    )

    # 保存缓存
    if cache_dir:
        _save_plan_cache(cache_dir, cache_key, vp.to_dict())

    return vp


# ─────────────────────────────────────────────
# 批量生成（支持只处理指定 segment_ids）
# ─────────────────────────────────────────────
def run_step3(
    manifest: Manifest,
    output_manifest: str,
    cache_dir: Optional[str] = None,
    target_segment_ids: Optional[List[str]] = None,
    llm_model: str = "gpt-4.1-mini",
) -> Manifest:
    """
    执行 Step 3：为 Manifest 中的 Segment 生成 Visual Plan

    :param manifest: 输入 Manifest
    :param output_manifest: 更新后 manifest.json 输出路径
    :param cache_dir: 缓存目录（可选）
    :param target_segment_ids: 只处理这些 segment_id（None=全部）
    :param llm_model: LLM 模型名
    :return: 更新后的 Manifest
    """
    logger.info("=" * 50)
    logger.info("Step 3: 字幕段 → Visual Plan 生成")
    style_version = manifest.global_style.style_version
    segments = manifest.segments

    target_ids = set(target_segment_ids) if target_segment_ids else None
    processed = 0
    skipped = 0

    for i, seg in enumerate(segments):
        if target_ids and seg.segment_id not in target_ids:
            skipped += 1
            continue

        # 已有 visual_plan 且不在目标列表中，跳过
        if seg.visual_plan is not None and target_ids is None:
            skipped += 1
            continue

        prev_text = segments[i - 1].text if i > 0 else ""
        next_text = segments[i + 1].text if i < len(segments) - 1 else ""

        logger.info(f"  生成 visual_plan [{i+1}/{len(segments)}]: {seg.text[:30]}...")
        vp = generate_visual_plan_for_segment(
            segment=seg,
            prev_text=prev_text,
            next_text=next_text,
            style_version=style_version,
            cache_dir=cache_dir,
            llm_model=llm_model,
        )
        seg.visual_plan = vp
        processed += 1

    logger.info(f"Step 3 完成: 处理 {processed} 段, 跳过 {skipped} 段")

    # 保存更新后的 manifest
    Path(output_manifest).parent.mkdir(parents=True, exist_ok=True)
    manifest.save(output_manifest)
    logger.info(f"Manifest 已更新: {output_manifest}")

    return manifest
