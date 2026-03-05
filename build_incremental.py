#!/usr/bin/env python3
"""
增量构建入口：build_incremental.py

当字幕（SRT）或脚本发生变更时，只重建受影响的段落：
  1. 解析新 SRT → 生成新 Manifest
  2. Diff 新旧 Manifest → 找出 added/changed 段
  3. 只对 changed 段执行 Step 3-5
  4. 复用 unchanged 段的产物
  5. 重新拼接 final.mp4

用法：
  # 修改了 subtitle.srt 后执行增量更新
  python build_incremental.py --project ./projects/demo

  # 指定新的 SRT 文件
  python build_incremental.py --project ./projects/demo --new-srt build/subtitle_v2.srt

  # 强制重建所有段（等同于全量构建）
  python build_incremental.py --project ./projects/demo --force-all
"""
import sys
import os
import argparse
import shutil
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from src.core.config import ProjectConfig, GlobalStyle
from src.core.models import Manifest
from src.core.diff_engine import compute_diff, apply_diff_to_new_manifest, get_segments_to_rebuild
from src.utils.logger import get_logger


def parse_args():
    parser = argparse.ArgumentParser(
        description="视频自动化生产工作流 - 增量构建",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--project", "-p",
        required=True,
        help="项目根目录路径",
    )
    parser.add_argument(
        "--new-srt",
        default=None,
        help="新的 SRT 文件路径（默认使用 build/subtitle.srt）",
    )
    parser.add_argument(
        "--old-manifest",
        default=None,
        help="旧版本 manifest.json 路径（默认自动查找）",
    )
    parser.add_argument(
        "--force-all",
        action="store_true",
        help="强制重建所有段（忽略缓存）",
    )
    parser.add_argument(
        "--skip-visual-plan",
        action="store_true",
        help="跳过 Visual Plan 更新",
    )
    parser.add_argument(
        "--no-ai-image",
        action="store_true",
        help="禁用 AI 图片生成",
    )
    parser.add_argument(
        "--bgm",
        default=None,
        help="BGM 文件路径（可选）",
    )
    parser.add_argument(
        "--llm-model",
        default="gpt-4.1-mini",
        help="LLM 模型",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只显示 diff 结果，不实际执行构建",
    )
    return parser.parse_args()


def backup_manifest(manifest_path: str) -> str:
    """备份旧 manifest，返回备份路径"""
    p = Path(manifest_path)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = str(p.parent / f"manifest_backup_{ts}.json")
    if p.exists():
        shutil.copy2(str(p), backup_path)
    return backup_path


def main():
    args = parse_args()

    project_root = str(Path(args.project).resolve())
    project_id = Path(project_root).name

    cfg = ProjectConfig(project_root=project_root, project_id=project_id)
    cfg.ensure_dirs()

    logger = get_logger("build_incremental", log_dir=str(cfg.logs_dir))
    logger.info("=" * 60)
    logger.info(f"开始增量构建: project_id={project_id}")
    logger.info(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # ─────────────────────────────────────────
    # 加载旧 Manifest
    # ─────────────────────────────────────────
    old_manifest_path = args.old_manifest or str(cfg.manifest_json)
    if not Path(old_manifest_path).exists():
        logger.error(f"旧 Manifest 不存在: {old_manifest_path}")
        logger.error("请先执行全量构建: python build.py --project <project>")
        sys.exit(1)

    old_manifest = Manifest.load(old_manifest_path)
    logger.info(f"加载旧 Manifest: {old_manifest_path} ({len(old_manifest.segments)} 段)")

    # 备份旧 manifest
    backup_path = backup_manifest(old_manifest_path)
    logger.info(f"旧 Manifest 已备份: {backup_path}")

    # ─────────────────────────────────────────
    # 解析新 SRT → 生成新 Manifest
    # ─────────────────────────────────────────
    new_srt_path = args.new_srt or str(cfg.subtitle_srt)
    if not Path(new_srt_path).exists():
        logger.error(f"SRT 文件不存在: {new_srt_path}")
        sys.exit(1)

    logger.info(f"使用新 SRT: {new_srt_path}")

    from src.steps.step2_manifest import srt_to_manifest
    new_manifest = srt_to_manifest(
        srt_path=new_srt_path,
        audio_path=old_manifest.audio_path,
        project_id=project_id,
        global_style=old_manifest.global_style,
    )

    # ─────────────────────────────────────────
    # Diff 计算
    # ─────────────────────────────────────────
    diff = compute_diff(old_manifest, new_manifest)
    diff.save(str(cfg.diff_json))
    logger.info(f"Diff 已保存: {cfg.diff_json}")

    # 打印 diff 摘要
    logger.info(f"\n{'='*40}")
    logger.info(f"Diff 摘要:")
    logger.info(f"  新增段落: {len(diff.added)}")
    logger.info(f"  删除段落: {len(diff.removed)}")
    logger.info(f"  变更段落: {len(diff.changed)}")
    logger.info(f"  未变段落: {len(diff.unchanged)} (可复用)")
    logger.info(f"{'='*40}\n")

    if args.dry_run:
        logger.info("--dry-run 模式，不执行实际构建")
        # 打印变更详情
        if diff.changed:
            logger.info("变更段落详情:")
            changed_ids = set(diff.changed)
            for seg in new_manifest.segments:
                if seg.segment_id in changed_ids:
                    logger.info(f"  [{seg.index}] {seg.text[:40]}...")
        return

    # 确定需要重建的段落
    if args.force_all:
        target_ids = [s.segment_id for s in new_manifest.segments]
        logger.info("--force-all: 重建所有段落")
    else:
        target_ids = get_segments_to_rebuild(new_manifest, diff)
        logger.info(f"需要重建: {len(target_ids)} 段")

    # ─────────────────────────────────────────
    # 复用 unchanged 段落的产物
    # ─────────────────────────────────────────
    if not args.force_all:
        new_manifest = apply_diff_to_new_manifest(
            old_manifest=old_manifest,
            new_manifest=new_manifest,
            diff=diff,
            segments_dir=str(cfg.segments_dir),
        )
        logger.info(f"已复用 {len(diff.unchanged)} 个 unchanged 段落的产物")

    # ─────────────────────────────────────────
    # Step 3: Visual Plan（只处理 changed 段）
    # ─────────────────────────────────────────
    if not args.skip_visual_plan and target_ids:
        from src.steps.step3_visual_plan import run_step3
        new_manifest = run_step3(
            manifest=new_manifest,
            output_manifest=str(cfg.manifest_json),
            cache_dir=str(cfg.plans_cache),
            target_segment_ids=target_ids,
            llm_model=args.llm_model,
        )

    # ─────────────────────────────────────────
    # Step 4: 素材（只处理 changed 段）
    # ─────────────────────────────────────────
    if target_ids:
        from src.steps.step4_assets import run_step4
        new_manifest = run_step4(
            manifest=new_manifest,
            output_manifest=str(cfg.manifest_json),
            project_root=project_root,
            target_segment_ids=target_ids,
            enable_ai_image=not args.no_ai_image,
        )

    # ─────────────────────────────────────────
    # Step 5: 渲染（只处理 changed 段）
    # ─────────────────────────────────────────
    if target_ids:
        from src.steps.step5_render import run_step5
        new_manifest = run_step5(
            manifest=new_manifest,
            output_manifest=str(cfg.manifest_json),
            segments_dir=str(cfg.segments_dir),
            target_segment_ids=target_ids,
            force_rerender=args.force_all,
        )
    else:
        logger.info("没有需要重渲的段落，直接重新拼接")
        # 仍需保存新 manifest
        new_manifest.save(str(cfg.manifest_json))

    # ─────────────────────────────────────────
    # Step 6: 重新拼接（总是执行）
    # ─────────────────────────────────────────
    from src.steps.step6_concat import run_step6
    success = run_step6(
        manifest=new_manifest,
        output_manifest=str(cfg.manifest_json),
        segments_dir=str(cfg.segments_dir),
        output_video=str(cfg.final_mp4),
        bgm_path=args.bgm,
    )

    # ─────────────────────────────────────────
    # 完成
    # ─────────────────────────────────────────
    if success:
        logger.info("=" * 60)
        logger.info("✅ 增量构建完成！")
        logger.info(f"  重建段落: {len(target_ids)} 个")
        logger.info(f"  复用段落: {len(diff.unchanged)} 个")
        logger.info(f"  最终视频: {cfg.final_mp4}")
        logger.info(f"  Diff 记录: {cfg.diff_json}")
        logger.info("=" * 60)
    else:
        logger.error("❌ 增量构建失败，请检查日志")
        sys.exit(1)


if __name__ == "__main__":
    main()
