
## Task 1: Overflow Metric Definition (2026-03-11)

### Constants Added
- **MAX_SUBTITLE_WIDTH_RATIO = 0.92**: Safe width as 92% of video width
- **MIN_MARGIN_PCT = 0.04**: Minimum 4% horizontal margin
- **MAX_UNSPLITTABLE_TOKEN_WIDTH_RATIO = 0.88**: Truncation threshold at 88%

### Helper Function Pattern
Created `_get_safe_subtitle_width(video_width, font_size)` for centralized width calculation:
- Simple formula: `int(video_width * MAX_SUBTITLE_WIDTH_RATIO)`
- Single source of truth for safe bounds
- Easy to test and verify

### Unsplittable Token Handling
Deterministic truncation strategy in `_wrap_subtitle_lines()`:
- Check text width against threshold before wrapping
- Character-by-character truncation loop
- Always append "..." within safe bounds
- Log warning with original and truncated text
- Early return prevents further processing

### Integration Points
Updated `_build_subtitle_filter()` to:
- Use `MIN_MARGIN_PCT` constant for margin calculation
- Call `_get_safe_subtitle_width()` for max_width_px
- Pass `video_width` parameter to `_wrap_subtitle_lines()`

### Character Width Estimation
Existing `_char_unit_width()` function provides accurate per-character weights:
- CJK characters: 1.0 unit
- ASCII: 0.56 unit
- Whitespace: 0.35 unit
- Critical for mixed-language overflow detection

### Design Decisions
✅ No dynamic font scaling - keeps implementation simple
✅ Width-based formula - deterministic and predictable
✅ Ellipsis truncation - clear visual indicator
✅ Warning logs - full audit trail for edge cases
✅ Module-level constants - easily adjustable


## Task 2: AI Prompt Hardening (2026-03-11)

### Prompt Constraints Added
- **Segmentation Guidance**: Instructed LLM to keep subtitle segments under 40 characters.
- **Emphasis Token Length**: Hard limit of 1-6 characters for `subtitle_emphasis`.
- **Exact Match Requirement**: Tokens must be exact substrings of the source text (no paraphrasing).
- **Denoising Rules**: Explicitly forbade duplicates and common stop words (的, 了, 和, 是).

### Prompt Structure Improvements
- **Consolidated Rules**: Removed redundant "画面类型选择规则" sections.
- **Clearer Formatting**: Used bold headers and bullet points for better LLM instruction following.
- **Hardened JSON Schema**: Reinforced the requirement for strict JSON output.

### Design Decisions
- ✅ **Prompt-level enforcement**: Prioritized instruction hardening over complex post-processing logic.
- ✅ **Exact substring constraint**: Ensures visual highlights align perfectly with displayed text.
- ✅ **Length-aware planning**: Encourages the LLM to focus on core visual elements when segments are long.
## Task 3: GlobalStyle Schema Extension

**Date**: 2026-03-11

**What Was Done**:
- Added `enable_subtitle_effects: bool = True` field to GlobalStyle dataclass
- Integrated new field into `render_related_fields()` for render_hash calculation
- Ensured backward compatibility with old manifests via default value

**Key Insights**:
1. Dataclass field defaults ensure backward compatibility automatically
2. The Manifest.load() field filtering (line 375) handles unknown fields gracefully
3. Boolean fields in render_hash properly invalidate cache when toggled
4. Placement after style_version maintains logical field grouping

**Testing Strategy**:
- LSP diagnostics confirmed no syntax/type errors
- Runtime instantiation verified default value works
- Backward compatibility tested with old manifest format (missing field)
- Forward compatibility tested with explicit False value
- render_related_fields() output validated for both states

**Pattern**: Extending config schema with optional features requires:
1. Default value that preserves existing behavior (True = effects ON)
2. Integration into hash calculation for cache invalidation
3. Verification of field filtering in deserialization path

- Task 5: Added deterministic subtitle hard-bound enforcement in step1/step2 via src/utils/srt_utils.py using _get_safe_subtitle_width(video_width, font_size).
- merge_short_segments and manifest merge now block merges that would exceed safe width or max_duration, preserving merge logic while preventing overflow regressions.
- split_long_segments and manifest split now use punctuation-first deterministic splitting with word-boundary fallback and forced deterministic chunk fallback when only duration triggers split.

## Task 7: CLI Toggles for Subtitle Effects (2026-03-11)

**What Was Done**:
- Added `--no-subtitle-effects` CLI flag to build.py (line 57)
- Wired flag into GlobalStyle instantiation: `enable_subtitle_effects=not args.no_subtitle_effects` (line 120)
- Default behavior: effects ENABLED (backward compatible)

**CLI Pattern Choice**:
- Used `--no-subtitle-effects` (store_true) instead of `--enable-subtitle-effects` (store_false)
- Rationale: Clearer UX - users explicitly disable effects vs. implicit negation
- Default aligns with existing GlobalStyle field default (True)

**Integration Points**:
- Argument added after `--local-whisper` (line 57)
- GlobalStyle instantiation updated to include new parameter (line 117-121)
- Flag appears correctly in CLI help with Chinese description

**Verification**:
- LSP diagnostics: Clean (no errors)
- CLI help: Flag visible with description "禁用字幕渐变和高亮效果"
- Argument ordering preserved for backward compatibility

**Design Decisions**:
✅ Negative flag pattern (`--no-X`) for opt-out features
✅ Explicit parameter passing to GlobalStyle (no implicit defaults)
✅ Placed alongside other toggle flags (--no-ai-image, --local-whisper)
✅ Chinese help text matches existing convention

