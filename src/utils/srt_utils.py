"""
SRT 字幕文件解析与写入工具
"""
from __future__ import annotations
import re
from typing import List
from pathlib import Path
from src.core.models import SRTEntry


def parse_srt(path: str) -> List[SRTEntry]:
    """解析 SRT 文件，返回 SRTEntry 列表"""
    content = Path(path).read_text(encoding="utf-8")
    entries: List[SRTEntry] = []

    # 按空行分割 block
    blocks = re.split(r"\n\s*\n", content.strip())
    for block in blocks:
        lines = block.strip().splitlines()
        if len(lines) < 3:
            continue
        try:
            idx = int(lines[0].strip())
        except ValueError:
            continue

        time_match = re.match(
            r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})",
            lines[1].strip(),
        )
        if not time_match:
            continue

        def to_sec(h, m, s, ms):
            return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

        start = to_sec(*time_match.groups()[:4])
        end = to_sec(*time_match.groups()[4:])
        text = "\n".join(lines[2:]).strip()

        entries.append(SRTEntry(index=idx, start=start, end=end, text=text))

    return entries


def write_srt(entries: List[SRTEntry], path: str) -> None:
    """将 SRTEntry 列表写入 SRT 文件"""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for entry in entries:
            f.write(entry.to_srt_block())
            f.write("\n")


def validate_srt(entries: List[SRTEntry]) -> List[str]:
    """
    检查 SRT 合法性，返回问题列表。
    检查项：重叠时间段、过长段、过短段
    """
    issues = []
    for i, e in enumerate(entries):
        if e.duration < 0.5:
            issues.append(f"[seg {e.index}] 时长过短: {e.duration:.2f}s (< 0.5s)")
        if e.duration > 10.0:
            issues.append(f"[seg {e.index}] 时长过长: {e.duration:.2f}s (> 10s)")
        if i > 0 and e.start < entries[i - 1].end - 0.05:
            issues.append(
                f"[seg {e.index}] 时间重叠: start={e.start:.3f} < prev_end={entries[i-1].end:.3f}"
            )
        if not e.text.strip():
            issues.append(f"[seg {e.index}] 空字幕文本")
    return issues


def merge_short_segments(
    entries: List[SRTEntry],
    min_duration: float = 1.0,
) -> List[SRTEntry]:
    """
    合并过短字幕段（< min_duration 秒）到相邻段
    """
    if not entries:
        return entries

    merged: List[SRTEntry] = []
    i = 0
    while i < len(entries):
        e = entries[i]
        if e.duration < min_duration and i + 1 < len(entries):
            # 合并到下一段
            next_e = entries[i + 1]
            combined = SRTEntry(
                index=e.index,
                start=e.start,
                end=next_e.end,
                text=e.text + " " + next_e.text,
            )
            merged.append(combined)
            i += 2
        else:
            merged.append(e)
            i += 1

    # 重新编号
    for idx, entry in enumerate(merged, 1):
        entry.index = idx

    return merged


def split_long_segments(
    entries: List[SRTEntry],
    max_duration: float = 8.0,
) -> List[SRTEntry]:
    """
    拆分过长字幕段（> max_duration 秒），按句号/逗号分割文本
    """
    result: List[SRTEntry] = []
    for e in entries:
        if e.duration <= max_duration:
            result.append(e)
            continue

        # 尝试按标点拆分
        parts = re.split(r"([，。！？,!?])", e.text)
        sentences = []
        buf = ""
        for p in parts:
            buf += p
            if re.match(r"[，。！？,!?]", p) and buf.strip():
                sentences.append(buf.strip())
                buf = ""
        if buf.strip():
            sentences.append(buf.strip())

        if len(sentences) <= 1:
            result.append(e)
            continue

        # 按文字数量比例分配时间
        total_chars = sum(len(s) for s in sentences)
        cur_start = e.start
        for i, sent in enumerate(sentences):
            ratio = len(sent) / total_chars
            dur = e.duration * ratio
            sub = SRTEntry(
                index=e.index,
                start=round(cur_start, 3),
                end=round(cur_start + dur, 3),
                text=sent,
            )
            result.append(sub)
            cur_start += dur

    # 重新编号
    for idx, entry in enumerate(result, 1):
        entry.index = idx

    return result
