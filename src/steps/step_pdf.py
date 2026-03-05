"""
Step P1 & P2：PDF 处理（可选前置步骤）

P1: PDF → 文本 + 图片抽取
P2: 文本 → 脚本生成（LLM）
P3: 脚本 → TTS 语音生成（OpenAI TTS）
"""
from __future__ import annotations
import os
import re
import json
import subprocess
from pathlib import Path
from typing import Optional, List

from openai import OpenAI
from src.utils.logger import get_logger

logger = get_logger("step_pdf")


# ─────────────────────────────────────────────
# P1：PDF 文本抽取
# ─────────────────────────────────────────────
def extract_pdf_text(pdf_path: str, output_md: str) -> str:
    """
    使用 pdftotext 抽取 PDF 文本，输出为 Markdown 格式。
    """
    logger.info(f"抽取 PDF 文本: {pdf_path}")
    Path(output_md).parent.mkdir(parents=True, exist_ok=True)

    # 使用 pdftotext（poppler-utils）
    txt_tmp = str(Path(output_md).with_suffix(".txt"))
    rc = subprocess.run(
        ["pdftotext", "-layout", pdf_path, txt_tmp],
        capture_output=True,
    ).returncode

    if rc != 0 or not Path(txt_tmp).exists():
        logger.warning("pdftotext 失败，尝试 PyPDF2")
        try:
            import PyPDF2
            text_parts = []
            with open(pdf_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text_parts.append(page.extract_text() or "")
            text = "\n\n".join(text_parts)
        except ImportError:
            logger.error("PyPDF2 未安装，无法抽取 PDF 文本")
            text = ""
    else:
        text = Path(txt_tmp).read_text(encoding="utf-8", errors="replace")
        Path(txt_tmp).unlink(missing_ok=True)

    # 写入 Markdown
    Path(output_md).write_text(f"# 文档内容\n\n{text}", encoding="utf-8")
    logger.info(f"PDF 文本已保存: {output_md} ({len(text)} 字符)")
    return text


def extract_pdf_images(pdf_path: str, output_dir: str) -> List[str]:
    """
    使用 pdfimages 或 pdf2image 抽取 PDF 中的图片。
    """
    logger.info(f"抽取 PDF 图片: {pdf_path}")
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    # 尝试 pdfimages
    rc = subprocess.run(
        ["pdfimages", "-png", pdf_path, str(Path(output_dir) / "page")],
        capture_output=True,
    ).returncode

    if rc == 0:
        images = list(Path(output_dir).glob("page-*.png"))
        logger.info(f"  抽取图片 {len(images)} 张")
        return [str(p) for p in sorted(images)]

    # 备选：pdf2image
    try:
        from pdf2image import convert_from_path
        pages = convert_from_path(pdf_path, dpi=150)
        paths = []
        for i, page in enumerate(pages):
            p = str(Path(output_dir) / f"page_{i+1:03d}.png")
            page.save(p, "PNG")
            paths.append(p)
        logger.info(f"  pdf2image 抽取 {len(paths)} 页")
        return paths
    except Exception as e:
        logger.warning(f"  图片抽取失败: {e}")
        return []


# ─────────────────────────────────────────────
# P2：文本 → 脚本生成（LLM）
# ─────────────────────────────────────────────
SCRIPT_SYSTEM_PROMPT = """你是一位专业的短视频脚本撰写师。
请将以下文档内容改写为适合视频号/抖音的口播脚本。

要求：
1. 总时长 2-3 分钟（约 400-600 字）
2. 每句话简短有力（10-25 字）
3. 开头吸引眼球，结尾有行动号召
4. 语言口语化、通俗易懂
5. 直接输出脚本文本，不需要标题和说明
6. 每句话单独一行
"""


def generate_script_from_text(
    content_text: str,
    output_script: str,
    llm_model: str = "gpt-4.1-mini",
    max_chars: int = 3000,
) -> str:
    """
    使用 LLM 将文档内容转换为口播脚本。
    """
    logger.info("生成口播脚本...")
    client = OpenAI()

    # 截断过长内容
    if len(content_text) > max_chars:
        content_text = content_text[:max_chars] + "\n...(内容已截断)"

    response = client.chat.completions.create(
        model=llm_model,
        messages=[
            {"role": "system", "content": SCRIPT_SYSTEM_PROMPT},
            {"role": "user", "content": f"文档内容：\n\n{content_text}"},
        ],
        temperature=0.7,
        max_tokens=2000,
    )

    script = response.choices[0].message.content.strip()
    Path(output_script).parent.mkdir(parents=True, exist_ok=True)
    Path(output_script).write_text(script, encoding="utf-8")
    logger.info(f"脚本已生成: {output_script} ({len(script)} 字符)")
    return script


# ─────────────────────────────────────────────
# P3：脚本 → TTS 语音生成
# ─────────────────────────────────────────────
def generate_tts(
    script_path: str,
    output_audio: str,
    voice: str = "alloy",
    speed: float = 1.0,
    model: str = "tts-1",
) -> str:
    """
    使用 OpenAI TTS 将脚本转换为语音。

    :param script_path: 脚本文件路径
    :param output_audio: 输出音频路径（.mp3 或 .wav）
    :param voice: 声音（alloy/echo/fable/onyx/nova/shimmer）
    :param speed: 语速（0.25-4.0）
    :param model: TTS 模型（tts-1/tts-1-hd）
    :return: 输出音频路径
    """
    logger.info(f"生成 TTS 语音: voice={voice}, speed={speed}")
    script_text = Path(script_path).read_text(encoding="utf-8").strip()

    # OpenAI TTS 单次最大 4096 字符，需要分段处理
    client = OpenAI()

    # 分段（按句子）
    sentences = re.split(r"([。！？\n]+)", script_text)
    chunks = []
    current = ""
    for s in sentences:
        if len(current) + len(s) < 4000:
            current += s
        else:
            if current:
                chunks.append(current)
            current = s
    if current:
        chunks.append(current)

    logger.info(f"  脚本分为 {len(chunks)} 段进行 TTS")

    # 生成各段音频
    audio_parts = []
    for i, chunk in enumerate(chunks):
        if not chunk.strip():
            continue
        tmp_path = str(Path(output_audio).parent / f"_tts_part_{i}.mp3")
        response = client.audio.speech.create(
            model=model,
            voice=voice,
            input=chunk,
            speed=speed,
        )
        response.stream_to_file(tmp_path)
        audio_parts.append(tmp_path)
        logger.info(f"  TTS 段 {i+1}/{len(chunks)} 完成")

    if not audio_parts:
        raise ValueError("TTS 生成失败：无音频输出")

    # 合并音频段
    Path(output_audio).parent.mkdir(parents=True, exist_ok=True)
    if len(audio_parts) == 1:
        import shutil
        shutil.move(audio_parts[0], output_audio)
    else:
        # 使用 FFmpeg 合并
        list_path = str(Path(output_audio).parent / "_tts_list.txt")
        with open(list_path, "w") as f:
            for p in audio_parts:
                f.write(f"file '{Path(p).resolve()}'\n")

        cmd = (
            f'ffmpeg -y -f concat -safe 0 -i "{list_path}" '
            f'-c:a libmp3lame -b:a 192k "{output_audio}" -loglevel error'
        )
        subprocess.run(cmd, shell=True)

        # 清理临时文件
        for p in audio_parts:
            Path(p).unlink(missing_ok=True)
        Path(list_path).unlink(missing_ok=True)

    logger.info(f"TTS 语音已生成: {output_audio}")
    return output_audio


# ─────────────────────────────────────────────
# 主入口：PDF 全流程
# ─────────────────────────────────────────────
def run_pdf_pipeline(
    pdf_path: str,
    project_root: str,
    llm_model: str = "gpt-4.1-mini",
    tts_voice: str = "alloy",
    tts_speed: float = 1.0,
) -> dict:
    """
    执行 PDF 前置流程：PDF → 文本 → 脚本 → TTS

    :return: {"content_md": ..., "script_md": ..., "voice_path": ...}
    """
    logger.info("=" * 50)
    logger.info("PDF 前置流程: PDF → 脚本 → TTS")

    extracted_dir = Path(project_root) / "extracted"
    input_dir = Path(project_root) / "input"

    # P1: 抽取文本
    content_md = str(extracted_dir / "content.md")
    text = extract_pdf_text(pdf_path, content_md)

    # 抽取图片
    images_dir = str(extracted_dir / "images")
    extract_pdf_images(pdf_path, images_dir)

    # P2: 生成脚本
    script_md = str(input_dir / "script.md")
    generate_script_from_text(text, script_md, llm_model=llm_model)

    # P3: 生成 TTS
    voice_path = str(input_dir / "voice_full.mp3")
    generate_tts(script_md, voice_path, voice=tts_voice, speed=tts_speed)

    return {
        "content_md": content_md,
        "script_md": script_md,
        "voice_path": voice_path,
    }
