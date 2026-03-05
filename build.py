#!/usr/bin/env python3
"""
全量构建入口：build.py

从头开始执行完整流程：
  [可选] PDF → 脚本 → TTS
  Step 1: 音频 → SRT 字幕对齐
  Step 2: SRT → Manifest 生成
  Step 3: Visual Plan 自动生成
  Step 4: 素材处理（检索/生成）
  Step 5: 渲染 Segment 视频
  Step 6: 拼接合成 final.mp4

用法：
  python build.py --project ./projects/demo
  python build.py --project ./projects/demo --from-pdf input/source.pdf
  python build.py --project ./projects/demo --skip-visual-plan
  python build.py --project ./projects/demo --no-ai-image
"""
import sys
import os
import argparse
import json
from pathlib import Path
from datetime import datetime

# 确保 src 在 Python 路径中
sys.path.insert(0, str(Path(__file__).parent))

from src.core.config import ProjectConfig, BuildParams
from src.core.models import GlobalStyle
from src.core.models import Manifest
from src.utils.logger import get_logger


def parse_args():
    parser = argparse.ArgumentParser(
        description="视频自动化生产工作流 - 全量构建",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--project", "-p",
        required=True,
        help="项目根目录路径",
    )
    parser.add_argument(
        "--project-id",
        default=None,
        help="项目 ID（默认使用目录名）",
    )
    parser.add_argument(
        "--from-pdf",
        default=None,
        help="从 PDF 开始（指定 PDF 路径，执行 PDF→脚本→TTS 前置步骤）",
    )
    parser.add_argument(
        "--audio",
        default=None,
        help="指定音频文件路径（默认自动查找 input/voice_full.*）",
    )
    parser.add_argument(
        "--script",
        default=None,
        help="指定脚本文件路径（用于字幕对齐）",
    )
    parser.add_argument(
        "--srt",
        default=None,
        help="直接指定已有 SRT 文件（跳过 Step 1）",
    )
    parser.add_argument(
        "--aspect-ratio",
        default="9:16",
        choices=["9:16", "3:4", "16:9", "1:1"],
        help="视频画幅比例（默认 9:16）",
    )
    parser.add_argument(
        "--skip-visual-plan",
        action="store_true",
        help="跳过 Visual Plan 生成（使用 template 兜底）",
    )
    parser.add_argument(
        "--no-ai-image",
        action="store_true",
        help="禁用 AI 图片生成（使用模板背景）",
    )
    parser.add_argument(
        "--bgm",
        default=None,
        help="BGM 文件路径（可选）",
    )
    parser.add_argument(
        "--tts-voice",
        default="alloy",
        choices=["alloy", "echo", "fable", "onyx", "nova", "shimmer"],
        help="TTS 声音（默认 alloy）",
    )
    parser.add_argument(
        "--llm-model",
        default="gpt-4.1-mini",
        help="LLM 模型（默认 gpt-4.1-mini）",
    )
    parser.add_argument(
        "--local-whisper",
        action="store_true",
        help="使用本地 Whisper（需要安装 openai-whisper）",
    )
    parser.add_argument(
        "--whisper-model",
        default="base",
        choices=["tiny", "base", "small", "medium", "large"],
        help="本地 Whisper 模型大小（默认 base）",
    )
    return parser.parse_args()


def get_resolution(aspect_ratio: str):
    """根据画幅比例返回分辨率"""
    mapping = {
        "9:16": (1080, 1920),
        "3:4": (1080, 1440),
        "16:9": (1920, 1080),
        "1:1": (1080, 1080),
    }
    return mapping.get(aspect_ratio, (1080, 1920))


def main():
    args = parse_args()

    # 初始化项目配置
    project_root = str(Path(args.project).resolve())
    project_id = args.project_id or Path(project_root).name

    cfg = ProjectConfig(project_root=project_root, project_id=project_id)
    cfg.ensure_dirs()

    logger = get_logger("build", log_dir=str(cfg.logs_dir))
    logger.info("=" * 60)
    logger.info(f"开始全量构建: project_id={project_id}")
    logger.info(f"项目目录: {project_root}")
    logger.info(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # 全局样式
    w, h = get_resolution(args.aspect_ratio)
    style = GlobalStyle(
        aspect_ratio=args.aspect_ratio,
        resolution=f"{w}x{h}",
    )

    # ─────────────────────────────────────────
    # 可选：PDF 前置流程
    # ─────────────────────────────────────────
    if args.from_pdf:
        from src.steps.step_pdf import run_pdf_pipeline
        pdf_path = str(Path(args.from_pdf).resolve())
        logger.info(f"执行 PDF 前置流程: {pdf_path}")
        result = run_pdf_pipeline(
            pdf_path=pdf_path,
            project_root=project_root,
            llm_model=args.llm_model,
            tts_voice=args.tts_voice,
        )
        audio_path = result["voice_path"]
        script_path = result["script_md"]
    else:
        # 查找音频文件
        audio_path = args.audio
        if not audio_path:
            audio_path = str(cfg.voice_full)
        if not Path(audio_path).exists():
            logger.error(f"音频文件不存在: {audio_path}")
            logger.error("请提供 input/voice_full.wav 或 input/voice_full.mp3")
            sys.exit(1)

        script_path = args.script or str(cfg.script_md)

    logger.info(f"音频文件: {audio_path}")

    # ─────────────────────────────────────────
    # Step 1: 音频 → SRT
    # ─────────────────────────────────────────
    srt_path = str(cfg.subtitle_srt)
    if args.srt:
        srt_path = str(Path(args.srt).resolve())
        logger.info(f"使用已有 SRT: {srt_path}")
    elif not Path(srt_path).exists():
        from src.steps.step1_align import run_step1
        run_step1(
            audio_path=audio_path,
            output_srt=srt_path,
            script_path=script_path if Path(script_path).exists() else None,
            use_local_whisper=args.local_whisper,
            whisper_model=args.whisper_model,
        )
    else:
        logger.info(f"SRT 已存在，跳过 Step 1: {srt_path}")

    # ─────────────────────────────────────────
    # Step 2: SRT → Manifest
    # ─────────────────────────────────────────
    from src.steps.step2_manifest import run_step2
    manifest = run_step2(
        srt_path=srt_path,
        audio_path=audio_path,
        output_manifest=str(cfg.manifest_json),
        project_id=project_id,
        global_style=style,
    )

    # ─────────────────────────────────────────
    # Step 3: Visual Plan 生成
    # ─────────────────────────────────────────
    if not args.skip_visual_plan:
        from src.steps.step3_visual_plan import run_step3
        manifest = run_step3(
            manifest=manifest,
            output_manifest=str(cfg.manifest_json),
            cache_dir=str(cfg.plans_cache),
            llm_model=args.llm_model,
        )
    else:
        logger.info("跳过 Visual Plan 生成（--skip-visual-plan）")

    # ─────────────────────────────────────────
    # Step 4: 素材处理
    # ─────────────────────────────────────────
    from src.steps.step4_assets import run_step4
    manifest = run_step4(
        manifest=manifest,
        output_manifest=str(cfg.manifest_json),
        project_root=project_root,
        enable_ai_image=not args.no_ai_image,
    )

    # ─────────────────────────────────────────
    # Step 5: 渲染 Segment 视频
    # ─────────────────────────────────────────
    from src.steps.step5_render import run_step5
    manifest = run_step5(
        manifest=manifest,
        output_manifest=str(cfg.manifest_json),
        segments_dir=str(cfg.segments_dir),
        force_rerender=False,
    )

    # ─────────────────────────────────────────
    # Step 6: 拼接合成
    # ─────────────────────────────────────────
    from src.steps.step6_concat import run_step6
    success = run_step6(
        manifest=manifest,
        output_manifest=str(cfg.manifest_json),
        segments_dir=str(cfg.segments_dir),
        output_video=str(cfg.final_mp4),
        bgm_path=args.bgm,
    )

    # ─────────────────────────────────────────
    # 构建完成
    # ─────────────────────────────────────────
    if success:
        logger.info("=" * 60)
        logger.info("✅ 全量构建完成！")
        logger.info(f"  最终视频: {cfg.final_mp4}")
        logger.info(f"  Manifest: {cfg.manifest_json}")
        logger.info(f"  字幕文件: {cfg.subtitle_srt}")
        logger.info("=" * 60)
    else:
        logger.error("❌ 构建失败，请检查日志")
        sys.exit(1)


if __name__ == "__main__":
    main()
