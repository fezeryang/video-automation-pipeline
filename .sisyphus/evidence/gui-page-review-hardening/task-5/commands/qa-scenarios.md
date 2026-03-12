# GUI Hardening QA Scenario Commands

This document provides executable command reference for QA scenarios in tasks T6-T13.
All commands assume working directory: `/home/fezer/intern/videoauto`

---

## Task 6: Layout Hardening (After T3 completion)

### Scenario: 1024x700 layout pass
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-6-happy.log`

```bash
# Launch GUI and verify geometry at 1024x700
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  geometry \
  --width 1024 \
  --height 700 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-6/geometry-1024x700.json

# Capture screenshot
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  capture \
  --width 1024 \
  --height 700 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-6/layout-1024x700.png

# Verify minimum bounds
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  verify \
  --width 1024 \
  --height 700 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-6/verify-bounds.log \
  --min-button-width 60 \
  --min-button-height 28
```

### Scenario: Resize stress check
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-6-error.log`

```bash
# Capture at 1024x700
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  capture \
  --width 1024 \
  --height 700 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-6/resize-cycle-1.png

# Capture at 1200x820
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  capture \
  --width 1200 \
  --height 820 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-6/resize-cycle-2.png

# Capture back at 1024x700
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  capture \
  --width 1024 \
  --height 700 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-6/resize-cycle-3.png

# Compare geometry
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  geometry \
  --width 1024 \
  --height 700 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-6/resize-final-geometry.json
```

---

## Task 7: Contrast Hardening (After T4 completion)

### Scenario: Contrast token update pass
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-7-happy.log`

```bash
# Run contrast ratio checker
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/contrast_checker.py \
  --style-file src/gui/styles.py \
  --output .sisyphus/evidence/gui-page-review-hardening/task-7/contrast-ratios.json \
  --threshold 4.5

# Capture GUI with updated tokens
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  capture \
  --width 1200 \
  --height 820 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-7/after-contrast-fix.png
```

### Scenario: Token regression check
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-7-error.log`

```bash
# TODO-NOT-RUN: token_diff.py helper not created in task-5 scope
# This check will be implemented in T7 when contrast hardening patch is applied
# For now, manual git diff on src/gui/styles.py serves as token change validation

# Placeholder command (requires token_diff.py implementation):
# python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/token_diff.py \
#   --baseline .sisyphus/evidence/gui-page-review-hardening/task-4/token-inventory.json \
#   --current src/gui/styles.py \
#   --output .sisyphus/evidence/gui-page-review-hardening/task-7/token-diff-report.txt

---

## Task 8: Geometry Regression Tests (After T5, T6)

### Scenario: Geometry regression test pass
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-8-happy.log`

```bash
# Run GUI geometry tests
pytest test_gui.py::test_geometry_1024x700 -v --tb=short \
  > .sisyphus/evidence/gui-page-review-hardening/task-8/geometry-test-output.log 2>&1
```

### Scenario: Interaction failure branch
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-8-error.log`

```bash
# Run GUI interaction tests
pytest test_gui.py::test_critical_controls_clickable -v --tb=short \
  > .sisyphus/evidence/gui-page-review-hardening/task-8/interaction-test-output.log 2>&1
```

---

## Task 9: Contrast Verification (After T5, T7)

### Scenario: Contrast check happy path
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-9-happy.log`

```bash
# NOTE: Requires task-4/hotspot-pairs.json from T4 contrast inventory
# If file doesn't exist, contrast_checker will use built-in defaults

# Run contrast checker for mapped pairs
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/contrast_checker.py \
  --style-file src/gui/styles.py \
  --output .sisyphus/evidence/gui-page-review-hardening/task-9/contrast-check-report.json \
  --threshold 4.5

# Optional: use custom pairs file if T4 created it:
# --pairs-file .sisyphus/evidence/gui-page-review-hardening/task-4/hotspot-pairs.json \

### Scenario: Threshold fail branch
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-9-error.log`

```bash
# Capture failing pairs (if threshold not met)
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/contrast_checker.py \
  --style-file src/gui/styles.py \
  --output .sisyphus/evidence/gui-page-review-hardening/task-9/failing-pairs.json \
  --threshold 4.5 \
  --only-failures
```

---

## Task 10: Integrated Smoke Replay (After T6, T7)

### Scenario: Patched GUI smoke pass
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-10-happy.log`

```bash
# Run full GUI smoke test
python3 test_gui.py > .sisyphus/evidence/gui-page-review-hardening/task-10/smoke-test-output.log 2>&1

# Capture screenshots at both sizes
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  capture \
  --width 1200 \
  --height 820 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-10/smoke-1200x820.png

python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  capture \
  --width 1024 \
  --height 700 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-10/smoke-1024x700.png
```

### Scenario: Crash/freeze triage branch
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-10-error.log`

```bash
# Run smoke test with timeout and capture traceback
timeout 30 python3 test_gui.py > .sisyphus/evidence/gui-page-review-hardening/task-10/crash-triage.log 2>&1 || \
  echo "Exit code: $?" >> .sisyphus/evidence/gui-page-review-hardening/task-10/crash-triage.log
```

---

## Task 11: Regression Test Wave (After T8, T9, T10)

### Scenario: Regression wave pass
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-11-happy.log`

```bash
# Run GUI-focused tests
pytest test_gui.py -v --tb=short \
  > .sisyphus/evidence/gui-page-review-hardening/task-11/gui-tests.log 2>&1

# Run broader pytest regression
pytest tests/ -v --tb=short \
  > .sisyphus/evidence/gui-page-review-hardening/task-11/full-regression.log 2>&1
```

### Scenario: Failure triage branch
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-11-error.log`

```bash
# Re-run failed tests with verbose output
pytest test_gui.py -v --tb=long --failed-first \
  > .sisyphus/evidence/gui-page-review-hardening/task-11/failure-triage.log 2>&1
```

---

## Task 13: Non-regression Spot-check (After T10)

### Scenario: Non-regression sanity pass
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-13-happy.log`

```bash
# Capture full GUI for unaffected controls inspection
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  capture \
  --width 1200 \
  --height 820 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-13/unaffected-controls.png

# Dump full geometry
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  geometry \
  --width 1200 \
  --height 820 \
  --output .sisyphus/evidence/gui-page-review-hardening/task-13/unaffected-geometry.json
```

### Scenario: Unexpected side-effect detection
**Evidence:** `.sisyphus/evidence/gui-page-review-hardening/task-13-error.log`

```bash
# TODO-NOT-RUN: geometry_diff.py helper not created in task-5 scope
# This comparison will be implemented in T13 as part of spot-check validation
# For now, manual JSON comparison or Python script in T13 will handle diff

# Placeholder command (requires geometry_diff.py implementation):
# python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/geometry_diff.py \
#   --baseline .sisyphus/evidence/gui-page-review-hardening/task-1/baseline-1200x820-size.txt \
#   --current .sisyphus/evidence/gui-page-review-hardening/task-13/unaffected-geometry.json \
#   --output .sisyphus/evidence/gui-page-review-hardening/task-13/geometry-diff.txt

---

## Bootstrap Commands (Task 5)

### Initialize all task evidence directories
```bash
for task in {6..13}; do
  mkdir -p .sisyphus/evidence/gui-page-review-hardening/task-${task}
done
```

### Dry-run all harness commands
```bash
# Test harness help
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py --help

# Test capture command structure
python3 .sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py \
  capture --width 1024 --height 700 --output /tmp/test-harness.png || true
```

---

## Notes

- All commands are designed to run from `/home/fezer/intern/videoauto` working directory
- Evidence directory structure: `.sisyphus/evidence/gui-page-review-hardening/task-N/`
- Harness script location: `.sisyphus/evidence/gui-page-review-hardening/task-5/scripts/gui_harness.py`
- All paths are relative to project root
- Reruns are idempotent and will overwrite previous artifacts safely
