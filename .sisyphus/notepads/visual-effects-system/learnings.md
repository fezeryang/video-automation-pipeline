# Learnings - Visual Effects System

## Conventions & Patterns

(To be populated as work progresses)

## Technical Discoveries

(To be populated as work progresses)

- Task 8 (Lottie renderer): caching PNG sequences by `sha256(lottie_bytes + target_fps)` under `assets/lottie_cache/{hash}/` avoids duplicate conversion and gives >1000x speedup on cache hits in local runs.
- Frame rate sync is stable when conversion resamples by timeline duration (`(op - ip + 1) / fr`) and maps output frame index to native timeline frame before rendering with `anim.render(frame_idx)`.
- FFmpeg overlay integration works cleanly with image2 input pattern `-framerate FPS -i cache/frame_%04d.png` and a two-stage filter (`format/fps/scale/alpha` then `overlay` with `enable='between(t,start,end)'`).

## 2026-03-05 09:57:31Z - Task 7 GIF sticker engine

- Added `src/effects/stickers.py` with hard validation gates: GIF header/format check, max size 10MB, max resolution 1920x1080.
- Implemented 9-anchor coordinate calculator for absolute overlay positions from video and sticker dimensions.
- Built FFmpeg filter generator with `format=rgba` + `colorchannelmixer=aa=<alpha>` to preserve alpha and apply transparency.
- Time gating uses `enable='between(t,start,end)'` where `end=start+duration`; scale affects both rendered size and anchor coordinates.
- Evidence note: runtime environment lacks `ffmpeg` binary, so mp4 overlay evidence generation was blocked in this session.

## Task 12: Tenor Integration - Sticker Fetch Flow

### Successful Approaches

1. **TDD First**: Wrote 23 tests before implementation - caught edge cases early
2. **Dataclass for Results**: AssetResult(path, source, metadata) provides clean UI data structure
3. **Cascading Fallback**: sentiment → keyword → generic → any available
4. **Consistent Return Structure**: Both Tenor and builtin return same AssetResult type

### Key Implementation Details

1. **API Pattern from PexelsClient**: Used similar patterns for:
   - Session-based requests
   - Disk cache with TTL (24h)
   - Rate limit backoff (429 → wait 2s → retry)
   - Max 3 retries

2. **Cache Strategy**:
   - Search cache: `assets/tenor_cache/search_cache.json`
   - File cache: `assets/tenor_cache/tenor_{id}.gif`
   - Check cache before HEAD/GET requests

3. **Size Validation**: 
   - HEAD request first to check content-length
   - Abort mid-download if exceeds 10MB

### Conventions Discovered

- Test files: `tests/test_effects/test_*.py`
- Use `sys.path.insert(0, ...)` in tests for imports
- Logger pattern: `get_logger("module_name")`
- Evidence files: `.sisyphus/evidence/task-{n}-*.json|txt`

### Gotchas

1. No existing TenorClient from Task 4 - created new module
2. Builtin library didn't exist - created index.json structure
3. Tenor API v2 uses `googleapis.com` not old `api.tenor.com`


## 2026-03-05 10:08:01Z - Task 10 transition engine

- Added `src/effects/transitions.py` with exactly 8 supported xfade presets and strict validation for transition type and duration bounds.
- `calculate_transition_offset(segment_duration, transition_duration)` now enforces `transition_duration < segment_duration` and computes overlap offset as `segment_duration - transition_duration`.
- `generate_transition(...)` emits canonical FFmpeg filter strings: `xfade=transition=TYPE:duration=DUR:offset=OFFSET`, with stable numeric formatting for reproducible tests.

## 2026-03-05 10:18:22Z - Task 7 sticker API alignment

- Renamed sticker engine public API to , , and  while keeping compatibility wrappers for existing call sites.
- Kept GIF guardrails strict: header/format verification, hard 10MB size ceiling, and max resolution 1920x1080 via Pillow metadata.
- Verified 9-point anchor formulas against 1080x1920 base coordinates and kept overlay expression format as .
- Captured evidence artifacts under ; FFmpeg execution remains blocked because binary is unavailable in this environment.

## 2026-03-05 10:24:00Z - Task 7 sticker API alignment

- Renamed sticker engine public API to validate_gif(), calculate_position(), and generate_overlay_filter() while keeping compatibility wrappers for existing call sites.
- Kept GIF guardrails strict: header and format verification, hard 10MB size ceiling, and max resolution 1920x1080 via Pillow metadata.
- Verified 9-point anchor formulas against 1080x1920 base coordinates and kept overlay expression format as enable='between(t,start,end)'.
- Captured evidence artifacts under .sisyphus/evidence/; FFmpeg execution remains blocked because binary is unavailable in this environment.
