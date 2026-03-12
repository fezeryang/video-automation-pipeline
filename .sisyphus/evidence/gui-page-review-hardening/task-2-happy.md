# Task 2: GUI Entrypoint Scope Matrix

**Date**: 2026-03-12  
**Task**: Audit active GUI entrypoint boundary and lock implementation scope  
**Status**: ✓ SCOPE RESOLVED

---

## SCOPE DECISION

### PRIMARY TARGET (In-Scope for This Hardening Pass)
- **File**: `src/gui/app.py`
- **Path**: `/home/fezer/intern/videoauto/src/gui/app.py`
- **Size**: 39K (940 lines)
- **Last Modified**: 2026-03-11 14:20
- **Active References**:
  - `test_gui.py:12` — `from src.gui.app import VideoAutomationApp`
  - Modular structure: imports from `src.gui.styles`, `src.gui.widgets`, `src.gui.worker`

### DEFERRED TARGET (Out-of-Scope for This Pass)
- **File**: `gui_app.py`
- **Path**: `/home/fezer/intern/videoauto/gui_app.py`
- **Size**: 47K (1230 lines)
- **Last Modified**: 2026-03-11 18:01
- **Active References**:
  - `launch_gui.sh:40` — `python3.11 gui_app.py`
- **Divergence**: +290 lines, inlines COLORS/STYLE_SHEET/WorkerThread/StepIndicator (no modular imports)

---

## RATIONALE

### Evidence Supporting `src/gui/app.py` as Primary Target

1. **Modular Architecture**:
   - `src/gui/app.py` uses clean module separation:
     - `from src.gui.styles import COLORS, STYLE_SHEET`
     - `from src.gui.widgets import StepIndicator`
     - `from src.gui.worker import WorkerThread`
   - This aligns with plan scope: `src/gui/app.py` + `src/gui/styles.py`

2. **Test Harness Integration**:
   - `test_gui.py` explicitly imports `from src.gui.app`
   - All baseline evidence (task-1) used `test_gui.py` → requires `src.gui.app`

3. **Git History**:
   - `src/gui/app.py` commit f99ab9b: "feat(core): subtitle effects hardening and GUI app"
   - Most recent refactor includes subtitle effects integration (line 686: `enable_subtitle_effects`)
   - Active development path for planned hardening work

4. **Plan References**:
   - Plan line 56: "Targeted layout hardening changes in `src/gui/app.py`"
   - Plan line 68: "Scope-limited fixes in active GUI path (`src/gui/app.py` + `src/gui/styles.py`)"
   - Plan line 186: "`src/gui/app.py:67` - current minimum size constraint"

### Why `gui_app.py` is Deferred

1. **Launch Script Divergence**:
   - `launch_gui.sh` uses `gui_app.py` as standalone entry
   - Lines 15-22: `APP_DIR = Path(__file__).parent` (root-level, not `src/gui/`)
   - No modular imports → monolithic single-file variant

2. **Scope Contamination Risk**:
   - Inlines 300+ lines of styles/widgets/worker code
   - Changes would require duplicate edits across both files
   - Plan explicitly guards against "broad cross-project refactor" (line 75)

3. **Acceptance Criteria Alignment**:
   - Task F4 (Scope Fidelity Check) requires "only planned GUI files changed"
   - Editing both `src/gui/app.py` AND `gui_app.py` violates single-target hardening principle

4. **Test Harness Dependency**:
   - All QA scenarios (task-1, task-5, task-8, task-10) use `test_gui.py` → `src.gui.app`
   - Switching targets mid-stream would invalidate task-1 baseline evidence

---

## IMPLEMENTATION SCOPE LOCK

### In-Scope Files (Approved for Editing)
1. `src/gui/app.py` — layout constraint hardening (T6)
2. `src/gui/styles.py` — contrast token adjustments (T7)
3. `test_gui.py` — geometry/interaction assertions (T8)
4. `tests/*gui*` — contrast ratio checks (T9)

### Out-of-Scope Files (MUST NOT EDIT)
1. `gui_app.py` — standalone variant, launch script only
2. `src/gui/widgets.py` — no defect references in plan
3. `src/gui/worker.py` — no defect references in plan
4. Backend/business logic modules — plan guardrail line 73

### Deferred/Mirror Strategy for `gui_app.py`
- **Action**: DEFER to post-hardening sync pass (outside current plan scope)
- **Reason**: Editing both targets simultaneously violates:
  - Plan line 75: "No broad cross-project refactor; only defect-targeted GUI hardening"
  - Task F4 scope fidelity requirement
- **Future Work**: After T1-T13 completion, if `gui_app.py` requires sync, treat as separate maintenance task with explicit diff/mirror plan

---

## KEY DIFFERENCES (src/gui/app.py vs gui_app.py)

| Aspect | `src/gui/app.py` | `gui_app.py` |
|--------|------------------|--------------|
| **Lines** | 940 | 1230 (+290) |
| **Size** | 39K | 47K (+8K) |
| **APP_DIR** | `Path(__file__).parent.parent.parent` | `Path(__file__).parent` |
| **Imports** | Modular (`src.gui.styles`, `src.gui.widgets`, `src.gui.worker`) | Monolithic (inlines all) |
| **COLORS** | Imported from `src.gui.styles` | Defined inline (lines 44-61) |
| **STYLE_SHEET** | Imported from `src.gui.styles` | Defined inline (lines 63-278) |
| **WorkerThread** | Imported from `src.gui.worker` | Defined inline (lines 284-303) |
| **StepIndicator** | Imported from `src.gui.widgets` | Defined inline (lines 308-351) |
| **Test Integration** | ✓ `test_gui.py` imports this | ✗ Not used in tests |
| **Launch Script** | ✗ Not used | ✓ `launch_gui.sh` entry |
| **Subtitle Effects** | Line 686: `enable_subtitle_effects` param present | Line 977: Missing param (old version?) |

---

## VERIFICATION

```bash
# Active primary target exists and is modular
$ wc -l src/gui/app.py
940 src/gui/app.py

$ grep -n "from src.gui" src/gui/app.py | head -3
36:from src.gui.styles import COLORS, STYLE_SHEET
37:from src.gui.widgets import StepIndicator
38:from src.gui.worker import WorkerThread

# Test harness confirms src/gui/app.py is active target
$ grep -n "from src.gui.app" test_gui.py
12:from src.gui.app import VideoAutomationApp

# Deferred target is standalone launcher variant
$ grep -n "from src.gui" gui_app.py
(no results — monolithic, no modular imports)

$ grep -n "gui_app.py" launch_gui.sh
40:python3.11 gui_app.py
```

---

## BLOCKER CONFIRMATION

From task-1 baseline evidence (BG-001):
- **Location**: `src/gui/app.py:67`
- **Code**: `self.setMinimumSize(1100, 750)`
- **Impact**: Blocks 1024x700 target → T6 must edit `src/gui/app.py`

This confirms `src/gui/app.py` is the correct hardening target containing the known defect.

---

## SCOPE MATRIX SUMMARY

| File | Status | Reason | Tasks |
|------|--------|--------|-------|
| `src/gui/app.py` | **IN-SCOPE** | Active target, modular, test-integrated, contains BG-001 blocker | T6, T8, T10, T11, T13 |
| `src/gui/styles.py` | **IN-SCOPE** | Contrast token source, plan-specified | T7, T9, T11 |
| `test_gui.py` | **IN-SCOPE** | Baseline harness, assertion target | T8, T11 |
| `tests/*gui*` | **IN-SCOPE** | Contrast checks, regression | T9, T11 |
| `gui_app.py` | **OUT-OF-SCOPE** | Standalone launcher variant, defer to post-hardening sync | NONE |
| `src/gui/widgets.py` | **OUT-OF-SCOPE** | No defect references in plan | NONE |
| `src/gui/worker.py` | **OUT-OF-SCOPE** | No defect references in plan | NONE |

---

## ACCEPTANCE CRITERIA MET

- ✓ **Explicit in-scope/out-of-scope boundary** between `src/gui/app.py` and `gui_app.py`
- ✓ **Scope matrix uniquely identifies implementation target** for upcoming patch tasks
- ✓ **Concrete evidence** (test imports, git history, file structure) for primary path selection
- ✓ **Explicit statement** on `gui_app.py` handling: DEFER (no mirror, no edit in this pass)
- ✓ **Rationale** for why primary path selected and secondary deferred

---

## NEXT STEPS (for T6/T7 Implementation)

1. **T6 (Layout Hardening)**: Edit `src/gui/app.py` lines:
   - 67: `setMinimumSize(1100, 750)` → reduce to `(1024, 700)` or remove
   - 161-162: Left panel min/max width constraints
   - 220, 316, 364, 378, 452: Fixed-width controls per T3 inventory

2. **T7 (Contrast Hardening)**: Edit `src/gui/styles.py` tokens:
   - 12: `text_secondary` value adjustment
   - 13: `text_muted` value adjustment
   - Per T4 hotspot map thresholds

3. **DO NOT EDIT**: `gui_app.py`, `src/gui/widgets.py`, `src/gui/worker.py`

4. **F4 Scope Fidelity Check**: Verify only `src/gui/app.py`, `src/gui/styles.py`, `test_gui.py`, `tests/*gui*` modified

---

**Status**: Scope locked. Primary target: `src/gui/app.py`. Deferred target: `gui_app.py`. Ready for T3/T4 inventory tasks and T6/T7 implementation.
