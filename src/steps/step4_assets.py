"""
Step 4：素材执行（检索/生成/复用，v3）

素材选择优先级（从高到低）：
  ① PDF 图表    — visual_plan.type == "pdf_chart" 且 PDF 中有对应图片
  ② Pexels 视频 — 搜索匹配关键词的竖屏/横屏视频（时长匹配，enable_pexels_video=True）
  ③ Pexels 图片 — 搜索匹配关键词的图片（视频无结果时 fallback，enable_pexels_photo=True）
  ④ AI 图片生成 — DALL-E 3 生成（enable_ai_image=True 时启用）
  ⑤ 通用模板    — PIL/FFmpeg 生成纯色背景（最终兜底，始终可用）

缓存策略（v2 不变）：
  - 图片缓存路径：assets/generated/{content_key}_{plan_hash}.png
  - 视频缓存路径：assets/pexels_cache/videos/pexels_{id}_{quality}.mp4
  - 命中条件：同 content_key 且 plan_hash 相同 → 素材复用
  - asset_refs 含 asset_hash（用于 render_hash 计算）

Pexels 配置：
  - 通过 PEXELS_API_KEY 环境变量或 run_step4() 参数传入
  - 搜索结果缓存：assets/pexels_cache/search_cache.json（避免重复 API 调用）
  - enable_pexels_video: 是否优先使用 Pexels 视频（默认 True）
  - enable_pexels_photo: 是否在视频无结果时用 Pexels 图片（默认 True）
"""
from __future__ import annotations
import os
import hashlib
import re
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple, Literal

from openai import OpenAI

from src.core.models import Manifest, Segment, VisualPlan, AssetRef
from src.utils.logger import get_logger

logger = get_logger("step4_assets")


SEMANTIC_HINTS = {
    "ai": ["artificial intelligence", "machine learning", "digital technology"],
    "人工智能": ["artificial intelligence", "machine learning", "digital technology"],
    "chatgpt": ["chatbot interface", "large language model"],
    "sora": ["ai video generation", "digital media"],
    "医疗": ["medical diagnosis", "hospital doctor"],
    "诊断": ["medical diagnosis", "healthcare technology"],
    "教育": ["classroom learning", "education technology"],
    "金融": ["financial market", "business analytics"],
    "数据": ["data analytics", "business chart"],
    "图表": ["data visualization", "statistics chart"],
    "机器人": ["robot automation", "smart factory"],
    "自动驾驶": ["self driving car", "autonomous vehicle"],
}

PROMPT_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "about", "vertical", "quality",
    "high", "clean", "modern", "visual", "scene", "style", "background", "cinematic",
}


def _normalize_keywords(raw_keywords: List[str], max_count: int = 6) -> List[str]:
    result: List[str] = []
    seen = set()
    for raw in raw_keywords:
        if not isinstance(raw, str):
            continue
        kw = re.sub(r"\s+", " ", raw.strip().lower()).replace("_", " ")
        if not kw or kw in seen:
            continue
        seen.add(kw)
        result.append(kw)
        if len(result) >= max_count:
            break
    return result


def _extract_prompt_terms(prompt: str, max_count: int = 3) -> List[str]:
    if not prompt:
        return []
    terms = []
    for token in re.findall(r"[a-zA-Z]{4,}", prompt.lower()):
        if token in PROMPT_STOPWORDS:
            continue
        terms.append(token)
        if len(terms) >= max_count:
            break
    return terms


def _expand_semantic_keywords(base_keywords: List[str], prompt: str, segment_text: str) -> List[str]:
    corpus = f"{' '.join(base_keywords)} {prompt} {segment_text}".lower()
    expanded = list(base_keywords)

    for trigger, mapped in SEMANTIC_HINTS.items():
        if trigger in corpus:
            expanded.extend(mapped)

    if re.search(r"\d+|万亿|增长|下降|%", corpus):
        expanded.extend(["data dashboard", "growth chart"])

    expanded.extend(_extract_prompt_terms(prompt))
    return _normalize_keywords(expanded)


def _effective_visual_type(vp_type: str, keywords: List[str]) -> str:
    if vp_type != "template":
        return vp_type

    joined = " ".join(keywords)
    if any(token in joined for token in ("chart", "analytics", "report", "statistics")):
        return "pdf_chart"
    if any(token in joined for token in ("medical", "education", "finance", "technology", "robot")):
        return "broll"
    return "template"


# ─────────────────────────────────────────────
# 缓存工具
# ─────────────────────────────────────────────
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
    视频优先（mp4），再找图片（png/jpg/jpeg）
    """
    for ext in ("mp4", "png", "jpg", "jpeg"):
        path = _asset_cache_path(generated_dir, content_key, plan_hash, ext)
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            return path
    return None


# ─────────────────────────────────────────────
# ① PDF 图表素材
# ─────────────────────────────────────────────
def resolve_pdf_asset(vp: VisualPlan, project_root: str) -> Optional[str]:
    """从 visual_plan.use_pdf_assets 中找到对应图片"""
    for ref in getattr(vp, "use_pdf_assets", []):
        img_path = Path(project_root) / ref.get("image", "")
        if img_path.exists():
            return str(img_path)
    return None


# ─────────────────────────────────────────────
# 本地素材库检索（辅助）
# ─────────────────────────────────────────────
def search_library_asset(keywords: List[str], library_dir: str) -> Optional[str]:
    """在本地素材库中按关键词检索图片/视频"""
    lib = Path(library_dir)
    if not lib.exists():
        return None
    for kw in keywords:
        kw_lower = kw.lower()
        for ext in ("*.mp4", "*.mov", "*.jpg", "*.jpeg", "*.png"):
            for f in lib.glob(f"**/{ext}"):
                if kw_lower in f.stem.lower():
                    return str(f)
    return None


# ─────────────────────────────────────────────
# ② Pexels 视频
# ─────────────────────────────────────────────
def fetch_pexels_video(
    keywords: List[str],
    visual_type: str,
    segment_duration: float,
    download_dir: str,
    cache_dir: str,
    api_key: str,
    aspect_ratio: str = "9:16",
) -> Optional[str]:
    """
    从 Pexels 搜索并下载最佳视频，返回本地 mp4 路径。
    失败时返回 None（不抛异常，让上层 fallback 到下一级）。
    """
    if not api_key:
        return None
    try:
        from src.utils.pexels_client import PexelsClient
        client = PexelsClient(
            api_key=api_key,
            cache_dir=cache_dir,
            aspect_ratio=aspect_ratio,
            preferred_quality="hd",
        )
        return client.fetch_best_video(
            keywords=keywords,
            visual_type=visual_type,
            segment_duration=segment_duration,
            download_dir=download_dir,
        )
    except Exception as e:
        logger.warning(f"  Pexels 视频获取失败: {e}")
        return None


# ─────────────────────────────────────────────
# ③ Pexels 图片
# ─────────────────────────────────────────────
def fetch_pexels_photo(
    keywords: List[str],
    visual_type: str,
    download_dir: str,
    cache_dir: str,
    api_key: str,
    aspect_ratio: str = "9:16",
) -> Optional[str]:
    """
    从 Pexels 搜索并下载最佳图片，返回本地 jpg 路径。
    失败时返回 None。
    """
    if not api_key:
        return None
    try:
        from src.utils.pexels_client import PexelsClient
        client = PexelsClient(
            api_key=api_key,
            cache_dir=cache_dir,
            aspect_ratio=aspect_ratio,
        )
        return client.fetch_best_photo(
            keywords=keywords,
            visual_type=visual_type,
            download_dir=download_dir,
        )
    except Exception as e:
        logger.warning(f"  Pexels 图片获取失败: {e}")
        return None


# ─────────────────────────────────────────────
# ④ AI 图片生成（DALL-E 3）
# ─────────────────────────────────────────────
def generate_ai_image(
    prompt: str,
    output_path: str,
    size: str = "1024x1792",
    model: str = "dall-e-3",
) -> Optional[str]:
    """调用 DALL-E 生成图片并保存到 output_path"""
    try:
        import requests as req
        client = OpenAI()
        logger.info(f"  AI 图片生成: {prompt[:60]}...")
        final_size: Literal["1024x1024", "1024x1792", "1792x1024"]
        if size == "1024x1024":
            final_size = "1024x1024"
        elif size == "1792x1024":
            final_size = "1792x1024"
        else:
            final_size = "1024x1792"

        response = client.images.generate(
            model=model,
            prompt=prompt,
            size=final_size,
            quality="standard",
            n=1,
        )
        data = response.data
        if not data:
            return None
        image_url = data[0].url
        if not image_url:
            return None
        img_data = req.get(image_url, timeout=30).content
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(img_data)
        logger.info(f"  AI 图片已保存: {output_path}")
        return output_path
    except Exception as e:
        logger.warning(f"  AI 图片生成失败: {e}")
        return None


# ─────────────────────────────────────────────
# ⑤ 通用模板兜底
# ─────────────────────────────────────────────
def generate_template_asset(
    output_path: str,
    width: int = 1080,
    height: int = 1920,
    text: str = "",
) -> str:
    """生成通用背景图（深色渐变 + 网格线），用 PIL 优先，FFmpeg 兜底"""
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
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        cmd = (
            f'ffmpeg -y -f lavfi -i color=c=0x0a0a1a:size={width}x{height}:rate=1 '
            f'-frames:v 1 "{output_path}" -loglevel error'
        )
        subprocess.run(cmd, shell=True)
        return output_path


# ─────────────────────────────────────────────
# 主素材解析逻辑（五级优先级）
# ─────────────────────────────────────────────
def resolve_asset_for_segment(
    segment: Segment,
    project_root: str,
    generated_dir: str,
    library_dir: str,
    pexels_api_key: str = "",
    enable_pexels_video: bool = True,
    enable_pexels_photo: bool = True,
    enable_ai_image: bool = False,
    resolution: Tuple[int, int] = (1080, 1920),
    aspect_ratio: str = "9:16",
) -> Segment:
    """
    为单个 Segment 解析素材，更新 segment.asset_refs 和 segment.visual_plan.asset_path。

    五级优先级（详见模块文档）。
    缓存命中时直接返回，不重新下载/生成。
    """
    vp = segment.visual_plan
    plan_hash = segment.plan_hash or "nohash"
    content_key = segment.content_key

    # ── ⓪ 缓存检查（content_key + plan_hash 完全命中）──
    cached = _find_cached_asset(generated_dir, content_key, plan_hash)
    if cached:
        logger.debug(f"  [seg {segment.index}] ⓪ 缓存命中: {os.path.basename(cached)}")
        asset_hash = _file_hash(cached)
        if vp:
            vp.asset_path = cached
        segment.asset_refs = [AssetRef(kind="cached", path=cached, asset_hash=asset_hash)]
        return segment

    asset_path: Optional[str] = None
    asset_kind = "template"
    vp_type = vp.type if vp else "template"
    keywords: List[str] = (vp.keywords if vp else []) or []
    prompt = vp.prompt if vp else ""
    search_keywords = _expand_semantic_keywords(keywords, prompt, segment.text)
    search_visual_type = _effective_visual_type(vp_type, search_keywords)
    segment_duration = getattr(segment, "duration", 5.0)

    # Pexels 缓存目录
    pexels_cache_dir = str(Path(project_root) / "assets" / "pexels_cache")
    pexels_video_dir = str(Path(pexels_cache_dir) / "videos")
    pexels_photo_dir = str(Path(pexels_cache_dir) / "photos")

    # ── ① PDF 图表 ──
    if vp_type == "pdf_chart" and vp:
        asset_path = resolve_pdf_asset(vp, project_root)
        if asset_path:
            asset_kind = "pdf_chart"
            logger.info(f"  [seg {segment.index}] ① PDF 图表: {os.path.basename(asset_path)}")

    # ── ② Pexels 视频 ──
    # kinetic_text 不适合用视频背景（文字动画需要干净背景），跳过
    if not asset_path and enable_pexels_video and pexels_api_key and search_keywords:
        if vp_type not in ("kinetic_text",):
            logger.info(f"  [seg {segment.index}] ② Pexels 视频搜索: {search_keywords[:2]}")
            pexels_video = fetch_pexels_video(
                keywords=search_keywords,
                visual_type=search_visual_type,
                segment_duration=segment_duration,
                download_dir=pexels_video_dir,
                cache_dir=pexels_cache_dir,
                api_key=pexels_api_key,
                aspect_ratio=aspect_ratio,
            )
            if pexels_video:
                asset_path = pexels_video
                asset_kind = "pexels_video"
                logger.info(f"  [seg {segment.index}] ② Pexels 视频: {os.path.basename(pexels_video)}")

    # ── ③ Pexels 图片 ──
    if not asset_path and enable_pexels_photo and pexels_api_key and search_keywords:
        logger.info(f"  [seg {segment.index}] ③ Pexels 图片搜索: {search_keywords[:2]}")
        pexels_photo = fetch_pexels_photo(
            keywords=search_keywords,
            visual_type=search_visual_type,
            download_dir=pexels_photo_dir,
            cache_dir=pexels_cache_dir,
            api_key=pexels_api_key,
            aspect_ratio=aspect_ratio,
        )
        if pexels_photo:
            asset_path = pexels_photo
            asset_kind = "pexels_photo"
            logger.info(f"  [seg {segment.index}] ③ Pexels 图片: {os.path.basename(pexels_photo)}")

    # ── ④ AI 图片生成 ──
    if not asset_path and enable_ai_image and vp and vp.prompt and vp_type in ("ai_image", "broll"):
        ai_output = _asset_cache_path(generated_dir, content_key, plan_hash, "png")
        asset_path = generate_ai_image(
            prompt=vp.prompt,
            output_path=ai_output,
            size=f"{resolution[0]}x{resolution[1]}",
        )
        if asset_path:
            asset_kind = "ai_image"

    # ── ⑤ 通用模板兜底 ──
    if not asset_path:
        logger.info(f"  [seg {segment.index}] ⑤ 通用模板兜底")
        template_path = _asset_cache_path(generated_dir, content_key, plan_hash, "png")
        asset_path = generate_template_asset(
            output_path=template_path,
            width=resolution[0],
            height=resolution[1],
            text=segment.text,
        )
        asset_kind = "template"

    # ── 写入缓存（图片类统一复制到 generated/{key}_{hash}.png）──
    if asset_path and asset_kind not in ("pexels_video",):
        cache_path = _asset_cache_path(generated_dir, content_key, plan_hash, "png")
        if asset_path != cache_path:
            os.makedirs(generated_dir, exist_ok=True)
            shutil.copy2(asset_path, cache_path)
            asset_path = cache_path
    # 视频类：直接使用原路径（不复制大文件），但在 generated 目录写一个 .mp4 软链接
    elif asset_path and asset_kind == "pexels_video":
        cache_path = _asset_cache_path(generated_dir, content_key, plan_hash, "mp4")
        if asset_path != cache_path:
            os.makedirs(generated_dir, exist_ok=True)
            try:
                if os.path.exists(cache_path):
                    os.remove(cache_path)
                os.symlink(os.path.abspath(asset_path), cache_path)
                asset_path = cache_path
            except Exception:
                # 软链接失败则直接用原路径
                pass

    # 计算 asset_hash
    asset_hash = _file_hash(asset_path) if asset_path else "000000000000"
    if vp:
        vp.asset_path = asset_path
    segment.asset_refs = [
        AssetRef(
            kind=asset_kind,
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
    pexels_api_key: str = "",
    enable_pexels_video: bool = True,
    enable_pexels_photo: bool = True,
    enable_ai_image: bool = False,
) -> Manifest:
    """
    执行 Step 4：为 Segment 解析素材（v3，接入 Pexels）

    :param manifest:              输入 Manifest
    :param output_manifest:       更新后 manifest.json 路径
    :param project_root:          项目根目录
    :param target_segment_keys:   只处理这些 segment_key（None=全部）
    :param pexels_api_key:        Pexels API Key（空字符串=禁用 Pexels）
    :param enable_pexels_video:   是否启用 Pexels 视频搜索（优先级 ②）
    :param enable_pexels_photo:   是否启用 Pexels 图片搜索（优先级 ③）
    :param enable_ai_image:       是否启用 AI 图片生成（优先级 ④）
    :return: 更新后的 Manifest
    """
    logger.info("=" * 50)
    logger.info("Step 4: 素材执行（v3，五级优先级）")

    #TT|    # 从环境变量获取 Pexels API Key（优先使用参数传入的）
    if not pexels_api_key:
        from src.core.api_config import PEXELS_API_KEY
        pexels_api_key = os.environ.get("PEXELS_API_KEY", PEXELS_API_KEY)
    if not pexels_api_key:
        pexels_api_key = os.environ.get("PEXELS_API_KEY", "")

    logger.info(f"  ① PDF 图表:   始终检查")
    logger.info(f"  ② Pexels 视频: {'✓ 启用' if enable_pexels_video and pexels_api_key else '✗ 禁用'}")
    logger.info(f"  ③ Pexels 图片: {'✓ 启用' if enable_pexels_photo and pexels_api_key else '✗ 禁用'}")
    logger.info(f"  ④ AI 图片:    {'✓ 启用' if enable_ai_image else '✗ 禁用'}")
    logger.info(f"  ⑤ 模板兜底:   始终启用")

    generated_dir = str(Path(project_root) / "assets" / "generated")
    library_dir = str(Path(project_root) / "assets" / "library")
    resolution = (manifest.global_style.resolution_w, manifest.global_style.resolution_h)
    aspect_ratio = getattr(manifest.global_style, "aspect_ratio", "9:16")

    target_keys = set(target_segment_keys) if target_segment_keys else None
    processed = 0
    skipped = 0

    # 素材来源统计
    source_counts: dict = {}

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
            pexels_api_key=pexels_api_key,
            enable_pexels_video=enable_pexels_video,
            enable_pexels_photo=enable_pexels_photo,
            enable_ai_image=enable_ai_image,
            resolution=resolution,
            aspect_ratio=aspect_ratio,
        )

        if seg.asset_refs:
            kind = seg.asset_refs[0].kind
            source_counts[kind] = source_counts.get(kind, 0) + 1

        processed += 1

    # 输出素材来源统计
    logger.info(f"Step 4 完成: 处理 {processed} 段，跳过 {skipped} 段")
    if source_counts:
        logger.info("  素材来源统计:")
        label_map = {
            "pdf_chart":    "① PDF 图表",
            "pexels_video": "② Pexels 视频",
            "pexels_photo": "③ Pexels 图片",
            "ai_image":     "④ AI 生成",
            "template":     "⑤ 模板兜底",
            "cached":       "⓪ 缓存复用",
        }
        for kind, count in sorted(source_counts.items()):
            logger.info(f"    {label_map.get(kind, kind)}: {count} 段")

    os.makedirs(os.path.dirname(output_manifest), exist_ok=True)
    manifest.save(output_manifest)
    logger.info(f"Manifest 已更新: {output_manifest}")
    return manifest
