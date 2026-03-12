# Baseline GUI Issues Summary - Task 1
**Date**: 2026-03-12  
**Window Sizes Tested**: 1200x820 (standard), 1024x700 (small target)

---

## Critical Issue: Hard Minimum Size Constraint

### Issue #1: Cannot Achieve 1024x700 Target
**Location**: `src/gui/app.py:67`  
**Code**: `self.setMinimumSize(1100, 750)`

**Problem**:
- Requested window size: 1024x700
- Actual window size enforced: 1100x750
- **Hard constraint prevents small-window target compliance**

**Impact**:
- The application CANNOT be resized to 1024x700 due to hardcoded minimum size
- Small window acceptance criteria (1024x700) is physically impossible with current code
- Users with smaller displays (e.g., 1366x768 laptops) cannot use full vertical space

**Root Cause**:
```python
self.setMinimumSize(1100, 750)  # Line 67
```
This hard minimum blocks the 1024x700 target specified in the hardening plan.

---

## Layout Constraints Analysis

### Fixed-Width Elements
These elements have inflexible sizing that may cause issues at smaller widths:

1. **Left Panel Width** (`app.py:161-162`)
   - `panel.setMinimumWidth(380)`
   - `panel.setMaximumWidth(480)`
   - Result: Left panel consumes 380-480px minimum

2. **Browse Buttons** (`app.py:220, 364, 378`)
   - `btn_browse.setFixedWidth(64)`
   - Multiple instances; non-responsive

3. **Pexels Quality Combo** (`app.py:316`)
   - `self._pexels_quality_combo.setFixedWidth(180)`
   - Fixed width may not adapt to narrow panels

4. **Clear Log Button** (`app.py:452`)
   - `btn_clear_log.setFixedWidth(80)`

5. **Progress Bar Height** (`app.py:427`)
   - `self._progress_bar.setFixedHeight(8)`
   - Not a width concern but inflexible

### Potential Compression Issues
At 1024px width:
- Left panel: 380-480px (37-47% of screen width)
- Remaining space for right panel: 544-644px
- With 1px splitter handle, this leaves minimal space for log/result content

At 1100px width (enforced minimum):
- Left panel: 380-480px (35-44% of screen width)
- Remaining space: 620-720px

**Risk**: Text wrapping, horizontal scroll, or clipped content in right panel at small widths

---

## Header Fixed Height
**Location**: `app.py:108`  
**Code**: `header.setFixedHeight(72)`

**Concern**: Fixed 72px header reduces vertical space available for content at small window heights (700-750px)

---

## Summary of Baseline Defects

| Issue ID | Severity | Description | Location |
|----------|----------|-------------|----------|
| BG-001 | **CRITICAL** | Cannot achieve 1024x700 target due to 1100x750 minimum | `app.py:67` |
| BG-002 | High | Left panel fixed width (380-480px) may compress right panel at small sizes | `app.py:161-162` |
| BG-003 | Medium | Multiple fixed-width UI elements prevent responsive behavior | `app.py:220, 316, 364, 378, 452` |
| BG-004 | Low | Fixed header height (72px) reduces content area at small window heights | `app.py:108` |

---

## Evidence Files
- `baseline-1200x820.png` - Standard size screenshot (achieved)
- `baseline-1024x700.png` - Small size screenshot (FAILED: enforced to 1100x750)
- `baseline-1200x820-size.txt` - Size verification (actual: 1200x820 ✓)
- `baseline-1024x700-size.txt` - Size verification (actual: 1100x750 ✗)

---

## Next Steps (For Implementation Tasks)
1. **T2-T4**: Remove or reduce `setMinimumSize()` constraint to allow 1024x700
2. **T5-T7**: Convert fixed widths to responsive layouts (minimum widths or flexible sizing)
3. **T8-T9**: Test content clipping, text wrapping, and scrollbar behavior at 1024x700
4. **T10**: Re-capture evidence at true 1024x700 to verify fixes
5. **T12**: Visual comparison of before/after screenshots

---

## Test Environment
- Platform: Linux
- PyQt5 version: (system default)
- Display: (automated capture, no physical display constraints)
- Capture method: `window.resize(W, H)` + `window.grab().save()`

---

## Deterministic Reproduction
Run the capture script:
```bash
python3 .sisyphus/evidence/gui-page-review-hardening/task-1/capture_baseline.py
```

Expected outcome:
- ✓ 1200x820 capture succeeds with exact size
- ✗ 1024x700 capture FAILS (enforced to 1100x750)
