"""
Step 4：素材执行（检索/生成/复用，v2）

关键变更：
  - 缓存路径：assets/generated/{content_key}_{plan_hash}.{ext}
  - 命中条件：同 content_key 且 plan_hash 相同 → 素材复用
  - asset_refs 改为 List[AssetRef]，含 asset_hash（用于 render_hash 计算）
  - 支持只处理指定 segment_keys（增量更新时只处理 need_new_assets）

优先级：PDF 图表 > 自有素材库 > AI 生成图片 > 通用模板兜底
"""
from __future__ import annotations
import os
import hashlib
import shutil
from pathlib import Path
from typing import List, Optional, Tuple

from openai import OpenAI

from src.core.models import Manifest, Segment, VisualPlan, AssetRef
from src.utils.logger import get_logger

logger = get_logger("step4_assets")


def _file_hash(path: str) -> str:
    """计算文件内容哈希（用于 asset_hash）"""
    h = hashlib.md5()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()[:12]
    except Exception:
        return "000000000000"


def _asset_cache_path(generated_dir: str, content_key: str, plan_hash: str, ext: str = "png") -> str:
    """返回素材缓存路径：assets/generated/{content_key}_{plan_hash}.{ext}"""
    return os.path.join(generated_dir, f"{content_key}_{plan_hash}.{ext}")


def _find_cached_asset(generated_dir: str, content_key: str, plan_hash: str) -> Optional[str]:
    """
    检查素材缓存：同 content_key 且 plan_hash 相同 → 命中
    返回已存在的缓存文件路径，否则返回 None
    """
    for ext in ("png", "jpg", "jpeg", "mp4"):
        path = _asset_cache_path(generated_dir, content_key, plan_hash, ext)
        if os.path.exists(path):
            return path
    return None


# ─────────────────────────────────────────────
# 1. PDF 图表素材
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
# 4. 通用模板兜底
# ─────────────────────────────────────────────
def generate_template_asset(
    output_path: str,
    width: int = 1080,
    height: int = 1920,
    text: str = "",
) -> str:
    """生成通用背景图（深色渐变）"""
    try:
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (width, height), color=(10, 10, 26))
        draw = ImageDraw.Draw(img)
        for y in range(height):
            ratio = y / height
            r = int(10 + ratio * 20)
            g = int(10 + ratio * 5)
            b = int(26 + ratio * 40)
            draw.line([(0, y), (width, y)], fill=(r, g, b))
        for x in range(0, width, 80):
            draw.line([(x, 0), (x, height)], fill=(30, 30, 50), width=1)
        for y in range(0, height, 80):
            draw.line([(0, y), (width, y)], fill=(30, 30, 50), width=1)
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, "PNG")
        return output_path
    except ImportError:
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
    enable_ai_image: bool = True,
    resolution: Tuple[int, int] = (1080, 1920),
) -> Segment:
    """
    为单个 Segment 解析素材，更新 segment.asset_refs 和 segment.visual_plan.asset_path。

    缓存策略：
      - 缓存路径：assets/generated/{content_key}_{plan_hash}.{ext}
      - 命中条件：同 content_key 且 plan_hash 相同 → 直接复用

    优先级：PDF 图表 > 素材库 > AI 图片 > 通用模板
    """
    vp = segment.visual_plan
    plan_hash = segment.plan_hash or "nohash"
    content_key = segment.content_key

    # ── 缓存检查 ──
    cached = _find_cached_asset(generated_dir, content_key, plan_hash)
    if cached:
        logger.debug(f"  [seg {segment.index}] 素材缓存命中: {os.path.basename(cached)}")
        asset_hash = _file_hash(cached)
        if vp:
            vp.asset_path = cached
        segment.asset_refs = [AssetRef(kind="cached", path=cached, asset_hash=asset_hash)]
        return segment

    asset_path = None
    vp_type = vp.type if vp else "template"

    # 1. PDF 图表
    if vp_type == "pdf_chart" and vp:
        asset_path = resolve_pdf_asset(vp, project_root)
        if asset_path:
            logger.info(f"  [seg {segment.index}] 使用 PDF 图表: {os.path.basename(asset_path)}")

    # 2. 素材库
    if not asset_path and vp and vp.keywords:
        asset_path = search_library_asset(vp.keywords, library_dir)
        if asset_path:
            logger.info(f"  [seg {segment.index}] 使用素材库: {os.path.basename(asset_path)}")

    # 3. AI 图片生成
    if not asset_path and enable_ai_image and vp and vp.prompt and vp_type in ("ai_image", "broll"):
        ai_size = f"{resolution[0]}x{resolution[1]}"
        ai_output = _asset_cache_path(generated_dir, content_key, plan_hash, "png")
        asset_path = generate_ai_image(
            prompt=vp.prompt,
            output_path=ai_output,
            size=ai_size,
        )

    # 4. 通用模板兜底
    if not asset_path:
        logger.info(f"  [seg {segment.index}] 使用通用模板背景")
        template_path = _asset_cache_path(generated_dir, content_key, plan_hash, "png")
        asset_path = generate_template_asset(
            output_path=template_path,
            width=resolution[0],
            height=resolution[1],
            text=segment.text,
        )

    # ── 统一复制到缓存路径 ──
    cache_path = _asset_cache_path(generated_dir, content_key, plan_hash, "png")
    if asset_path and asset_path != cache_path:
        os.makedirs(generated_dir, exist_ok=True)
        shutil.copy2(asset_path, cache_path)
        asset_path = cache_path

    # 计算 asset_hash
    asset_hash = _file_hash(asset_path) if asset_path else "000000000000"

    if vp:
        vp.asset_path = asset_path
    segment.asset_refs = [
        AssetRef(
            kind=vp_type if vp else "template",
            path=asset_path or "",
            asset_hash=asset_hash,
        )
    ]

    return segment


# ─────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────
def run_step4(
    manifest: Manifest,
    output_manifest: str,
    project_root: str,
    target_segment_keys: Optional[List[str]] = None,
    enable_ai_image: bool = True,
) -> Manifest:
    """
    执行 Step 4：为 Segment 解析素材（v2）

    :param manifest: 输入 Manifest
    :param output_manifest: 更新后 manifest.json 路径
    :param project_root: 项目根目录
    :param target_segment_keys: 只处理这些 segment_key（None=全部）
    :param enable_ai_image: 是否启用 AI 图片生成
    :return: 更新后的 Manifest
    """
    logger.info("=" * 50)
    logger.info("Step 4: 素材执行（检索/生成/复用，v2）")

    generated_dir = str(Path(project_root) / "assets" / "generated")
    library_dir = str(Path(project_root) / "assets" / "library")
    resolution = (manifest.global_style.resolution_w, manifest.global_style.resolution_h)

    target_keys = set(target_segment_keys) if target_segment_keys else None
    processed = 0
    skipped = 0

    for seg in manifest.segments:
        if target_keys and seg.segment_key not in target_keys:
            skipped += 1
            continue

        logger.info(f"  处理素材 [{seg.index}/{len(manifest.segments)}]: {seg.text[:30]}...")
        resolve_asset_for_segment(
            segment=seg,
            project_root=project_root,
            generated_dir=generated_dir,
            library_dir=library_dir,
            enable_ai_image=enable_ai_image,
            resolution=resolution,
        )
        processed += 1

    logger.info(f"Step 4 完成: 处理 {processed} 段素材，跳过 {skipped} 段")

    os.makedirs(os.path.dirname(output_manifest), exist_ok=True)
    manifest.save(output_manifest)
    logger.info(f"Manifest 已更新: {output_manifest}")

    return manifest
