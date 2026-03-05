"""
核心数据模型：定义 Segment、Manifest、VisualPlan 等数据结构
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
import json
import hashlib
import re
import unicodedata


# ─────────────────────────────────────────────
# 字幕条目
# ─────────────────────────────────────────────
@dataclass
class SRTEntry:
    index: int
    start: float        # 秒
    end: float          # 秒
    text: str

    @property
    def duration(self) -> float:
        return round(self.end - self.start, 3)

    def to_srt_block(self) -> str:
        """输出标准 SRT 格式块"""
        def fmt(t: float) -> str:
            h = int(t // 3600)
            m = int((t % 3600) // 60)
            s = int(t % 60)
            ms = int(round((t - int(t)) * 1000))
            return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
        return f"{self.index}\n{fmt(self.start)} --> {fmt(self.end)}\n{self.text}\n"


# ─────────────────────────────────────────────
# 音频引用
# ─────────────────────────────────────────────
@dataclass
class AudioRef:
    type: Literal["full", "segment"] = "full"
    path: str = ""
    trim_start: float = 0.0
    trim_end: float = 0.0


# ─────────────────────────────────────────────
# 镜头运动参数
# ─────────────────────────────────────────────
@dataclass
class MotionConfig:
    preset: str = "soft_kenburns"   # soft_kenburns / push_in / pan_left / static
    speed: float = 0.8


# ─────────────────────────────────────────────
# 叠加元素
# ─────────────────────────────────────────────
@dataclass
class OverlayItem:
    kind: str = "highlight"         # highlight / arrow / text / mask
    target: str = "center"
    strength: float = 0.6
    extra: Dict[str, Any] = field(default_factory=dict)


# ─────────────────────────────────────────────
# 视觉计划
# ─────────────────────────────────────────────
@dataclass
class VisualPlan:
    type: Literal[
        "pdf_chart", "ui_mock", "broll", "ai_image",
        "ai_video_short", "kinetic_text", "template"
    ] = "template"
    keywords: List[str] = field(default_factory=list)
    prompt: str = ""
    use_pdf_assets: List[Dict[str, Any]] = field(default_factory=list)
    motion: MotionConfig = field(default_factory=MotionConfig)
    overlay: List[OverlayItem] = field(default_factory=list)
    asset_path: Optional[str] = None    # 已解析的素材路径

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "keywords": self.keywords,
            "prompt": self.prompt,
            "use_pdf_assets": self.use_pdf_assets,
            "motion": asdict(self.motion),
            "overlay": [asdict(o) for o in self.overlay],
            "asset_path": self.asset_path,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "VisualPlan":
        motion = MotionConfig(**d.get("motion", {}))
        overlay = [OverlayItem(**o) for o in d.get("overlay", [])]
        return cls(
            type=d.get("type", "template"),
            keywords=d.get("keywords", []),
            prompt=d.get("prompt", ""),
            use_pdf_assets=d.get("use_pdf_assets", []),
            motion=motion,
            overlay=overlay,
            asset_path=d.get("asset_path"),
        )


# ─────────────────────────────────────────────
# 渲染引用（每段产物状态）
# ─────────────────────────────────────────────
@dataclass
class RenderRef:
    segment_video: Optional[str] = None
    status: Literal["pending", "done", "failed", "skipped"] = "pending"
    hash: Optional[str] = None
    error: Optional[str] = None
    retries: int = 0


# ─────────────────────────────────────────────
# Segment（核心单元）
# ─────────────────────────────────────────────
@dataclass
class Segment:
    segment_id: str
    index: int
    start: float
    end: float
    duration: float
    text: str
    audio_ref: AudioRef = field(default_factory=AudioRef)
    visual_plan: Optional[VisualPlan] = None
    asset_refs: List[str] = field(default_factory=list)
    render_ref: RenderRef = field(default_factory=RenderRef)

    @staticmethod
    def normalize_text(text: str) -> str:
        """规范化文本（用于 hash 计算）"""
        text = text.strip()
        # 全角转半角
        text = unicodedata.normalize("NFKC", text)
        # 去多余空白
        text = re.sub(r"\s+", " ", text)
        # 统一标点
        text = text.replace("，", ",").replace("。", ".").replace("！", "!").replace("？", "?")
        return text.lower()

    @staticmethod
    def compute_id(text: str, start: float) -> str:
        """计算稳定的 segment_id"""
        norm_text = Segment.normalize_text(text)
        rounded_start = round(start * 2) / 2   # 四舍五入到 0.5 秒
        raw = f"{norm_text}|{rounded_start:.1f}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def compute_render_hash(self) -> str:
        """计算渲染哈希（用于缓存判断）"""
        parts = [
            self.segment_id,
            str(self.duration),
            self.text,
            json.dumps(self.visual_plan.to_dict() if self.visual_plan else {}),
        ]
        return hashlib.md5("|".join(parts).encode()).hexdigest()[:12]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_id": self.segment_id,
            "index": self.index,
            "start": self.start,
            "end": self.end,
            "duration": self.duration,
            "text": self.text,
            "audio_ref": asdict(self.audio_ref),
            "visual_plan": self.visual_plan.to_dict() if self.visual_plan else None,
            "asset_refs": self.asset_refs,
            "render_ref": asdict(self.render_ref),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Segment":
        audio_ref = AudioRef(**d.get("audio_ref", {}))
        vp_data = d.get("visual_plan")
        visual_plan = VisualPlan.from_dict(vp_data) if vp_data else None
        rr_data = d.get("render_ref", {})
        render_ref = RenderRef(**rr_data)
        return cls(
            segment_id=d["segment_id"],
            index=d["index"],
            start=d["start"],
            end=d["end"],
            duration=d["duration"],
            text=d["text"],
            audio_ref=audio_ref,
            visual_plan=visual_plan,
            asset_refs=d.get("asset_refs", []),
            render_ref=render_ref,
        )


# ─────────────────────────────────────────────
# 全局样式
# ─────────────────────────────────────────────
@dataclass
class GlobalStyle:
    subtitle_style: str = "clean_white"
    motion_preset: str = "soft_kenburns"
    aspect_ratio: str = "9:16"
    resolution: str = "1080x1920"   # 宽x高

    @property
    def resolution_w(self) -> int:
        return int(self.resolution.split('x')[0])

    @property
    def resolution_h(self) -> int:
        return int(self.resolution.split('x')[1])
    fps: int = 30
    font_name: str = "NotoSansCJK"
    font_size: int = 48
    font_color: str = "white"
    subtitle_bg: bool = True
    subtitle_bg_color: str = "black@0.5"
    style_version: str = "v1"


# ─────────────────────────────────────────────
# Manifest（工程总清单）
# ─────────────────────────────────────────────
@dataclass
class Manifest:
    project_id: str
    version: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    global_style: GlobalStyle = field(default_factory=GlobalStyle)
    segments: List[Segment] = field(default_factory=list)
    audio_path: str = ""
    final_video: Optional[str] = None
    build_status: Literal["pending", "building", "done", "failed"] = "pending"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "version": self.version,
            "global_style": asdict(self.global_style),
            "audio_path": self.audio_path,
            "final_video": self.final_video,
            "build_status": self.build_status,
            "segments": [s.to_dict() for s in self.segments],
        }

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: str) -> "Manifest":
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        gs = GlobalStyle(**d.get("global_style", {}))
        segments = [Segment.from_dict(s) for s in d.get("segments", [])]
        return cls(
            project_id=d["project_id"],
            version=d.get("version", ""),
            global_style=gs,
            segments=segments,
            audio_path=d.get("audio_path", ""),
            final_video=d.get("final_video"),
            build_status=d.get("build_status", "pending"),
        )


# ─────────────────────────────────────────────
# Diff 结果
# ─────────────────────────────────────────────
@dataclass
class DiffResult:
    added: List[str] = field(default_factory=list)       # segment_ids
    removed: List[str] = field(default_factory=list)
    changed: List[str] = field(default_factory=list)
    unchanged: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "added": self.added,
            "removed": self.removed,
            "changed": self.changed,
            "unchanged": self.unchanged,
            "total_changed": len(self.added) + len(self.changed),
            "total_unchanged": len(self.unchanged),
        }

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
