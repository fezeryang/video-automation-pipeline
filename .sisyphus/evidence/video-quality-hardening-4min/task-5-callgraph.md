# Step5 Subtitle/Emphasis Escape and Positioning Call Graph

Scope: `src/steps/step5_render.py`

## Call Graph (manifest -> FFmpeg subtitle filter string)

```text
run_step5(manifest, ...)
  -> style = manifest.global_style
  -> for seg in manifest.segments:
       -> render_segment(seg, output_path, style)
            -> subtitle_filter = _build_subtitle_filter(seg, style, width, height)
                 -> lines = _wrap_subtitle_lines(seg.text, ...)
                 -> wrapped_text = "\\n".join(lines)
                 -> escaped = _escape_ffmpeg_text(wrapped_text)
                 -> emphasis_tokens = _extract_subtitle_emphasis_tokens(seg)
                 -> if animated subtitle style (fade/slide/scale/flashing):
                      -> base_filter = generate_text_animation(text=wrapped_text, x=safe_center_x, y=top_y, ...)
                      -> emphasis_filters = _build_emphasis_filters(lines, emphasis_tokens, style, width, top_y, line_height, font_file)
                      -> return ",".join([base_filter] + emphasis_filters)
                    else:
                      -> base_filter = "drawtext=...text='{escaped}'...x=max(horizontal_margin\\,(w-text_w)/2):y={top_y}..."
                      -> emphasis_filters = _build_emphasis_filters(...)
                      -> return ",".join([base_filter] + emphasis_filters)
            -> full_filter = "{video_filter};[v]{subtitle_filter}[vout|vsub]..."
            -> ffmpeg -filter_complex "{full_filter}"
```

## Required function traces

### 1) `_escape_ffmpeg_text(text)`

Exact transform order:
1. `\\` -> `\\\\`
2. newline `\n` -> `\\n`
3. `'` -> `\\'`
4. `:` -> `\\:`
5. `[` -> `\\[` and `]` -> `\\]`
6. `,` -> `\\,`

Meaning for Step5 subtitle/emphasis:
- **Newline escape point**: in `_build_subtitle_filter`, after wrapped lines are joined with real newlines, then escaped for `drawtext`.
- **Comma escape point**: also in `_build_subtitle_filter` and in `_build_emphasis_filters`, preventing filtergraph separator collisions.
- This function is also used by placeholder rendering (`_render_placeholder`), but Step5 subtitle assembly path is through `_build_subtitle_filter` and `_build_emphasis_filters`.

### 2) `_build_subtitle_filter(segment, style, width, height)`

Data origin and assembly:
- Subtitle text source: `segment.text` (from `Manifest.segments[*].text`).
- Style source: `GlobalStyle` from `manifest.global_style` (`font_size`, `font_color`, `subtitle_style`, `subtitle_bg`, `subtitle_bg_color`).

Positioning and layout flow:
- `horizontal_margin = max(24, int(width * 0.04))`
- `lines = _wrap_subtitle_lines(text, max_width_px=width-2*margin, font_size, max_lines=3)`
- `line_height = max(1, int(style.font_size * 1.3))`
- `block_height = line_height * len(lines)`
- `bottom_margin = max(24, int(height * 0.08))`
- `top_y = max(int(height * 0.55), height - block_height - bottom_margin)`

Filter string branches:
- **Animated (`fade|slide|scale|flashing`)**
  - `safe_center_x = max(horizontal_margin\\,(w-text_w)/2)` (note escaped comma for expression parsing).
  - Base is built by `generate_text_animation(...)` using unescaped `wrapped_text`.
  - Emphasis overlays still come from `_build_emphasis_filters(...)` and are appended by comma-join.
- **Static (all other styles)**
  - Base `drawtext` uses `escaped` subtitle text from `_escape_ffmpeg_text`.
  - Uses x center clamp expression `x=max(horizontal_margin\\,(w-text_w)/2)`.
  - Optional subtitle box controlled by `subtitle_bg` and `subtitle_bg_color`.

Common final return:
- Returns `",".join([base_filter] + emphasis_filters)`.
- This means each emphasis token highlight is an additional `drawtext` filter chained after the base subtitle filter.

### 3) `_build_emphasis_filters(lines, emphasis_tokens, style, width, top_y, line_height, font_file)`

Token source:
- `emphasis_tokens` comes from `_extract_subtitle_emphasis_tokens(segment)`:
  - Reads `segment.visual_plan.overlay[*]` where `kind == "subtitle_emphasis"`.
  - Reads `item.extra["tokens"]` list.
  - Dedupes and filters tokens (non-empty, compact length <= 8, not equal to full subtitle text, max 6).

Per-line, per-token positioning:
- Computes line center start:
  - `line_width = _estimate_text_width(line, font_size)`
  - `line_x = max(horizontal_margin, (width - line_width)/2)`
- For each token match within a line:
  - `hit = lowered_line.find(search, start_at)`
  - `prefix = line[:hit]`
  - `x_value = line_x + _estimate_text_width(prefix, font_size)`
  - Constrains x: `x_value = min(max(horizontal_margin, x_value), width-horizontal_margin-token_width)`
  - `y_value = top_y + line_index * line_height`

Escape and output:
- `token_text` is escaped via `_escape_ffmpeg_text(token_text)` before embedding in `drawtext=text='...'`.
- Emits one yellow `drawtext` highlight per match (`fontcolor=yellow`, border/shadow enabled).
- Returns list of filter strings; caller comma-joins them with the base subtitle filter.

## Escape points and filtergraph safety summary

1. **Text payload escape** (`_escape_ffmpeg_text`): protects literal subtitle/token text from FFmpeg parser conflicts.
2. **Expression-level comma escape** (`\\,` in x expressions): protects `max(a,b)` style expressions used inside filter options.
3. **Filter-chain separator commas**: top-level `",".join(...)` intentionally creates filter boundaries; therefore text commas must be escaped beforehand.

## End-to-end data flow map

```text
Manifest.global_style + Manifest.segments[i]
  -> run_step5(...)
  -> render_segment(segment, style)
  -> _build_subtitle_filter(segment.text, segment.visual_plan.overlay tokens, style, resolution)
      -> wrapping + escaping + y/x calculations
      -> base subtitle filter + optional emphasis drawtext overlays
  -> subtitle_filter string inserted into filter_complex
  -> FFmpeg executes final filter graph and renders segment video
```
