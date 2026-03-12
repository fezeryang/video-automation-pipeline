# GUI Page Review Hardening (Small Window + Contrast)

## TL;DR

> **Quick Summary**: Harden the PyQt5 GUI usability in `src/gui/app.py` for small-window behavior and dark-theme readability by removing rigid sizing pressure and fixing low-contrast text tokens, then lock it with executable QA evidence.
>
> **Deliverables**:
> - Responsive behavior at `1024x700` without critical action buttons becoming unusable
> - Improved dark-theme contrast for secondary/muted text paths
> - Regression evidence bundle for layout + color + core GUI interactions
>
> **Estimated Effort**: Medium
> **Parallel Execution**: YES - 3 implementation waves + final verification wave
> **Critical Path**: T1 -> T5 -> T7 -> T10 -> F1-F4

---

## Context

### Original Request
Review GUI page problems and fix major usability defects: compressed function buttons in smaller windows, dark color combinations causing unreadable text, and adjacent quality issues.

### Interview Summary
**Key Discussions**:
- Scope is GUI hardening/refactor, not backend/business logic work.
- User approved default scope: start with primary GUI path first.
- Small-window target confirmed as `1024x700`.
- Test strategy confirmed: **tests-after** + mandatory agent-executed QA scenarios.

**Research Findings**:
- Primary UI path: `src/gui/app.py`; secondary variant exists: `gui_app.py` (diverges).
- Theme tokens/styles centralized in `src/gui/styles.py`.
- Rigid layout pressure points found in active UI code:
  - `setMinimumSize(1100, 750)` in main window.
  - Left panel min/max lock (`setMinimumWidth(380)`, `setMaximumWidth(480)`).
  - Multiple fixed-width controls (`setFixedWidth(64|80|180)`).
  - Fixed-height widgets (`header`, `progress bar`, diff preview).
- Contrast risk tokens: `text_secondary` (`#8b949e`) and `text_muted` (`#484f58`) on dark backgrounds.
- Test infra: pytest exists generally; GUI automation is thin (`test_gui.py` smoke + screenshot style flow), no CI workflow found.

### Metis Review
**Identified Gaps (resolved in this plan)**:
- Added explicit scope lock to `src/gui/app.py`, `src/gui/styles.py`, and targeted GUI tests only.
- Added guardrails against feature creep (no new functionality/theme modes/backend changes).
- Added executable acceptance for button bounds, resize behavior, and contrast ratio checks.
- Added explicit handling for duplicate GUI entrypoint risk (`gui_app.py`) via audit task.

---

## Work Objectives

### Core Objective
Deliver a stable and readable GUI experience at `1024x700` in the primary app path by hardening layout responsiveness and dark-theme contrast without changing feature behavior.

### Concrete Deliverables
- Targeted layout hardening changes in `src/gui/app.py`
- Token/style contrast hardening in `src/gui/styles.py`
- GUI verification helpers/tests under `test_gui.py` and/or `tests/` GUI-focused files
- Evidence package under `.sisyphus/evidence/gui-page-review-hardening/`

### Definition of Done
- [ ] GUI launches successfully from primary entrypoint.
- [ ] At `1024x700`, core action buttons remain visible, readable, and clickable.
- [ ] Low-contrast text issues are resolved in known secondary/muted label surfaces.
- [ ] No regression in core start/stop/incremental workflow trigger paths.

### Must Have
- Scope-limited fixes in active GUI path (`src/gui/app.py` + `src/gui/styles.py`).
- Deterministic before/after evidence at required window size.
- Agent-executed QA scenarios for each task with artifact paths.

### Must NOT Have (Guardrails)
- No backend/pipeline business-logic changes outside GUI modules.
- No feature expansion (no new workflow controls, no new theme systems).
- No broad cross-project refactor; only defect-targeted GUI hardening.
- No manual-only acceptance; all checks must be command/tool executable.

---

## Verification Strategy (MANDATORY)

> **ZERO HUMAN INTERVENTION** — all verification must be agent-executed.

### Test Decision
- **Infrastructure exists**: YES (pytest present)
- **Automated tests**: YES (tests-after)
- **Framework**: pytest + PyQt GUI smoke/screenshot assertions
- **Agent-Executed QA**: ALWAYS

### QA Policy
Evidence root: `.sisyphus/evidence/gui-page-review-hardening/`

- **GUI behavior checks**: Bash + `python3 test_gui.py` style scripted launch + screenshot capture
- **Layout assertions**: Python assertions against widget geometry/minimum sizes at `1024x700`
- **Contrast checks**: Python script/test computes WCAG-like contrast ratio from style tokens
- **Regression checks**: Existing GUI smoke flow plus targeted pytest runs

---

## Execution Strategy

### Parallel Execution Waves

Wave 1 (Start Immediately - baseline + scope lock + diagnostics):
- T1 Baseline capture: current GUI at 1200x820 and 1024x700 [quick]
- T2 Active-entry audit: `src/gui/app.py` vs `gui_app.py` usage boundary [unspecified-low]
- T3 Layout rigidity inventory (fixed widths/heights/min/max constraints) [deep]
- T4 Contrast token inventory and usage map [quick]
- T5 GUI QA harness prep (evidence dirs + deterministic capture script/test wiring) [quick]

Wave 2 (After Wave 1 - focused implementation, max parallel):
- T6 Layout hardening patch in `src/gui/app.py` for small-window usability [unspecified-high] (depends: T3)
- T7 Contrast hardening patch in `src/gui/styles.py` [quick] (depends: T4)
- T8 Targeted GUI test additions for geometry + interaction assertions [deep] (depends: T5, T6)
- T9 Contrast ratio test/check additions [deep] (depends: T5, T7)
- T10 End-to-end GUI smoke replay with updated layout/style [unspecified-high] (depends: T6, T7)

Wave 3 (After Wave 2 - regression lock + acceptance package):
- T11 Regression pass: existing tests + GUI-focused suites [quick] (depends: T8, T9, T10)
- T12 Evidence index and requirement matrix publication [writing] (depends: T1, T10, T11)
- T13 Non-regression spot-check on unaffected UI controls [unspecified-high] (depends: T10)

Wave FINAL (After ALL tasks - independent review, 4 parallel):
- F1 Plan compliance audit [oracle]
- F2 Code quality and test integrity review [unspecified-high]
- F3 Full QA scenario replay and evidence verification [unspecified-high]
- F4 Scope fidelity and contamination audit [deep]

Critical Path: T1 -> T5 -> T6 -> T10 -> T11 -> F1/F2/F3/F4
Parallel Speedup: ~60% vs strict sequential execution
Max Concurrent: 5 (Wave 1 & Wave 2)

### Dependency Matrix (Full)
- **T1**: Blocked By None -> Blocks T12
- **T2**: Blocked By None -> Blocks F4
- **T3**: Blocked By None -> Blocks T6
- **T4**: Blocked By None -> Blocks T7
- **T5**: Blocked By None -> Blocks T8, T9
- **T6**: Blocked By T3 -> Blocks T8, T10
- **T7**: Blocked By T4 -> Blocks T9, T10
- **T8**: Blocked By T5, T6 -> Blocks T11
- **T9**: Blocked By T5, T7 -> Blocks T11
- **T10**: Blocked By T6, T7 -> Blocks T11, T12, T13
- **T11**: Blocked By T8, T9, T10 -> Blocks T12, F2
- **T12**: Blocked By T1, T10, T11 -> Blocks F1, F3, F4
- **T13**: Blocked By T10 -> Blocks F2, F4
- **F1**: Blocked By T12 -> Blocks completion
- **F2**: Blocked By T11, T13 -> Blocks completion
- **F3**: Blocked By T12 -> Blocks completion
- **F4**: Blocked By T2, T12, T13 -> Blocks completion

### Agent Dispatch Summary
- **Wave 1 (5 tasks)**: T1 quick, T2 unspecified-low, T3 deep, T4 quick, T5 quick
- **Wave 2 (5 tasks)**: T6 unspecified-high, T7 quick, T8 deep, T9 deep, T10 unspecified-high
- **Wave 3 (3 tasks)**: T11 quick, T12 writing, T13 unspecified-high
- **FINAL (4 tasks)**: F1 oracle, F2 unspecified-high, F3 unspecified-high, F4 deep

---

## TODOs

- [x] 1. Capture baseline GUI evidence at standard and small window sizes

  **What to do**:
  - Run current GUI launch and capture deterministic screenshots at `1200x820` and `1024x700`.
  - Record visible failures: compressed buttons, clipped text, low-contrast labels.
  - Store artifacts in task-specific evidence directory.

  **Must NOT do**:
  - Do not modify source code in this baseline task.

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: deterministic execution + artifact capture.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `playwright`: desktop PyQt app, not browser UI.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with T2, T3, T4, T5)
  - **Blocks**: T12
  - **Blocked By**: None

  **References**:
  - `src/gui/app.py:67` - current minimum size constraint.
  - `test_gui.py:14` - existing GUI launch automation entry for scripted capture.

  **Acceptance Criteria**:
  - [ ] Baseline screenshots exist for both target sizes.
  - [ ] Baseline issue log references concrete widget failures.

  **QA Scenarios**:
  ```
  Scenario: Baseline capture happy path
    Tool: Bash
    Preconditions: GUI dependencies installed
    Steps:
      1. Run scripted GUI launch/capture command for 1200x820 and 1024x700.
      2. Save screenshots and stdout/stderr.
      3. Save issue summary markdown with observed defects.
    Expected Result: both screenshots and logs are produced.
    Failure Indicators: missing image, crashed app, missing summary.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-1-happy.log

  Scenario: Capture failure branch
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. On launch failure, capture traceback and environment details.
      2. Store failure report for triage.
    Expected Result: failure is diagnosable from saved report.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-1-error.log
  ```

  **Commit**: NO

- [x] 2. Audit active GUI entrypoint boundary and lock implementation scope

  **What to do**:
  - Determine runtime primary path and relationship between `src/gui/app.py` and `gui_app.py`.
  - Produce explicit in-scope/out-of-scope file matrix for this hardening pass.
  - Lock patch scope to active path unless blocker demands mirrored change.

  **Must NOT do**:
  - Do not apply implementation changes in this audit task.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-low`
    - Reason: codebase boundary analysis and scope control.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `git-master`: not required for initial scope matrix creation.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with T1, T3, T4, T5)
  - **Blocks**: F4
  - **Blocked By**: None

  **References**:
  - `src/gui/app.py` - primary scoped target.
  - `gui_app.py` - secondary variant requiring explicit boundary decision.

  **Acceptance Criteria**:
  - [ ] Scope matrix documents active path and handling strategy for duplicate variant.
  - [ ] No ambiguity remains about which file gets implementation edits.

  **QA Scenarios**:
  ```
  Scenario: Scope matrix generation
    Tool: Bash
    Preconditions: repository readable
    Steps:
      1. Compare GUI entry files and record key differences.
      2. Document active target and deferred target explicitly.
      3. Save matrix file in evidence directory.
    Expected Result: single active implementation scope is documented.
    Failure Indicators: unresolved ambiguity on target file.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-2-happy.md

  Scenario: Ambiguity detection
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Check matrix for conflicting statements.
      2. Emit error report if scope is not uniquely defined.
    Expected Result: no conflicts in scope matrix.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-2-error.md
  ```

  **Commit**: NO

- [x] 3. Build a full layout rigidity inventory for small-window failures

  **What to do**:
  - Enumerate all fixed-width/fixed-height/min-max constraints affecting primary controls.
  - Map each rigidity point to observed compression symptom at `1024x700`.
  - Prioritize constraints for surgical remediation order.

  **Must NOT do**:
  - Do not refactor widgets unrelated to reported defects.

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: structural mapping from layout code to runtime breakpoints.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `writing`: output is technical inventory and prioritization.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with T1, T2, T4, T5)
  - **Blocks**: T6
  - **Blocked By**: None

  **References**:
  - `src/gui/app.py:67` - hard minimum window size.
  - `src/gui/app.py:161` - left panel width floor.
  - `src/gui/app.py:220` - fixed browse button width.
  - `src/gui/app.py:316` - fixed combo width in asset settings.

  **Acceptance Criteria**:
  - [ ] Inventory lists each rigid constraint with impact score.
  - [ ] Prioritized patch sequence is documented for T6.

  **QA Scenarios**:
  ```
  Scenario: Rigidity inventory completeness
    Tool: Bash
    Preconditions: source files accessible
    Steps:
      1. Extract all size/geometry constraints from primary GUI module.
      2. Link each to affected controls and failure mode.
      3. Save prioritized table.
    Expected Result: complete, actionable inventory exists.
    Failure Indicators: constraints present in code but absent in table.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-3-happy.md

  Scenario: Missing-constraint detection
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Re-scan for fixed size patterns.
      2. Diff with inventory entries.
    Expected Result: zero unmatched constraints.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-3-error.md
  ```

  **Commit**: NO

- [x] 4. Build contrast token inventory and low-visibility hotspot map

  **What to do**:
  - Inventory text/background color token pairs used in labels/buttons/status areas.
  - Identify low-contrast hotspots driven by `text_secondary` and `text_muted`.
  - Define target token adjustments with minimal visual drift.

  **Must NOT do**:
  - Do not redesign theme; only targeted readability correction.

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: token mapping + focused threshold plan.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `visual-engineering`: no style redesign, only defect hardening.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with T1, T2, T3, T5)
  - **Blocks**: T7
  - **Blocked By**: None

  **References**:
  - `src/gui/styles.py:12` - `text_secondary` token.
  - `src/gui/styles.py:13` - `text_muted` token.
  - `src/gui/app.py:423` - progress label uses secondary text.

  **Acceptance Criteria**:
  - [ ] Contrast hotspot map identifies all known unreadable surfaces.
  - [ ] Proposed token deltas are bounded and traceable.

  **QA Scenarios**:
  ```
  Scenario: Token hotspot map generation
    Tool: Bash
    Preconditions: style and app files readable
    Steps:
      1. Parse style token values and usage points.
      2. Compute baseline contrast ratios for text/background pairs.
      3. Save hotspot map with failing pairs.
    Expected Result: failing contrast pairs are explicitly listed.
    Failure Indicators: unreadable areas reported but not mapped.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-4-happy.md

  Scenario: Threshold validation failure branch
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Flag any pair below target threshold.
      2. Emit machine-readable failure list.
    Expected Result: all failing pairs captured for T7 remediation.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-4-error.md
  ```

  **Commit**: NO

- [x] 5. Prepare deterministic GUI QA harness and evidence scaffolding

  **What to do**:
  - Create stable evidence directory structure for all GUI hardening tasks.
  - Add reusable capture/assert scripts for launch, resize, screenshot, and widget geometry dump.
  - Ensure reruns overwrite safely and remain deterministic.

  **Must NOT do**:
  - Do not modify production GUI behavior in this setup task.

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: test harness and reproducible command setup.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `deep`: not needed for infrastructure scaffolding.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with T1, T2, T3, T4)
  - **Blocks**: T8, T9
  - **Blocked By**: None

  **References**:
  - `test_gui.py` - existing scripted GUI flow to extend for deterministic capture.
  - `.sisyphus/evidence/` - evidence root convention.

  **Acceptance Criteria**:
  - [ ] Harness commands run repeatedly without path edits.
  - [ ] Evidence tree for T1-T13 exists and is writable.

  **QA Scenarios**:
  ```
  Scenario: Harness bootstrap pass
    Tool: Bash
    Preconditions: repository writable
    Steps:
      1. Initialize task evidence directories.
      2. Run harness dry-run commands.
      3. Save bootstrap report.
    Expected Result: all harness commands execute and emit expected files.
    Failure Indicators: missing directories or command failures.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-5-happy.log

  Scenario: Harness idempotency check
    Tool: Bash
    Preconditions: harness initialized
    Steps:
      1. Re-run bootstrap and dry-run commands.
      2. Verify no duplicated/conflicting artifact layout.
    Expected Result: idempotent rerun success.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-5-error.log
  ```

  **Commit**: NO

- [x] 6. Apply small-window layout hardening patch in primary GUI module

  **What to do**:
  - Adjust rigid size constraints in `src/gui/app.py` to support `1024x700` usability.
  - Replace unnecessary fixed sizes with adaptive sizing policies where safe.
  - Ensure critical action controls maintain readable minimum geometry.

  **Must NOT do**:
  - No feature behavior changes, only layout usability hardening.
  - No edits outside approved GUI scope.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: sensitive UI behavior patch with regression risk.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `ultrabrain`: no complex algorithmic redesign required.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (Wave 2)
  - **Blocks**: T8, T10
  - **Blocked By**: T3

  **References**:
  - `src/gui/app.py:67` - window minimum size currently too strict.
  - `src/gui/app.py:161` - left panel min/max width constraints.
  - `src/gui/app.py:220` - fixed browse button width.
  - `src/gui/app.py:316` - fixed quality combo width.

  **Acceptance Criteria**:
  - [ ] At `1024x700`, key controls no longer collapse into unreadable states.
  - [ ] Layout remains stable on resize up/down cycles.

  **QA Scenarios**:
  ```
  Scenario: 1024x700 layout pass
    Tool: Bash
    Preconditions: T3 inventory complete
    Steps:
      1. Launch GUI with forced 1024x700 geometry.
      2. Capture widget geometry for main controls.
      3. Assert target controls meet minimum width/height bounds.
    Expected Result: critical buttons are visible, readable, and non-overlapping.
    Failure Indicators: truncated labels, zero-width controls, overlap.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-6-happy.log

  Scenario: Resize stress check
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Script resize sequence 1024x700 -> 1200x820 -> 1024x700.
      2. Capture post-resize geometry snapshots.
    Expected Result: no broken layout after repeated resize cycle.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-6-error.log
  ```

  **Commit**: YES
  - Message: `fix(gui): harden small-window layout constraints in primary app`
  - Files: `src/gui/app.py`
  - Pre-commit: `python3 test_gui.py`

- [x] 7. Apply dark-theme contrast hardening in style tokens

  **What to do**:
  - Update low-visibility token values in `src/gui/styles.py` to meet readability goals.
  - Keep overall visual direction intact while improving legibility.
  - Validate affected selectors remain coherent after token changes.

  **Must NOT do**:
  - Do not introduce new theme mode or broad palette redesign.

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: targeted token adjustments in one style module.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `visual-engineering`: not needed for constrained contrast correction.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (Wave 2)
  - **Blocks**: T9, T10
  - **Blocked By**: T4

  **References**:
  - `src/gui/styles.py:12` - secondary text token.
  - `src/gui/styles.py:13` - muted text token.
  - `src/gui/styles.py:229` - status bar uses secondary text.

  **Acceptance Criteria**:
  - [ ] Known low-contrast text surfaces become readable on dark backgrounds.
  - [ ] No loss of semantic color intent for warning/error/success cues.

  **QA Scenarios**:
  ```
  Scenario: Contrast token update pass
    Tool: Bash
    Preconditions: T4 hotspot map complete
    Steps:
      1. Apply token-only style adjustments.
      2. Render GUI and capture affected surfaces.
      3. Run contrast ratio checker script for mapped pairs.
    Expected Result: mapped pairs meet target threshold.
    Failure Indicators: any mapped pair remains below threshold.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-7-happy.log

  Scenario: Token regression check
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Validate accent/success/error token values remain unchanged unless explicitly planned.
      2. Save diff constraint report.
    Expected Result: only approved tokens changed.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-7-error.log
  ```

  **Commit**: YES
  - Message: `fix(gui): improve dark theme readability for secondary text`
  - Files: `src/gui/styles.py`
  - Pre-commit: `python3 test_gui.py`

- [x] 8. Add GUI geometry and interaction regression tests

  **What to do**:
  - Add/extend GUI tests to assert widget geometry constraints at target window size.
  - Verify critical actions remain enabled/clickable under small window conditions.
  - Store deterministic test outputs for reuse in final verification.

  **Must NOT do**:
  - Do not add unrelated coverage outside GUI layout/interaction risk area.

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: robust GUI assertion design and flake-resistant checks.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `quick`: insufficient for robust assertion and stability design.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (parallel-capable with T9 after T6/T7)
  - **Blocks**: T11
  - **Blocked By**: T5, T6

  **References**:
  - `test_gui.py:14` - baseline GUI smoke flow.
  - `src/gui/app.py:324` - primary start button target.
  - `src/gui/app.py:405` - incremental start button target.

  **Acceptance Criteria**:
  - [ ] New tests fail on pre-fix layout assumptions and pass on fixed layout.
  - [ ] Critical control geometry assertions execute deterministically.

  **QA Scenarios**:
  ```
  Scenario: Geometry regression test pass
    Tool: Bash
    Preconditions: T6 patch applied
    Steps:
      1. Run GUI geometry regression tests.
      2. Capture assertion report and control bounds dump.
    Expected Result: all geometry assertions pass at 1024x700.
    Failure Indicators: any control below minimum readable bounds.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-8-happy.log

  Scenario: Interaction failure branch
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Trigger interaction checks for start/stop/open controls.
      2. Capture failing widget state if any control becomes unusable.
    Expected Result: no critical interaction failure.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-8-error.log
  ```

  **Commit**: YES
  - Message: `test(gui): add 1024x700 geometry and interaction guards`
  - Files: `test_gui.py`, `tests/*gui*`
  - Pre-commit: `pytest -q`

- [x] 9. Add contrast ratio verification checks for style token pairs

  **What to do**:
  - Implement script/test that computes contrast ratios for mapped text/background pairs.
  - Enforce threshold for secondary/muted text use cases in dark theme surfaces.
  - Archive machine-readable pass/fail outputs.

  **Must NOT do**:
  - Do not broaden into full accessibility overhaul beyond mapped defects.

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: numeric contrast validation and robust threshold assertions.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `writing`: this task is executable verification logic.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (parallel-capable with T8 after T6/T7)
  - **Blocks**: T11
  - **Blocked By**: T5, T7

  **References**:
  - `src/gui/styles.py:1` - full color token dictionary.
  - `src/gui/styles.py:20` - stylesheet usage context.

  **Acceptance Criteria**:
  - [ ] Ratio check outputs PASS for required token pairs.
  - [ ] Failure output pinpoints exact pair and ratio when threshold not met.

  **QA Scenarios**:
  ```
  Scenario: Contrast check happy path
    Tool: Bash
    Preconditions: T7 style patch applied
    Steps:
      1. Run contrast checker for mapped pairs.
      2. Save results as machine-readable report.
      3. Assert all required pairs pass threshold.
    Expected Result: no failing pair in required set.
    Failure Indicators: fail rows exist in report.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-9-happy.log

  Scenario: Threshold fail branch
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Capture checker output when any pair is below threshold.
      2. Save pair name, colors, and numeric ratio.
    Expected Result: failure output is triage-ready.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-9-error.log
  ```

  **Commit**: YES
  - Message: `test(gui): enforce dark-theme contrast thresholds`
  - Files: `tests/*gui*`, `scripts/*contrast*`
  - Pre-commit: `pytest -q`

- [x] 10. Run integrated GUI smoke replay on patched layout and styles

  **What to do**:
  - Execute end-to-end GUI smoke flow using patched layout/style.
  - Verify startup, tab switching, key button availability, and baseline interactions.
  - Produce before/after screenshot comparison at required sizes.

  **Must NOT do**:
  - Do not use manual-only visual checks without captured artifacts.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: integration-level replay with multiple assertions.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `playwright`: not applicable to PyQt desktop app.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (Wave 2 tail)
  - **Blocks**: T11, T12, T13
  - **Blocked By**: T6, T7

  **References**:
  - `test_gui.py:90` - scripted start-build trigger path.
  - `src/gui/app.py:338` - incremental tab construction path.
  - `src/gui/app.py:413` - right panel controls to verify.

  **Acceptance Criteria**:
  - [ ] Smoke replay completes without GUI crash/hang.
  - [ ] Core controls remain visible and actionable in required view states.

  **QA Scenarios**:
  ```
  Scenario: Patched GUI smoke pass
    Tool: Bash
    Preconditions: T6 and T7 complete
    Steps:
      1. Run scripted GUI smoke test.
      2. Capture screenshots at 1200x820 and 1024x700.
      3. Save interaction log and exit status.
    Expected Result: smoke flow succeeds and required artifacts exist.
    Failure Indicators: crash, frozen UI, missing screenshots.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-10-happy.log

  Scenario: Crash/freeze triage branch
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. On timeout/error, collect traceback and last interaction step.
      2. Save triage bundle.
    Expected Result: failure location and repro step are explicit.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-10-error.log
  ```

  **Commit**: NO

- [x] 11. Execute regression test wave and lock non-breakage guarantees

  **What to do**:
  - Run GUI-focused tests and broader relevant pytest suite.
  - Ensure layout/contrast fixes do not regress existing GUI behavior.
  - Aggregate pass/fail logs for final sign-off.

  **Must NOT do**:
  - Do not ignore flaky/failing tests; failures must be triaged or fixed.

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: command-driven regression execution.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `deep`: not required for pure run-and-verify pass.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (Wave 3)
  - **Blocks**: T12, F2
  - **Blocked By**: T8, T9, T10

  **References**:
  - `test_gui.py` - GUI smoke/regression route.
  - `tests/` - broader regression surface.

  **Acceptance Criteria**:
  - [ ] Planned regression suites pass.
  - [ ] Failure triage report is empty or fully resolved.

  **QA Scenarios**:
  ```
  Scenario: Regression wave pass
    Tool: Bash
    Preconditions: T8/T9/T10 complete
    Steps:
      1. Run GUI-focused tests.
      2. Run broader pytest regression command.
      3. Save consolidated report with timings.
    Expected Result: all required suites pass.
    Failure Indicators: unresolved failing tests.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-11-happy.log

  Scenario: Failure triage branch
    Tool: Bash
    Preconditions: test failure occurs
    Steps:
      1. Re-run failed tests with verbose output.
      2. Save stack traces and impacted modules.
    Expected Result: failure report is actionable and complete.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-11-error.log
  ```

  **Commit**: NO

#NY|- [x] 12. Publish acceptance matrix and evidence index

  **What to do**:
  - Compile all requirement-to-evidence mappings into a single report.
  - Link each Must Have/Must NOT Have to concrete artifacts.
  - Include before/after comparison summary and unresolved-risk statement (if any).

  **Must NOT do**:
  - Do not include ambiguous claims without artifact references.

  **Recommended Agent Profile**:
  - **Category**: `writing`
    - Reason: traceability-focused technical reporting.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `quick`: insufficient for full traceability narrative.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (Wave 3)
  - **Blocks**: F1, F3, F4
  - **Blocked By**: T1, T10, T11

  **References**:
  - `.sisyphus/evidence/gui-page-review-hardening/` - evidence source root.
  - `.sisyphus/plans/gui-page-review-hardening.md` - requirement baseline.

  **Acceptance Criteria**:
  - [ ] Matrix covers all must-have/guardrail requirements.
  - [ ] Every matrix link resolves to an existing artifact.

  **QA Scenarios**:
  ```
  Scenario: Matrix completeness pass
    Tool: Bash
    Preconditions: all prior task evidence exists
    Steps:
      1. Generate acceptance matrix from requirement list.
      2. Validate each evidence link path exists.
      3. Save validation output.
    Expected Result: 100% rows have valid evidence links.
    Failure Indicators: missing evidence or orphan requirement row.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-12-happy.md

  Scenario: Broken-link detection
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Run link checker over matrix.
      2. Save missing-path list.
    Expected Result: zero broken paths.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-12-error.md
  ```

  **Commit**: YES
  - Message: `docs(qa): publish gui hardening acceptance matrix`
  - Files: `.sisyphus/evidence/gui-page-review-hardening/*`
  - Pre-commit: `pytest -q`

- [x] 13. Execute non-regression spot-check on unaffected UI controls

  **What to do**:
  - Verify unaffected controls (status bar, progress bar, tab headers, result buttons) remain sane.
  - Confirm no visual/function regression introduced by layout/contrast hardening.
  - Save concise compatibility summary.

  **Must NOT do**:
  - Do not expand into unrelated feature QA.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: focused integration sanity verification.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `deep`: unnecessary for bounded spot-check scope.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3 (parallel-capable with T12 after T10)
  - **Blocks**: F2, F4
  - **Blocked By**: T10

  **References**:
  - `src/gui/app.py:493` - status bar behavior path.
  - `src/gui/styles.py:229` - status bar style contract.
  - `src/gui/app.py:468` - output result button row.

  **Acceptance Criteria**:
  - [ ] Unaffected controls preserve expected behavior and readability.
  - [ ] No new clipping/overlap introduced outside targeted defect areas.

  **QA Scenarios**:
  ```
  Scenario: Non-regression sanity pass
    Tool: Bash
    Preconditions: T10 complete
    Steps:
      1. Launch patched GUI and inspect predefined unaffected controls via script.
      2. Capture screenshots and geometry summary.
      3. Save compatibility report.
    Expected Result: unaffected control set remains stable.
    Failure Indicators: new clipping, hidden text, or disabled critical control unexpectedly.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-13-happy.log

  Scenario: Unexpected side-effect detection
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Compare control state snapshot against baseline.
      2. Save any mismatch as regression candidate.
    Expected Result: no unexplained mismatches.
    Evidence: .sisyphus/evidence/gui-page-review-hardening/task-13-error.log
  ```

  **Commit**: NO

---

## Final Verification Wave (MANDATORY)

- [ ] F1. **Plan Compliance Audit** - `oracle`
  Validate every Must Have/Must NOT Have against code, test outputs, and evidence files.
  Output: `Must Have [N/N] | Must NOT Have [N/N] | VERDICT`

- [ ] F2. **Code Quality Review** - `unspecified-high`
  Run lint/type/tests applicable to Python GUI modules and inspect touched files for scope creep.
  Output: `Checks [PASS/FAIL] | Scope [CLEAN/ISSUES] | VERDICT`

- [ ] F3. **Real QA Replay** - `unspecified-high`
  Re-run every task QA scenario and verify evidence existence/integrity under evidence root.
  Output: `Scenarios [N/N] | Evidence [N/N] | VERDICT`

- [ ] F4. **Scope Fidelity Check** - `deep`
  Ensure only planned GUI files changed; detect contamination in unrelated modules.
  Output: `Tasks [N/N compliant] | Contamination [CLEAN/ISSUES] | VERDICT`

---

## Commit Strategy

- **C1**: `fix(gui): harden small-window layout constraints`
- **C2**: `fix(gui): improve dark-theme contrast for secondary text`
- **C3**: `test(gui): add geometry and contrast regression checks`
- **C4**: `docs(qa): add gui hardening evidence matrix`

---

## Success Criteria

### Verification Commands
```bash
python3 test_gui.py
pytest -q
```

### Final Checklist
- [ ] 1024x700 usability target passes (buttons readable and actionable)
- [ ] Contrast checks pass for updated text/background pairs
- [ ] GUI smoke/regression checks pass
- [ ] Final verification wave approvals all PASS
