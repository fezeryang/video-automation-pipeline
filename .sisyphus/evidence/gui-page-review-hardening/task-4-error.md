# Task 4 Error Branch: Threshold Validation Failure

**Date**: 2026-03-12  
**Threshold**: 3.0:1 (WCAG AA Large Text)  
**Status**: FAILURE DETECTED

---

## Machine-Readable Failure List

```
THRESHOLD_FAILURE
Total Pairs Tested: 6
Failing Pairs: 3
Threshold: 3.0:1
```

### Failing Pairs

| Foreground Token | Background Token | Foreground Hex | Background Hex | Measured Ratio | Threshold | Delta    |
|------------------|------------------|----------------|----------------|----------------|-----------|----------|
| `text_muted`     | `bg_dark`        | `#484f58`      | `#0d1117`      | 2.28:1         | 3.0:1     | -0.72:1  |
| `text_muted`     | `bg_card`        | `#484f58`      | `#161b22`      | 2.09:1         | 3.0:1     | -0.91:1  |
| `text_muted`     | `bg_input`       | `#484f58`      | `#21262d`      | 1.84:1         | 3.0:1     | -1.16:1  |

---

## Root Cause

**Token**: `text_muted` (#484f58)  
**Location**: `src/gui/styles.py:13`  
**Problem**: Insufficient lightness value causes all pairings with dark backgrounds to fail WCAG AA threshold

---

## Remediation Targets

### Candidate Replacement Values

| Background    | Minimum Required Hex | Computed Ratio | Strategy                        |
|---------------|----------------------|----------------|---------------------------------|
| `bg_dark`     | `#58616c`            | 3.00:1         | Lightness boost +15%            |
| `bg_card`     | `#5d6772`            | 3.00:1         | Lightness boost +18%            |
| `bg_input`    | `#66707c`            | 3.00:1         | Lightness boost +22% (worst-case) |

**Unified Recommendation**: Use `#66707c` as single replacement value to satisfy all three failing pairs.

---

## Failure Impact Map

### Affected UI Elements

1. **Disabled Button Text** (`styles.py:65`)
   - Current: Invisible on dark input backgrounds (1.84:1)
   - Severity: CRITICAL
   - User Experience: Cannot distinguish disabled from broken UI

2. **Scrollbar Hover State** (`styles.py:145`)
   - Current: Barely visible hover feedback (2.28:1)
   - Severity: HIGH
   - User Experience: Poor interactive affordance

3. **Muted Labels on Cards** (`styles.py:38`)
   - Current: Hard to read in panel contexts (2.09:1)
   - Severity: MEDIUM
   - User Experience: Reduced information clarity

---

## T7 Patching Requirements

### Mandatory Change
**File**: `src/gui/styles.py`  
**Line**: 13  
**Change Type**: Token value update

**Before**:
```python
"text_muted":   "#484f58",
```

**After**:
```python
"text_muted":   "#66707c",
```

### Post-Patch Validation
Must re-run contrast checker and confirm all 6 pairs pass 3.0:1 threshold.

**Expected Pass Criteria**:
```
text_muted on bg_dark:   ≥ 3.00:1 ✅
text_muted on bg_card:   ≥ 3.00:1 ✅
text_muted on bg_input:  ≥ 3.00:1 ✅
```

---

## Automated Threshold Check Output

```
THRESHOLD_FAILURE
Threshold: 3.0:1 (WCAG AA Large Text)
Total pairs tested: 6
Failing pairs: 3

text_muted on bg_dark: 2.28:1 < 3.0:1
  Current: #484f58  Suggested: #58616c
text_muted on bg_card: 2.09:1 < 3.0:1
  Current: #484f58  Suggested: #5d6772
text_muted on bg_input: 1.84:1 < 3.0:1
  Current: #484f58  Suggested: #66707c
```

**Command Used**:
```bash
cat .sisyphus/evidence/gui-page-review-hardening/task-4/contrast-threshold-check.txt
```

---

## References

- Task 1 Baseline: `.sisyphus/evidence/gui-page-review-hardening/task-1/baseline-issues-summary.md`
- Happy Path Report: `.sisyphus/evidence/gui-page-review-hardening/task-4-happy.md`
- WCAG 2.1 AA Guidance: Minimum 3:1 for large text, 4.5:1 for normal text
