"""
核心数据模型：定义 Segment、Manifest、VisualPlan 等数据结构

Segment 唯一标识策略（v2）：
  content_key = hash(normalize(text))          # 只与文本内容相关
  segment_key = content_key + "#" + occurrence_index  # 处理重复句子
  occurrence_index: 在整条字幕中相同 content_key 出现的第几次（1,2,3…）

不使用 start_time 作为主键，避免音频重对齐时全量失效。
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
        motion_data = d.get("motion", {})
        if isinstance(motion_data, dict):
            motion = MotionConfig(**motion_data)
        else:
            motion = MotionConfig()
        overlay = [
            OverlayItem(**o) for o in d.get("overlay", [])
            if isinstance(o, dict)
        ]
        return cls(
            type=d.get("type", "template"),
            keywords=d.get("keywords", []),
            prompt=d.get("prompt", ""),
            use_pdf_assets=d.get("use_pdf_assets", []),
            motion=motion,
            overlay=overlay,
            asset_path=d.get("asset_path"),
        )

    def compute_plan_hash(self, global_style_asset_fields: str = "") -> str:
        """
        计算 plan_hash：用于判断素材是否需要重新生成/检索。
        plan_hash = hash(visual_plan 关键字段 + global_style 素材相关字段)
        """
        key_fields = {
            "type": self.type,
            "keywords": sorted(self.keywords),
            "prompt": self.prompt,
            "use_pdf_assets": self.use_pdf_assets,
        }
        raw = json.dumps(key_fields, sort_keys=True) + "|" + global_style_asset_fields
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


# ─────────────────────────────────────────────
# 素材引用（v2：含 asset_hash）
# ─────────────────────────────────────────────
@dataclass
class AssetRef:
    kind: str = "template"          # stock_video / ai_image / pdf_chart / template / broll
    path: str = ""
    asset_hash: str = ""            # 素材文件内容哈希（用于 render_hash 计算）

    def to_dict(self) -> Dict[str, Any]:
        return {"kind": self.kind, "path": self.path, "asset_hash": self.asset_hash}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "AssetRef":
        return cls(
            kind=d.get("kind", "template"),
            path=d.get("path", ""),
            asset_hash=d.get("asset_hash", ""),
        )


# ─────────────────────────────────────────────
# 渲染引用（v2：含 render_hash）
# ─────────────────────────────────────────────
@dataclass
class RenderRef:
    segment_video_path: Optional[str] = None
    render_hash: Optional[str] = None
    status: Literal["pending", "ok", "failed", "skipped"] = "pending"
    error: Optional[str] = None
    retries: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_video_path": self.segment_video_path,
            "render_hash": self.render_hash,
            "status": self.status,
            "error": self.error,
            "retries": self.retries,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "RenderRef":
        return cls(
            segment_video_path=d.get("segment_video_path"),
            render_hash=d.get("render_hash"),
            status=d.get("status", "pending"),
            error=d.get("error"),
            retries=d.get("retries", 0),
        )


# ─────────────────────────────────────────────
# Segment（核心单元，v2）
# ─────────────────────────────────────────────
@dataclass
class Segment:
    # ── 标识（v2 双层 key）──
    segment_key: str        # content_key + "#" + occurrence_index，如 "c9ab...#2"
    content_key: str        # hash(normalize(text))，只与文本内容相关

    # ── 位置 ──
    index: int
    start: float
    end: float
    duration: float
    text: str

    # ── 生产数据 ──
    audio_ref: AudioRef = field(default_factory=AudioRef)
    visual_plan: Optional[VisualPlan] = None
    plan_hash: Optional[str] = None         # hash(visual_plan + global_style 素材字段)
    asset_refs: List[AssetRef] = field(default_factory=list)
    render_ref: RenderRef = field(default_factory=RenderRef)

    # ─────────────────────────────────────────
    # 静态工具方法
    # ─────────────────────────────────────────
    @staticmethod
    def normalize_text(text: str) -> str:
        """规范化文本（用于 content_key 计算）"""
        text = text.strip()
        text = unicodedata.normalize("NFKC", text)
        text = re.sub(r"\s+", " ", text)
        # 统一标点
        for src, dst in [("，", ","), ("。", "."), ("！", "!"), ("？", "?"),
                         ("：", ":"), ("；", ";"), ("、", ",")]:
            text = text.replace(src, dst)
        return text.lower()

    @staticmethod
    def compute_content_key(text: str) -> str:
        """计算 content_key = hash(normalize(text))"""
        norm = Segment.normalize_text(text)
        return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]

    @staticmethod
    def compute_segment_key(content_key: str, occurrence_index: int) -> str:
        """计算 segment_key = content_key + '#' + occurrence_index"""
        return f"{content_key}#{occurrence_index}"

    def compute_render_hash(self, global_style_render_fields: str = "") -> str:
        """
        计算 render_hash：用于判断片段是否需要重渲。
        render_hash = hash(plan_hash + start + end + subtitle_style + motion + asset_hashes)
        """
        asset_hashes = "|".join(sorted(a.asset_hash for a in self.asset_refs))
        motion_str = ""
        if self.visual_plan:
            motion_str = f"{self.visual_plan.motion.preset}:{self.visual_plan.motion.speed}"
        raw = (
            f"{self.plan_hash or ''}|"
            f"{self.start:.3f}|{self.end:.3f}|"
            f"{motion_str}|"
            f"{asset_hashes}|"
            f"{global_style_render_fields}"
        )
        return hashlib.md5(raw.encode()).hexdigest()[:12]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_key": self.segment_key,
            "content_key": self.content_key,
            "index": self.index,
            "start": self.start,
            "end": self.end,
            "duration": self.duration,
            "text": self.text,
            "audio_ref": asdict(self.audio_ref),
            "visual_plan": self.visual_plan.to_dict() if self.visual_plan else None,
            "plan_hash": self.plan_hash,
            "asset_refs": [a.to_dict() for a in self.asset_refs],
            "render_ref": self.render_ref.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Segment":
        audio_ref = AudioRef(**d.get("audio_ref", {}))
        vp_data = d.get("visual_plan")
        visual_plan = VisualPlan.from_dict(vp_data) if vp_data else None
        asset_refs = [AssetRef.from_dict(a) for a in d.get("asset_refs", [])]
        render_ref = RenderRef.from_dict(d.get("render_ref", {}))
        return cls(
            segment_key=d["segment_key"],
            content_key=d["content_key"],
            index=d["index"],
            start=d["start"],
            end=d["end"],
            duration=d["duration"],
            text=d["text"],
            audio_ref=audio_ref,
            visual_plan=visual_plan,
            plan_hash=d.get("plan_hash"),
            asset_refs=asset_refs,
            render_ref=render_ref,
        )


# ─────────────────────────────────────────────
# 全局样式
# ─────────────────────────────────────────────
@dataclass
class GlobalStyle:
    subtitle_style: str = "clean"
    motion_preset: str = "soft"
    aspect_ratio: str = "9:16"
    resolution: str = "1080x1920"
    fps: int = 30
    font_name: str = "NotoSansCJK"
    font_size: int = 48
    font_color: str = "white"
    subtitle_bg: bool = True
    subtitle_bg_color: str = "black@0.5"
    style_version: str = "v1"
    # Precedence: CLI > GUI/Session Config > Manifest Defaults
    # Default: True (Backward compatible, effects ON by default)
    enable_subtitle_effects: bool = True

    @property
    def resolution_w(self) -> int:
        return int(self.resolution.split("x")[0])

    @property
    def resolution_h(self) -> int:
        return int(self.resolution.split("x")[1])

    def asset_related_fields(self) -> str:
        """返回影响素材生成的字段（用于 plan_hash 计算）"""
        return f"{self.aspect_ratio}|{self.resolution}|{self.style_version}"

    def render_related_fields(self) -> str:
        """返回影响渲染的字段（用于 render_hash 计算）"""
        return (
            f"{self.subtitle_style}|{self.motion_preset}|"
            f"{self.fps}|{self.font_size}|{self.font_color}|"
            f"{self.subtitle_bg}|{self.subtitle_bg_color}|"
            f"{self.enable_subtitle_effects}|{self.style_version}"
        )


# ─────────────────────────────────────────────
# Manifest（工程总清单，v2）
# ─────────────────────────────────────────────
@dataclass
class Manifest:
    project_id: str
    build_id: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    global_style: GlobalStyle = field(default_factory=GlobalStyle)
    segments: List[Segment] = field(default_factory=list)
    audio_path: str = ""
    final_video: Optional[str] = None
    build_status: Literal["pending", "building", "done", "failed"] = "pending"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "build_id": self.build_id,
            "global_style": asdict(self.global_style),
            "audio_path": self.audio_path,
            "final_video": self.final_video,
            "build_status": self.build_status,
            "segments": [s.to_dict() for s in self.segments],
        }

    def save(self, path: str) -> None:
        import os
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: str) -> "Manifest":
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        # 兼容旧格式（version → build_id）
        build_id = d.get("build_id") or d.get("version", datetime.utcnow().isoformat() + "Z")
        gs_data = d.get("global_style", {})
        # 过滤掉不在 GlobalStyle 字段中的 key
        valid_fields = {f.name for f in GlobalStyle.__dataclass_fields__.values()}
        gs_data_clean = {k: v for k, v in gs_data.items() if k in valid_fields}
        gs = GlobalStyle(**gs_data_clean)
        segments = [Segment.from_dict(s) for s in d.get("segments", [])]
        return cls(
            project_id=d["project_id"],
            build_id=build_id,
            global_style=gs,
            segments=segments,
            audio_path=d.get("audio_path", ""),
            final_video=d.get("final_video"),
            build_status=d.get("build_status", "pending"),
        )


# ─────────────────────────────────────────────
# 变更类型枚举
# ─────────────────────────────────────────────
class ChangeType:
    TEXT = "TEXT"       # 文本内容变化 → 必须重做 visual_plan + 素材 + 渲染
    TIMING = "TIMING"   # 时间轴变化（文本不变）→ 可复用素材，只重渲
    STYLE = "STYLE"     # 全局样式变化 → 重渲（可选是否重做 plan）
    ADDED = "ADDED"     # 新增段落 → 全部重做
    REMOVED = "REMOVED" # 删除段落 → 清理产物


# ─────────────────────────────────────────────
# Diff 结果（v2：分级变更）
# ─────────────────────────────────────────────
@dataclass
class SegmentChange:
    segment_key: str
    change_type: str    # ChangeType 中的值
    old_segment: Optional[Segment] = None
    new_segment: Optional[Segment] = None


@dataclass
class DiffResult:
    added: List[str] = field(default_factory=list)       # segment_keys
    removed: List[str] = field(default_factory=list)
    changed_text: List[str] = field(default_factory=list)    # changed(TEXT)
    changed_timing: List[str] = field(default_factory=list)  # changed(TIMING)
    changed_style: List[str] = field(default_factory=list)   # changed(STYLE)
    unchanged: List[str] = field(default_factory=list)
    changes: List[SegmentChange] = field(default_factory=list)  # 详细变更列表

    @property
    def all_changed(self) -> List[str]:
        """所有需要重建的 segment_keys"""
        return self.added + self.changed_text + self.changed_timing + self.changed_style

    @property
    def need_new_visual_plan(self) -> List[str]:
        """需要重新生成 visual_plan 的 segment_keys（TEXT + ADDED）"""
        return self.added + self.changed_text

    @property
    def need_new_assets(self) -> List[str]:
        """需要重新生成/检索素材的 segment_keys（plan_hash 变化时）"""
        return self.added + self.changed_text
        # TIMING 和 STYLE 不重做素材（plan_hash 不变）

    @property
    def need_rerender(self) -> List[str]:
        """需要重渲片段的 segment_keys（全部变更类型）"""
        return self.all_changed

    def to_dict(self) -> Dict[str, Any]:
        return {
            "added": self.added,
            "removed": self.removed,
            "changed": {
                "TEXT": self.changed_text,
                "TIMING": self.changed_timing,
                "STYLE": self.changed_style,
            },
            "unchanged": self.unchanged,
            "summary": {
                "total_added": len(self.added),
                "total_removed": len(self.removed),
                "total_changed_text": len(self.changed_text),
                "total_changed_timing": len(self.changed_timing),
                "total_changed_style": len(self.changed_style),
                "total_unchanged": len(self.unchanged),
                "total_need_rerender": len(self.need_rerender),
                "total_reuse_assets": len(self.changed_timing) + len(self.changed_style),
            },
        }

    def save(self, path: str) -> None:
        import os
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
