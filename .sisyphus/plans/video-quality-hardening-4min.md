# 4-Minute Video Quality Hardening and Final Acceptance

## TL;DR

> **Quick Summary**: Harden the existing rendering pipeline for `projects/yanfa_v2_4min` by eliminating subtitle duplication, subtitle overflow, and stray `n` artifacts, then prove quality through deterministic, agent-executable verification.
>
> **Deliverables**:
> - Stable full rebuild output (`final.mp4`) from target project
> - Verified fix scope centered on Step5 escaping/render chain
> - Reproducible evidence package for regression-proof acceptance
>
> **Estimated Effort**: Medium
> **Parallel Execution**: YES - 3 implementation waves + final verification wave
> **Critical Path**: T1 -> T5 -> T7 -> T10 -> F1-F4

---

## Context

### Original Request
Continue execution with concrete next steps to complete a 4-minute production-quality output and close unresolved subtitle/sticker quality defects.

### Interview Summary
**Key Discussions**:
- Existing execution reached nominal completion previously, but real rendered quality still failed acceptance.
- User-confirmed blockers: emphasis/normal subtitle duplication, left/right subtitle overflow, and visible `n` artifacts.
- Work focus is hardening and verification, not feature expansion.

**Research Findings**:
- `src/steps/step5_render.py` is the highest-risk component for subtitle/emphasis rendering behavior.
- `src/steps/step3_visual_plan.py` sticker trigger logic already improved for CJK and duration bounds.
- `projects/yanfa_v2_4min/build/manifest.json` already includes sticker overlays.
- Unit/regression tests can pass while end-to-end FFmpeg failures still degrade final output quality.

### Metis Review
**Identified Gaps (addressed in this plan)**:
- Missing deterministic baseline capture before fix validation.
- Acceptance criteria were previously too visual/manual; now converted to command-driven checks and artifact requirements.
- Scope creep risk around unrelated refactor/feature additions now explicitly forbidden.
- Edge cases around subtitle escaping and bounds now included as task-level QA scenarios.

---

## Work Objectives

### Core Objective
Produce a stable, playable ~4-minute final video from `projects/yanfa_v2_4min` with subtitle/emphasis rendering defects eliminated and evidence-backed acceptance.

### Concrete Deliverables
- Updated and validated rendering behavior in `src/steps/step5_render.py` (minimal, targeted changes only)
- Full rebuild artifact: `projects/yanfa_v2_4min/render/final.mp4`
- Verification evidence under `.sisyphus/evidence/video-quality-hardening-4min/`
- Regression-focused test coverage updates in existing subtitle/sticker test suites

### Definition of Done
- [x] `python3 build.py --project projects/yanfa_v2_4min` completes without FFmpeg `filter_complex` parse failures.
- [x] Output duration is within 220-260 seconds.
- [x] No detected subtitle overflow events beyond configured horizontal safe margins.
- [x] No stray visible literal `n` text artifacts in rendered subtitle layers.
- [x] No duplicate emphasis-as-separate-line subtitle rendering events in sampled/checked segments.

### Must Have
- Deterministic baseline vs fixed comparison artifacts.
- Strictly scoped fixes in subtitle/emphasis render assembly paths.
- Agent-executed QA scenarios for every task with evidence files.

### Must NOT Have (Guardrails)
- No new visual feature development (new transitions, new sticker systems, GUI additions).
- No unrelated refactor in Step3/Step4 or project-wide cleanup.
- No manual-only acceptance criteria; all verification must be executable.
- No scope creep into audio/timeline/business-logic changes outside stated defects.

---

## Verification Strategy (MANDATORY)

> **ZERO HUMAN INTERVENTION** — all verification is agent-executed.

### Test Decision
- **Infrastructure exists**: YES
- **Automated tests**: YES (tests-after)
- **Framework**: pytest + command-level build validation
- **Agent-Executed QA**: ALWAYS

### QA Policy
Evidence is stored in `.sisyphus/evidence/video-quality-hardening-4min/`.

- **Pipeline/CLI verification**: Bash (build command, ffprobe checks, log assertions)
- **Subtitle/logic checks**: Bash + Python one-liners for structural assertions
- **Module-level checks**: pytest for targeted and full suites
- **Output quality proofs**: generated logs, counts, and deterministic snapshots/metadata

---

## Execution Strategy

### Parallel Execution Waves

Wave 1 (Start Immediately - baseline + guardrails):
- T1 Baseline artifact capture for current state [quick]
- T2 Defect signature manifest generation [quick]
- T3 Scope boundary audit against current diff footprint [unspecified-low]
- T4 Verification harness scaffolding under evidence directory [quick]
- T5 Step5 render-path static mapping (callers + escape points) [deep]

Wave 2 (After Wave 1 - targeted fix + immediate checks):
- T6 Apply minimal Step5 escaping/layout fixes [quick] (depends: T5)
- T7 Rebuild target project end-to-end [unspecified-high] (depends: T6)
- T8 Targeted subtitle/emphasis/sticker test suite run [quick] (depends: T6)
- T9 Overflow/duplication/n-artifact automated detection pass [deep] (depends: T7)

Wave 3 (After Wave 2 - regression lock + acceptance package):
- T10 Regression test hardening for escaping/duplication/bounds [deep] (depends: T8, T9)
- T11 Final artifact packaging and acceptance report [writing] (depends: T7, T9, T10)
- T12 Non-regression spot-check on unaffected render behaviors [unspecified-high] (depends: T7)

Wave FINAL (After ALL tasks - independent review, 4 parallel):
- F1 Plan compliance audit [oracle]
- F2 Code quality and test integrity review [unspecified-high]
- F3 Real scenario QA replay from plan evidence [unspecified-high]
- F4 Scope fidelity and contamination review [deep]

Critical Path: T1 -> T5 -> T6 -> T7 -> T9 -> T10 -> F1/F2/F3/F4
Parallel Speedup: ~55-65% vs strict sequential execution
Max Concurrent: 5 (Wave 1)

### Dependency Matrix (Full)
- **T1**: Blocked By None -> Blocks T11
- **T2**: Blocked By None -> Blocks T9, T11
- **T3**: Blocked By None -> Blocks T11, F4
- **T4**: Blocked By None -> Blocks T9, T11
- **T5**: Blocked By None -> Blocks T6
- **T6**: Blocked By T5 -> Blocks T7, T8
- **T7**: Blocked By T6 -> Blocks T9, T11, T12
- **T8**: Blocked By T6 -> Blocks T10
- **T9**: Blocked By T2, T4, T7 -> Blocks T10, T11
- **T10**: Blocked By T8, T9 -> Blocks T11, F2
- **T11**: Blocked By T1, T2, T3, T4, T7, T9, T10 -> Blocks F1, F3, F4
- **T12**: Blocked By T7 -> Blocks F2, F4
- **F1**: Blocked By T11 -> Blocks completion
- **F2**: Blocked By T10, T12 -> Blocks completion
- **F3**: Blocked By T11 -> Blocks completion
- **F4**: Blocked By T3, T11, T12 -> Blocks completion

### Agent Dispatch Summary
- **Wave 1 (5 tasks)**: T1 quick, T2 quick, T3 unspecified-low, T4 quick, T5 deep
- **Wave 2 (4 tasks)**: T6 quick, T7 unspecified-high, T8 quick, T9 deep
- **Wave 3 (3 tasks)**: T10 deep, T11 writing, T12 unspecified-high
- **FINAL (4 tasks)**: F1 oracle, F2 unspecified-high, F3 unspecified-high, F4 deep

---

## TODOs

- [x] 1. Capture baseline render artifacts for target project

  **What to do**:
  - Run a clean full build for `projects/yanfa_v2_4min` and capture build stderr/stdout logs.
  - Save baseline metadata: duration, codec, pixel format, segment failure counts.
  - Persist outputs under `.sisyphus/evidence/video-quality-hardening-4min/task-1/`.

  **Must NOT do**:
  - Do not patch source code in this task.
  - Do not regenerate assets from new prompts or change manifest content.

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: command execution + artifact capture only.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `playwright`: not a browser-driven task.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with T2, T3, T4, T5)
  - **Blocks**: T11
  - **Blocked By**: None

  **References**:
  - `build.py` - full pipeline entrypoint for deterministic project rebuild.
  - `projects/yanfa_v2_4min/` - target project root for all acceptance artifacts.
  - `projects/yanfa_v2_4min/render/final.mp4` - expected baseline output location.

  **Acceptance Criteria**:
  - [x] Build command exits with status 0 or produces explicit failure log artifacts.
- [x] Baseline metadata file exists and includes duration + codec + pixel format.
  - [x] Baseline metadata file exists and includes duration + codec + pixel format.

  **QA Scenarios**:
  ```
  Scenario: Baseline full-build artifact capture
    Tool: Bash
    Preconditions: projects/yanfa_v2_4min exists and is readable
    Steps:
      1. Run `python3 build.py --project projects/yanfa_v2_4min` with full log redirection.
      2. Run `ffprobe` on `projects/yanfa_v2_4min/render/final.mp4`.
      3. Save outputs to `.sisyphus/evidence/video-quality-hardening-4min/task-1/`.
    Expected Result: Build artifacts and metadata files exist and are parseable.
    Failure Indicators: Missing final.mp4, missing logs, ffprobe parse failure.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-1-happy.log

  Scenario: Build failure path capture
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. If build fails, preserve full stderr/stdout in task evidence directory.
      2. Extract first filter_complex error instance into summary file.
    Expected Result: failure is diagnosable from saved artifacts.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-1-error.log
  ```

  **Commit**: NO

- [x] 2. Create defect signature manifest for the 3 known issues

  **What to do**:
  - Define machine-checkable signatures for: subtitle duplication, horizontal overflow, stray `n` artifact.
  - Store thresholds and checks in `.sisyphus/evidence/video-quality-hardening-4min/defect-signatures.md`.
  - Ensure each signature maps to one command/script assertion.

  **Must NOT do**:
  - Do not rely on manual-only visual confirmation language.

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: specification artifact creation.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `writing`: short technical checklist, not narrative docs.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with T1, T3, T4, T5)
  - **Blocks**: T9, T11
  - **Blocked By**: None

  **References**:
  - `src/steps/step5_render.py` - source of render-time behaviors to be detected.
  - `projects/yanfa_v2_4min/build/subtitle.srt` - subtitle source for text-pattern expectations.

  **Acceptance Criteria**:
  - [x] Signature file contains all three defect checks with pass/fail conditions.
- [x] At least one negative condition per defect is encoded.
  - [x] At least one negative condition per defect is encoded.

  **QA Scenarios**:
  ```
  Scenario: Signature completeness
    Tool: Bash
    Preconditions: evidence directory exists
    Steps:
      1. Open defect-signatures.md.
      2. Assert it contains sections: duplication, overflow, newline-artifact.
      3. Assert each section includes command-level check and fail indicator.
    Expected Result: all three sections present with executable criteria.
    Failure Indicators: any section missing or manual-only wording.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-2-happy.md

  Scenario: Negative-case criteria presence
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Search for explicit failure markers per defect.
      2. Save grep output.
    Expected Result: all defects have explicit fail triggers.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-2-error.md
  ```

  **Commit**: NO

- [x] 3. Audit scope boundaries against current working tree

  **What to do**:
  - Identify touched files relevant to current quality-hardening effort.
  - Classify files as in-scope/out-of-scope with rationale.
  - Write audit summary for later final scope verification.

  **Must NOT do**:
  - Do not revert user/unrelated changes in this task.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-low`
    - Reason: review and classification task.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `git-master`: useful but not required for planning-level scope matrix.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with T1, T2, T4, T5)
  - **Blocks**: T11, F4
  - **Blocked By**: None

  **References**:
  - `src/steps/step5_render.py` - expected in-scope core file.
  - `src/steps/step3_visual_plan.py` - expected mostly out-of-scope in this pass.
  - `tests/test_effects/test_text_animations.py` - likely in-scope regression tests.

  **Acceptance Criteria**:
  - [x] Scope audit lists all touched files with in/out labels.
- [x] Out-of-scope file touches have explicit justification or rollback flag.
  - [x] Out-of-scope file touches have explicit justification or rollback flag.

  **QA Scenarios**:
  ```
  Scenario: Scope matrix generated
    Tool: Bash
    Preconditions: repository is accessible
    Steps:
      1. Collect current change set.
      2. Map each changed file to in-scope/out-of-scope.
      3. Save matrix in evidence directory.
    Expected Result: matrix complete and readable.
    Failure Indicators: changed file without classification.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-3-happy.md

  Scenario: Out-of-scope detection
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Filter entries marked out-of-scope.
      2. Verify each has action note: ignore/justify/remove.
    Expected Result: no unexplained out-of-scope touches.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-3-error.md
  ```

  **Commit**: NO

- [x] 4. Prepare verification harness directory and command scripts

  **What to do**:
  - Create standardized evidence structure for all subsequent tasks.
  - Add executable verification command list (duration, codec, duplication, overflow, artifact checks).
  - Ensure scripts are idempotent and path-stable for reruns.

  **Must NOT do**:
  - Do not modify render logic in this task.

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: setup and command preparation.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `ultrabrain`: unnecessary for straightforward scaffolding.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with T1, T2, T3, T5)
  - **Blocks**: T9, T11
  - **Blocked By**: None

  **References**:
  - `.sisyphus/evidence/` - central evidence storage convention.
  - `projects/yanfa_v2_4min/render/` - target outputs to inspect.

  **Acceptance Criteria**:
  - [x] Harness scripts run without path edits on repeated execution.
- [x] Evidence directory tree exists for tasks T1-T12.
  - [x] Evidence directory tree exists for tasks T1-T12.

  **QA Scenarios**:
  ```
  Scenario: Harness bootstrap
    Tool: Bash
    Preconditions: repository writable in .sisyphus path
    Steps:
      1. Create evidence subdirectories for each task.
      2. Execute all harness command stubs in dry-run mode.
      3. Save execution report.
    Expected Result: all stubs execute and emit expected placeholders.
    Failure Indicators: missing directories or command path failures.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-4-happy.log

  Scenario: Idempotency check
    Tool: Bash
    Preconditions: harness created
    Steps:
      1. Re-run bootstrap commands.
      2. Confirm no duplicate/conflicting outputs.
    Expected Result: idempotent rerun success.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-4-error.log
  ```

  **Commit**: NO

- [x] 5. Map Step5 subtitle/emphasis escape and positioning call graph

  **What to do**:
  - Trace all Step5 functions involved in text escaping, subtitle drawtext, and emphasis overlay composition.
  - Map callers and data flow from manifest segment text to FFmpeg filter string assembly.
  - Flag all comma/newline escape points and bounds calculations.

  **Must NOT do**:
  - Do not modify code in this analysis task.

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: structural analysis with dependency tracing.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `writing`: output is technical mapping, not prose-heavy docs.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with T1, T2, T3, T4)
  - **Blocks**: T6
  - **Blocked By**: None

  **References**:
  - `src/steps/step5_render.py` - primary call graph target.
  - `src/core/models.py` - overlay and segment structures consumed by Step5.
  - `projects/yanfa_v2_4min/build/manifest.json` - real data shape entering Step5.

  **Acceptance Criteria**:
  - [x] Call graph identifies all subtitle/emphasis assembly functions and callers.
- [x] Escape point table includes both newline and comma handling paths.
  - [x] Escape point table includes both newline and comma handling paths.

  **QA Scenarios**:
  ```
  Scenario: Call graph completeness
    Tool: Bash
    Preconditions: source files accessible
    Steps:
      1. Enumerate Step5 symbols related to subtitle/emphasis rendering.
      2. Cross-check references for each symbol.
      3. Save graph and reference table.
    Expected Result: no unresolved rendering path for subtitle/emphasis.
    Failure Indicators: missing caller edges or undocumented escape point.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-5-happy.md

  Scenario: Escape point validation
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Search for comma/newline escape transforms in Step5.
      2. Compare against call graph coverage.
    Expected Result: every escape transform is mapped to a runtime path.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-5-error.md
  ```

  **Commit**: NO

- [x] 6. Apply minimal Step5 fix set for escaping and safe-bound rendering

  **What to do**:
  - Implement minimal, surgical changes in `src/steps/step5_render.py` for drawtext expression escaping and boundary-safe x positioning.
  - Preserve existing style and behavior for unaffected paths.
  - Keep emphasis token filtering conservative to avoid duplicate independent subtitle lines.

  **Must NOT do**:
  - No refactor unrelated helpers.
  - No Step3/Step4 edits unless hard blocker is proven.

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: focused bug-fix patch in one core module.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `ultrabrain`: unnecessary for constrained patching.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (Wave 2)
  - **Blocks**: T7, T8
  - **Blocked By**: T5

  **References**:
  - `src/steps/step5_render.py` - fix target.
  - `tests/test_effects/test_text_animations.py` - expected subtitle behavior assertions.

  **Acceptance Criteria**:
  - [x] Patch limited to intended rendering/escaping logic.
- [x] Syntax and static checks pass for edited module.
  - [x] Syntax and static checks pass for edited module.

  **QA Scenarios**:
  ```
  Scenario: Targeted patch integrity
    Tool: Bash
    Preconditions: task-5 mapping complete
    Steps:
      1. Apply patch only in Step5 target regions.
      2. Run module import/syntax checks.
      3. Save diff summary and check output.
    Expected Result: patch compiles and only touches intended regions.
    Failure Indicators: syntax error or unrelated region modifications.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-6-happy.log

  Scenario: Scope-guard failure check
    Tool: Bash
    Preconditions: patch applied
    Steps:
      1. List modified files.
      2. Flag any non-approved module changes.
    Expected Result: only planned files are changed.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-6-error.log
  ```

  **Commit**: YES
  - Message: `fix(render): harden subtitle escaping and horizontal safety bounds`
  - Files: `src/steps/step5_render.py`
  - Pre-commit: `pytest tests/test_effects/test_text_animations.py -q`

- [x] 7. Run deterministic full rebuild for 4-minute target output

  **What to do**:
  - Clean segment output cache for deterministic rerender.
  - Rebuild `projects/yanfa_v2_4min` end-to-end.
  - Capture build logs and FFmpeg failure summaries if any.

  **Must NOT do**:
  - Do not switch project input assets during this task.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: long-running integration execution with artifact validation.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `playwright`: not needed for non-UI pipeline build.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (Wave 2)
  - **Blocks**: T9, T11, T12
  - **Blocked By**: T6

  **References**:
  - `projects/yanfa_v2_4min/render/segments/` - deterministic rerender target.
  - `projects/yanfa_v2_4min/render/final.mp4` - final artifact to validate.

  **Acceptance Criteria**:
  - [x] Full build exits successfully.
- [x] `final.mp4` exists and ffprobe reports expected codec/pixel format.
  - [x] `final.mp4` exists and ffprobe reports expected codec/pixel format.

  **QA Scenarios**:
  ```
  Scenario: Clean rebuild happy path
    Tool: Bash
    Preconditions: task-6 patch is present
    Steps:
      1. Remove old segment files for target project.
      2. Run full build command.
      3. Probe resulting final.mp4 for metadata.
    Expected Result: build success and final.mp4 playable metadata.
    Failure Indicators: segment fallback loop, ffprobe missing stream info.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-7-happy.log

  Scenario: Rebuild failure capture
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. On any failure, extract filter_complex error lines.
      2. Save condensed failure digest.
    Expected Result: failure is triage-ready with exact command/error lines.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-7-error.log
  ```

  **Commit**: NO

- [x] 8. Execute targeted regression test suites for subtitle and sticker effects

  **What to do**:
  - Run focused test suites that cover text animations, emphasis behavior, and sticker logic.
  - Confirm that recent fixes do not regress existing behavior.
  - Archive test output under task evidence.

  **Must NOT do**:
  - Do not skip failed tests; triage or block progression.

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: direct command execution with pass/fail outcomes.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `deep`: not required for straightforward test execution.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (parallel with T7 once T6 completes)
  - **Blocks**: T10
  - **Blocked By**: T6

  **References**:
  - `tests/test_effects/test_text_animations.py` - subtitle behavior regression targets.
  - `tests/test_effects/test_stickers.py` - sticker behavior regression targets.

  **Acceptance Criteria**:
  - [x] Focused suites pass with no skipped critical cases.
- [x] Logs saved with pass counts and runtime.
  - [x] Logs saved with pass counts and runtime.

  **QA Scenarios**:
  ```
  Scenario: Focused test pass
    Tool: Bash
    Preconditions: code patch from T6 present
    Steps:
      1. Run `pytest tests/test_effects/test_text_animations.py tests/test_effects/test_stickers.py -q`.
      2. Save full test output.
    Expected Result: all targeted tests pass.
    Failure Indicators: failures in escaping, bounds, or emphasis behavior cases.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-8-happy.log

  Scenario: Failure triage output
    Tool: Bash
    Preconditions: test failure occurs
    Steps:
      1. Re-run failed tests with verbose output.
      2. Save failure trace grouped by test file.
    Expected Result: actionable failure trace available.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-8-error.log
  ```

  **Commit**: NO

- [x] 9. Run automated defect detection for duplication, overflow, and stray `n`

  **What to do**:
  - Execute command/script checks defined in defect signature manifest.
  - Detect duplicate emphasis line rendering conditions from render artifacts.
  - Validate subtitle x-bound safety and absence of visible newline artifact leakage.

  **Must NOT do**:
  - Do not mark pass on partial checks.

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: multi-signal verification and evidence correlation.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `writing`: analysis is command-driven and technical.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (Wave 2 tail)
  - **Blocks**: T10, T11
  - **Blocked By**: T2, T4, T7

  **References**:
  - `.sisyphus/evidence/video-quality-hardening-4min/defect-signatures.md` - check definitions.
  - `projects/yanfa_v2_4min/render/final.mp4` - validation target.
  - `projects/yanfa_v2_4min/render/segments/` - segment-level diagnostics for localized failures.

  **Acceptance Criteria**:
  - [x] Defect detection report generated with PASS/FAIL per defect type.
- [x] No unresolved failure in any of the three target defect checks.
  - [x] No unresolved failure in any of the three target defect checks.

  **QA Scenarios**:
  ```
  Scenario: Three-defect detector pass
    Tool: Bash
    Preconditions: T7 final.mp4 exists, T2 signatures defined
    Steps:
      1. Run defect detection command bundle.
      2. Emit structured report with checks: duplication/overflow/newline-artifact.
      3. Archive report.
    Expected Result: all three checks report PASS.
    Failure Indicators: any FAIL flag or missing check output.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-9-happy.log

  Scenario: Failing detector branch
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. On check failure, capture offending timestamps/segment IDs.
      2. Save fail report for follow-up patching.
    Expected Result: failures are localized and reproducible.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-9-error.log
  ```

  **Commit**: NO

- [x] 10. Add regression tests for escaping robustness and subtitle emphasis behavior

  **What to do**:
  - Add or strengthen tests in existing suites to cover comma escaping, newline handling, and emphasis duplication guards.
  - Ensure tests fail on pre-fix behavior and pass on fixed behavior.
  - Keep test scope aligned to known defects.

  **Must NOT do**:
  - Do not add unrelated broad integration harnesses in this task.

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: nuanced test design with failure-mode targeting.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `quick`: insufficient depth for regression design decisions.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (Wave 3)
  - **Blocks**: T11, F2
  - **Blocked By**: T8, T9

  **References**:
  - `tests/test_effects/test_text_animations.py` - primary subtitle regression suite.
  - `src/steps/step5_render.py` - behavior under test.

  **Acceptance Criteria**:
  - [x] New/updated tests fail before fix and pass after fix.
- [x] Full relevant suite passes after updates.
  - [x] Full relevant suite passes after updates.

  **QA Scenarios**:
  ```
  Scenario: Regression test enforcement
    Tool: Bash
    Preconditions: failing behavior patterns identified from T9
    Steps:
      1. Add tests for each defect class.
      2. Run targeted suites and confirm PASS.
      3. Record counts and test names.
    Expected Result: explicit regression tests exist and pass.
    Failure Indicators: missing coverage for any defect class.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-10-happy.log

  Scenario: Pre-fix failure demonstration
    Tool: Bash
    Preconditions: pre-fix baseline reference available
    Steps:
      1. Execute tests against baseline/pre-fix reference branch or artifact.
      2. Save failing evidence for each new regression test.
    Expected Result: tests demonstrate true bug-catching ability.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-10-error.log
  ```

  **Commit**: YES
  - Message: `test(render): lock subtitle escaping and emphasis regression coverage`
  - Files: `tests/test_effects/test_text_animations.py`, `tests/test_effects/test_stickers.py`
  - Pre-commit: `pytest tests/test_effects/test_text_animations.py tests/test_effects/test_stickers.py -q`

- [x] 11. Build final acceptance package with evidence index and pass/fail matrix

  **What to do**:
  - Aggregate all task evidence into one acceptance index.
  - Provide pass/fail matrix mapping each requirement and guardrail to evidence file.
  - Include command transcripts for rebuild, probes, and defect checks.

  **Must NOT do**:
  - Do not use ambiguous statements without evidence path references.

  **Recommended Agent Profile**:
  - **Category**: `writing`
    - Reason: structured technical reporting and traceability.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `quick`: insufficient for quality of final traceability report.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (Wave 3)
  - **Blocks**: F1, F3, F4
  - **Blocked By**: T1, T2, T3, T4, T7, T9, T10

  **References**:
  - `.sisyphus/evidence/video-quality-hardening-4min/` - evidence source root.
  - `.sisyphus/plans/video-quality-hardening-4min.md` - requirement-to-evidence trace baseline.

  **Acceptance Criteria**:
  - [x] Acceptance index exists and links every Must Have / Must NOT Have.
- [x] All links/paths in index resolve to existing evidence artifacts.
  - [x] All links/paths in index resolve to existing evidence artifacts.

  **QA Scenarios**:
  ```
  Scenario: Evidence matrix completeness
    Tool: Bash
    Preconditions: all prior task evidence files available
    Steps:
      1. Generate requirement-evidence matrix.
      2. Validate each referenced file path exists.
      3. Save validation output.
    Expected Result: 100% requirement rows have valid evidence paths.
    Failure Indicators: missing evidence file or orphan requirement row.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-11-happy.md

  Scenario: Broken-link detection
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Run link/path checker over acceptance report.
      2. Save list of missing paths (if any).
    Expected Result: zero missing paths.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-11-error.md
  ```

  **Commit**: YES
  - Message: `docs(qa): publish 4min render quality acceptance matrix`
  - Files: `.sisyphus/evidence/video-quality-hardening-4min/*`
  - Pre-commit: `python3 -m py_compile src/steps/step5_render.py`

- [x] 12. Execute non-regression spot-check for unaffected render behavior

  **What to do**:
  - Validate unaffected outputs: sticker visibility, timing continuity, and overall playback compatibility remain intact.
  - Confirm no newly introduced breakage in segments previously healthy.
  - Save compatibility summary with explicit checks.

  **Must NOT do**:
  - Do not expand into full new feature acceptance beyond this sanity scope.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: integration-level sanity verification with multiple checks.
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `playwright`: output is video artifact checks via CLI tools.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3 (parallel-capable with T11 after T7)
  - **Blocks**: F2, F4
  - **Blocked By**: T7

  **References**:
  - `projects/yanfa_v2_4min/build/manifest.json` - expected sticker overlays baseline.
  - `projects/yanfa_v2_4min/render/final.mp4` - compatibility and continuity target.

  **Acceptance Criteria**:
  **Acceptance Criteria**:
- [x] Sticker overlays are present per manifest expectations.
- [x] Playback metadata remains compatible (h264 + yuv420p).
  - [x] Playback metadata remains compatible (h264 + yuv420p).

  **QA Scenarios**:
  ```
  Scenario: Non-regression compatibility pass
    Tool: Bash
    Preconditions: T7 final.mp4 available
    Steps:
      1. Read manifest and count sticker overlays.
      2. Probe final.mp4 stream codec and pixel format.
      3. Save compatibility report.
    Expected Result: sticker count > 0 and stream compatibility unchanged.
    Failure Indicators: zero sticker overlays or codec/pixel mismatch.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-12-happy.log

  Scenario: Continuity regression detection
    Tool: Bash
    Preconditions: same as above
    Steps:
      1. Sample segment metadata continuity around prior defect windows.
      2. Flag missing/placeholder segment anomalies.
    Expected Result: no placeholder fallbacks in sampled windows.
    Evidence: .sisyphus/evidence/video-quality-hardening-4min/task-12-error.log
  ```

  **Commit**: NO

---

## Final Verification Wave (MANDATORY)

- [x] F1. **Plan Compliance Audit** - `oracle`
  Validate each Must Have and Must NOT Have against actual outputs, logs, and evidence files.
  Output: `Must Have [N/N] | Must NOT Have [N/N] | VERDICT: APPROVE/REJECT`

- [x] F2. **Code Quality Review** - `unspecified-high`
  Run project quality commands and inspect touched files for unsafe shortcuts/scope creep.
  Output: `Build [PASS/FAIL] | Tests [PASS/FAIL] | Scope [CLEAN/ISSUES] | VERDICT`

- [x] F3. **Real QA Replay** - `unspecified-high`
  Re-run all task QA scenarios exactly and verify all required evidence files are present.
  Output: `Scenarios [N/N] | Evidence [N/N] | VERDICT`

- [x] F4. **Scope Fidelity Check** - `deep`
  Ensure only planned modules changed and no cross-task contamination exists.
  Output: `Tasks [N/N compliant] | Contamination [CLEAN/ISSUES] | VERDICT`

---

## Commit Strategy

- **C1**: `fix(render): harden subtitle filter escaping and bounds`
- **C2**: `test(render): add regression coverage for subtitle duplication and newline artifacts`
- **C3**: `docs(qa): add 4min acceptance evidence report`

---

## Success Criteria

### Verification Commands
```bash
python3 build.py --project projects/yanfa_v2_4min
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 projects/yanfa_v2_4min/render/final.mp4
pytest tests/test_effects/test_text_animations.py tests/test_effects/test_stickers.py -q
pytest -q
```

### Final Checklist
- [x] All Must Have items verified with evidence files
- [x] All Must NOT Have guardrails verified clean
- [x] Final output playable and duration in expected range
- [x] Subtitle duplication/overflow/`n` artifacts checks pass
- [x] Final verification wave approvals all PASS
