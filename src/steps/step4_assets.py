"""
Step 4：素材执行（检索/生成/复用）

按照 visual_plan 为每段获取可渲染素材：
优先级：PDF 图表 > 自有素材库 > AI 生成图片 > 通用模板

支持缓存：plan_hash 不变则直接复用已生成素材。
"""
from __future__ import annotations
import os
import hashlib
import json
import shutil
from pathlib import Path
from typing import List, Optional, Dict

from openai import OpenAI

from src.core.models import Manifest, Segment, VisualPlan
from src.utils.logger import get_logger

logger = get_logger("step4_assets")


# ─────────────────────────────────────────────
# 素材缓存 key
# ─────────────────────────────────────────────
def _asset_cache_key(segment_id: str, vp: VisualPlan, style_version: str) -> str:
    plan_str = json.dumps(vp.to_dict(), sort_keys=True)
    raw = f"{segment_id}|{plan_str}|{style_version}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


# ─────────────────────────────────────────────
# 1. PDF 图表素材（直接复用抽取的图片）
# ─────────────────────────────────────────────
def resolve_pdf_asset(vp: VisualPlan, project_root: str) -> Optional[str]:
    """从 visual_plan.use_pdf_assets 中找到对应图片"""
    for ref in vp.use_pdf_assets:
        img_path = Path(project_root) / ref.get("image", "")
        if img_path.exists():
            return str(img_path)
    return None


# ─────────────────────────────────────────────
# 2. 自有素材库检索
# ─────────────────────────────────────────────
def search_library_asset(keywords: List[str], library_dir: str) -> Optional[str]:
    """在素材库中按关键词检索图片/视频"""
    lib = Path(library_dir)
    if not lib.exists():
        return None

    # 简单实现：按文件名关键词匹配
    for kw in keywords:
        kw_lower = kw.lower()
        for ext in ("*.jpg", "*.jpeg", "*.png", "*.mp4", "*.mov"):
            for f in lib.glob(f"**/{ext}"):
                if kw_lower in f.stem.lower():
                    return str(f)
    return None


# ─────────────────────────────────────────────
# 3. AI 图片生成（DALL-E 3）
# ─────────────────────────────────────────────
def generate_ai_image(
    prompt: str,
    output_path: str,
    size: str = "1024x1792",
    model: str = "dall-e-3",
) -> Optional[str]:
    """调用 DALL-E 生成图片并保存到 output_path"""
    try:
        import requests
        client = OpenAI()
        logger.info(f"  AI 图片生成: {prompt[:60]}...")
        response = client.images.generate(
            model=model,
            prompt=prompt,
            size=size,
            quality="standard",
            n=1,
        )
        image_url = response.data[0].url
        # 下载图片
        img_data = requests.get(image_url, timeout=30).content
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(img_data)
        logger.info(f"  AI 图片已保存: {output_path}")
        return output_path
    except Exception as e:
        logger.warning(f"  AI 图片生成失败: {e}")
        return None


# ─────────────────────────────────────────────
# 4. 通用模板兜底（纯色背景图）
# ─────────────────────────────────────────────
def generate_template_asset(
    output_path: str,
    width: int = 1080,
    height: int = 1920,
    bg_color: str = "#0a0a1a",
    text: str = "",
) -> str:
    """生成通用背景图（深色渐变，可选文字）"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        import numpy as np

        # 创建渐变背景
        img = Image.new("RGB", (width, height), color=(10, 10, 26))
        draw = ImageDraw.Draw(img)

        # 渐变效果（从深蓝到深紫）
        for y in range(height):
            ratio = y / height
            r = int(10 + ratio * 20)
            g = int(10 + ratio * 5)
            b = int(26 + ratio * 40)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        # 添加轻微网格纹理
        for x in range(0, width, 80):
            draw.line([(x, 0), (x, height)], fill=(255, 255, 255, 10), width=1)
        for y in range(0, height, 80):
            draw.line([(0, y), (width, y)], fill=(255, 255, 255, 10), width=1)

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, "PNG")
        return output_path

    except ImportError:
        # Pillow 不可用，创建纯色图片
        import subprocess
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        cmd = (
            f'ffmpeg -y -f lavfi -i color=c=0x0a0a1a:size={width}x{height}:rate=1 '
            f'-frames:v 1 "{output_path}" -loglevel error'
        )
        subprocess.run(cmd, shell=True)
        return output_path


# ─────────────────────────────────────────────
# 主素材解析逻辑
# ─────────────────────────────────────────────
def resolve_asset_for_segment(
    segment: Segment,
    project_root: str,
    generated_dir: str,
    library_dir: str,
    cache_dir: str,
    style_version: str = "v1",
    enable_ai_image: bool = True,
    resolution: tuple = (1080, 1920),
) -> str:
    """
    为单个 Segment 解析素材，返回素材文件路径。

    优先级：PDF 图表 > 素材库 > AI 图片 > 通用模板
    """
    vp = segment.visual_plan
    if vp is None:
        logger.warning(f"  [seg {segment.index}] 无 visual_plan，使用模板")
        vp_type = "template"
    else:
        vp_type = vp.type

    # 缓存 key
    cache_key = _asset_cache_key(segment.segment_id, vp, style_version) if vp else segment.segment_id
    cached_path = Path(generated_dir) / f"{segment.segment_id}_{cache_key}.png"

    if cached_path.exists():
        logger.debug(f"  [seg {segment.index}] 素材缓存命中: {cached_path}")
        if vp:
            vp.asset_path = str(cached_path)
        return str(cached_path)

    asset_path = None

    # 1. PDF 图表
    if vp_type == "pdf_chart" and vp:
        asset_path = resolve_pdf_asset(vp, project_root)
        if asset_path:
            logger.info(f"  [seg {segment.index}] 使用 PDF 图表: {asset_path}")

    # 2. 素材库
    if not asset_path and vp and vp.keywords:
        asset_path = search_library_asset(vp.keywords, library_dir)
        if asset_path:
            logger.info(f"  [seg {segment.index}] 使用素材库: {asset_path}")

    # 3. AI 图片生成
    if not asset_path and enable_ai_image and vp and vp.prompt and vp_type == "ai_image":
        ai_output = str(cached_path).replace(".png", "_ai.png")
        asset_path = generate_ai_image(
            prompt=vp.prompt,
            output_path=ai_output,
            size=f"{resolution[0]}x{resolution[1]}",
        )

    # 4. 通用模板兜底
    if not asset_path:
        logger.info(f"  [seg {segment.index}] 使用通用模板背景")
        asset_path = generate_template_asset(
            output_path=str(cached_path),
            width=resolution[0],
            height=resolution[1],
            text=segment.text,
        )

    # 复制到缓存路径（统一命名）
    if asset_path and asset_path != str(cached_path):
        shutil.copy2(asset_path, str(cached_path))
        asset_path = str(cached_path)

    if vp:
        vp.asset_path = asset_path
    segment.asset_refs = [asset_path] if asset_path else []

    return asset_path or str(cached_path)


# ─────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────
def run_step4(
    manifest: Manifest,
    output_manifest: str,
    project_root: str,
    target_segment_ids: Optional[List[str]] = None,
    enable_ai_image: bool = True,
) -> Manifest:
    """
    执行 Step 4：为所有 Segment 解析素材

    :param manifest: 输入 Manifest
    :param output_manifest: 更新后 manifest.json 路径
    :param project_root: 项目根目录
    :param target_segment_ids: 只处理这些 segment_id（None=全部）
    :param enable_ai_image: 是否启用 AI 图片生成
    :return: 更新后的 Manifest
    """
    logger.info("=" * 50)
    logger.info("Step 4: 素材执行（检索/生成/复用）")

    generated_dir = str(Path(project_root) / "assets" / "generated")
    library_dir = str(Path(project_root) / "assets" / "library")
    cache_dir = str(Path(project_root) / "cache" / "search")
    style_version = manifest.global_style.style_version
    resolution = (manifest.global_style.resolution_w, manifest.global_style.resolution_h)

    target_ids = set(target_segment_ids) if target_segment_ids else None
    processed = 0

    for seg in manifest.segments:
        if target_ids and seg.segment_id not in target_ids:
            continue

        logger.info(f"  处理素材 [{seg.index}/{len(manifest.segments)}]: {seg.text[:30]}...")
        resolve_asset_for_segment(
            segment=seg,
            project_root=project_root,
            generated_dir=generated_dir,
            library_dir=library_dir,
            cache_dir=cache_dir,
            style_version=style_version,
            enable_ai_image=enable_ai_image,
            resolution=resolution,
        )
        processed += 1

    logger.info(f"Step 4 完成: 处理 {processed} 段素材")

    Path(output_manifest).parent.mkdir(parents=True, exist_ok=True)
    manifest.save(output_manifest)
    logger.info(f"Manifest 已更新: {output_manifest}")

    return manifest
