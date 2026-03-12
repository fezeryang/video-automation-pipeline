# Task 3: Layout Rigidity Inventory for 1024x700

## Scope and Method
- Scope locked to `src/gui/app.py` only (per Task 2 boundary).
- Constraint scan methods: regex/Grep for `setMinimumSize|setMinimumWidth|setMaximumWidth|setFixedWidth|setFixedHeight|setMaximumHeight|setMinimumHeight` plus AST checks for each call shape.
- Objective: map each rigidity constraint to affected controls, severity, and T6 remediation priority.

## BG Reconciliation
- `BG-001` maps to `C-001` and remains the primary blocker for 1024x700.
- `BG-002` maps to `C-002` and `C-003` (left panel width band lock).
- `BG-003` maps to `C-005`, `C-006`, `C-007`, `C-008`, and `C-009` (fixed-width controls).
- `BG-004` maps to `C-004` (fixed header height).
- Additional rigidity not in BG set: `C-010` and `C-011` (fixed heights in incremental/right panel).

## Constraint Inventory (Complete)
| ID | Line | Constraint | Affected controls | BG link | Severity | T6 priority | 1024x700 impact |
|---|---:|---|---|---|---|---|---|
| C-001 | `src/gui/app.py:67` | `self.setMinimumSize(1100, 750)` | Main window root; all controls indirectly constrained | BG-001 | critical | critical | Hard-blocks 1024x700 target; window is forced to 1100x750 so all small-window QA is invalid until fixed. |
| C-004 | `src/gui/app.py:108` | `header.setFixedHeight(72)` | Top header strip (title + API badges) | BG-004 | low | low | Reduces available vertical content area at 700px height but does not directly break interactions. |
| C-002 | `src/gui/app.py:161` | `panel.setMinimumWidth(380)` | Left panel container (tabs, config groups, start/stop controls) | BG-002 | high | high | Consumes fixed horizontal budget; right panel can collapse first at narrow widths. |
| C-003 | `src/gui/app.py:162` | `panel.setMaximumWidth(480)` | Left panel container width ceiling | BG-002 | medium | medium | Prevents flexible rebalancing between left/right panes once width pressure appears. |
| C-005 | `src/gui/app.py:220` | `btn_browse.setFixedWidth(64)` | New-project PDF browse action button | BG-003 | medium | medium | Fixed-size utility control resists compaction strategy in narrow form rows. |
| C-006 | `src/gui/app.py:316` | `self._pexels_quality_combo.setFixedWidth(180)` | Pexels quality combo row in asset settings | BG-003 | high | high | Large fixed width in dense row can force clipping/wrapping pressure around adjacent labels and controls. |
| C-007 | `src/gui/app.py:364` | `btn_browse_proj.setFixedWidth(64)` | Incremental-tab project browse button | BG-003 | medium | medium | Small fixed utility control contributes to cumulative rigidity in incremental tab rows. |
| C-008 | `src/gui/app.py:378` | `btn_browse_srt.setFixedWidth(64)` | Incremental-tab SRT browse button | BG-003 | medium | medium | Adds fixed-width pressure similar to C-007 in constrained horizontal space. |
| C-010 | `src/gui/app.py:400` | `self._diff_preview.setFixedHeight(100)` | Incremental tab diff preview text area | none (newly inventoried) | low | low | Fixed vertical footprint limits stacked-control flexibility in the incremental tab. |
| C-011 | `src/gui/app.py:427` | `self._progress_bar.setFixedHeight(8)` | Right-panel progress bar | none (newly inventoried) | low | low | Thin fixed height is intentional styling; negligible contribution to layout failure risk. |
| C-009 | `src/gui/app.py:452` | `btn_clear_log.setFixedWidth(80)` | Right-panel clear-log button | BG-003 | low | low | Localized rigidity; low risk to core build actions but still a non-adaptive width lock. |

## T6 Patch Order (Recommended)
1. **critical** - C-001 (`src/gui/app.py:67`) to unblock true 1024x700 execution.
2. **high** - C-002 (`src/gui/app.py:161`) and C-006 (`src/gui/app.py:316`) to reduce dominant horizontal rigidity.
3. **medium** - C-003/C-005/C-007/C-008 to restore adaptive left/right form-row behavior.
4. **low** - C-004/C-009/C-010/C-011 as post-unblock cleanups if visual regressions remain.

## Unmatched Scan Results
- Re-scan vs inventory diff: **zero unmatched constraints**.

### Raw Scan Set (for completeness)
- `src/gui/app.py:67` -> `self.setMinimumSize(1100, 750)`
- `src/gui/app.py:108` -> `header.setFixedHeight(72)`
- `src/gui/app.py:161` -> `panel.setMinimumWidth(380)`
- `src/gui/app.py:162` -> `panel.setMaximumWidth(480)`
- `src/gui/app.py:220` -> `btn_browse.setFixedWidth(64)`
- `src/gui/app.py:316` -> `self._pexels_quality_combo.setFixedWidth(180)`
- `src/gui/app.py:364` -> `btn_browse_proj.setFixedWidth(64)`
- `src/gui/app.py:378` -> `btn_browse_srt.setFixedWidth(64)`
- `src/gui/app.py:400` -> `self._diff_preview.setFixedHeight(100)`
- `src/gui/app.py:427` -> `self._progress_bar.setFixedHeight(8)`
- `src/gui/app.py:452` -> `btn_clear_log.setFixedWidth(80)`
