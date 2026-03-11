# Subtitle Segmentation and Effects Toggle Hardening

## TL;DR

> **Quick Summary**: Fix subtitle overflow by combining stricter AI guidance with deterministic line-bound enforcement, remove emphasis-driven visual duplication, and add explicit subtitle-effect toggles in both CLI and GUI.
>
> **Deliverables**:
> - Hybrid subtitle split policy (prompt + hard bounds)
> - No duplicate emphasis rendering with base subtitle
> - Subtitle effects toggle support in CLI and GUI
> - Regression and acceptance evidence package
>
> **Estimated Effort**: Medium
> **Parallel Execution**: YES - 3 implementation waves + final verification wave
> **Critical Path**: T1 -> T3 -> T6 -> T9 -> F1-F4

---

## Context

### Original Request
User reports that subtitle splitting is still incorrect (long lines overflow), emphasis effects can visually duplicate text, and subtitle/effect features should be optional (enabled only when selected).

### Interview Summary
**Key Discussions**:
- Effect toggles must be exposed in both CLI and GUI.
- Subtitle split strategy must be hybrid: stricter AI prompt constraints plus deterministic hard limits.
- Test strategy is tests-after implementation, with agent-executed QA scenarios.

**Research Findings**:
- Subtitle segmentation currently occurs in `src/steps/step1_align.py`, `src/utils/srt_utils.py`, and `src/steps/step2_manifest.py`.
- Emphasis tokens are generated in Step3 (`src/steps/step3_visual_plan.py`) and rendered in Step5 (`src/steps/step5_render.py`).
- Current global config (`GlobalStyle`) lacks explicit effect enable/disable booleans.
- CLI/GUI currently expose source toggles, not subtitle-effect toggles.

**Planning Defaults Applied**:
- Overflow safety uses width-based safe area formula (horizontal safe margins), not fixed character threshold.
- Unsplittable text fallback is deterministic truncation with ellipsis plus warning log.
- Subtitle effects default ON for backward compatibility; OFF only when toggle is explicitly selected.

### Metis Review
**Identified Gaps (incorporated)**:
- Overflow criteria must be executable and deterministic.
- Toggle behavior must be explicit for backward compatibility.
- Must define behavior for unsplittable/edge text and avoid scope creep into unrelated rendering systems.

---

## Work Objectives

### Core Objective
Deliver subtitle rendering that never exceeds configured horizontal bounds in supported layouts, while ensuring emphasis and other subtitle effects are fully optional and non-duplicative.

### Concrete Deliverables
- Updated segmentation policy and prompt guidance in subtitle planning/splitting path.
- Updated effect rendering path to avoid duplicate text overlays.
- New subtitle-effect toggle fields carried through model -> CLI/GUI -> render pipeline.
- Updated test suite and evidence logs proving non-regression.

### Definition of Done
- [x] Long subtitle cases are split/wrapped within deterministic safe bounds.
- [x] No duplicate emphasis-as-separate-line artifact when effects are enabled.
- [x] Disabling subtitle effects removes effect overlays while preserving base subtitle.
- [x] CLI and GUI can both control subtitle effects consistently.
- [x] Regression tests and QA scenarios pass with evidence.
- [x] No duplicate emphasis-as-separate-line artifact when effects are enabled.
- [x] Disabling subtitle effects removes effect overlays while preserving base subtitle.
- [x] CLI and GUI can both control subtitle effects consistently.
- [x] Regression tests and QA scenarios pass with evidence.
- [x] Disabling subtitle effects removes effect overlays while preserving base subtitle.
- [x] CLI and GUI can both control subtitle effects consistently.
- [x] Regression tests and QA scenarios pass with evidence.
- [x] CLI and GUI can both control subtitle effects consistently.
- [x] Regression tests and QA scenarios pass with evidence.
- [x] Regression tests and QA scenarios pass with evidence.

### Must Have
- Hybrid segmentation strategy (prompt constraints + hard bounds)
- Optional effect controls in both CLI and GUI
- Agent-executed QA evidence for overflow and duplication scenarios
- Backward-compatible default: subtitle effects remain ON unless explicitly disabled

### Must NOT Have (Guardrails)
- No unrelated Step4 asset-source refactor
- No new visual feature systems or broad subtitle redesign
- No manual-only verification criteria
- No behavior changes outside subtitle/effect scope

---

## Verification Strategy (MANDATORY)

> **ZERO HUMAN INTERVENTION** - all acceptance criteria must be command/tool executable.

### Test Decision
- **Infrastructure exists**: YES
- **Automated tests**: Tests-after
- **Framework**: pytest

### QA Policy
- Frontend/GUI toggle checks: Playwright or scripted GUI automation if available.
- CLI/render checks: Bash commands (`python`, `pytest`, `ffprobe`, evidence grep/parsers).
- Each task includes happy path + failure/edge case scenarios with evidence files.

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Foundation - can start immediately):
├── Task 1: Define overflow metric and safe-bound constants
├── Task 2: Harden AI prompt constraints for subtitle splitting/emphasis extraction
├── Task 3: Add/extend config schema for subtitle effect toggles
└── Task 4: Map and lock compatibility defaults for existing projects

Wave 2 (Core implementation, max parallel after Wave 1):
├── Task 5: Update segmentation path with deterministic hard bounds (step1/step2/srt utils)
├── Task 6: Update emphasis render assembly to prevent visible duplication
├── Task 7: Wire CLI toggle flags through build pipeline
└── Task 8: Wire GUI toggle controls through app pipeline

Wave 3 (Validation + tests):
├── Task 9: Add regression tests for overflow and unsplittable edge cases
├── Task 10: Add regression tests for toggle ON/OFF behavior (CLI + GUI wiring points)
├── Task 11: Build acceptance evidence matrix and command replay logs
└── Task 12: Non-regression spot-check on target 4-minute project

Wave FINAL:
├── F1: Plan compliance audit
├── F2: Code quality review
├── F3: Real QA replay
└── F4: Scope fidelity check
```

### Dependency Matrix
- 1-4: none -> 5-8
- 5: 1,2 -> 9,12
- 6: 2,3 -> 9,10,12
- 7: 3,4 -> 10,12
- 8: 3,4 -> 10,12
- 9-12: 5-8 -> F1-F4

---

## TODOs

- [x] 1. Define deterministic overflow metric and safe-bound constants

  **What to do**:
  - Define one executable overflow metric (pixel-width safe area based on render width and subtitle font size).
  - Define fallback behavior for unsplittable long tokens (truncate with ellipsis + logged warning).
  - Encode constants in one shared location used by split/wrap logic.

  **Must NOT do**:
  - Do not introduce dynamic font auto-scaling.
  - Do not change unrelated timing logic.

  **Recommended Agent Profile**:
  - **Category**: `quick`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1
  - **Blocks**: 5, 9
  - **Blocked By**: None

  **References**:
  - `src/steps/step5_render.py` - current width estimation and wrapping utilities.
  - `src/utils/srt_utils.py` - existing split behavior constraints.

  **Acceptance Criteria**:
  - [ ] Overflow metric is explicit and testable in code.
  - [ ] Unsplittable token behavior is deterministic.

  **QA Scenarios**:
  - Scenario: safe-bound formula path
    Tool: Bash (pytest)
    Steps: run targeted unit tests for width/bounds helpers
    Expected Result: all pass
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-1-happy.log`
  - Scenario: unsplittable token edge case
    Tool: Bash (pytest)
    Steps: run edge test with ultra-long token
    Expected Result: no crash; deterministic fallback
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-1-edge.log`

- [x] 2. Harden AI prompt constraints for subtitle segmentation and emphasis extraction

  **What to do**:
  - Tighten Step3 system/user prompt constraints to discourage overlong subtitle chunks and noisy emphasis tokens.
  - Require emphasis tokens to be short, exact source substrings, and non-duplicative.

  **Must NOT do**:
  - Do not add extra LLM calls.
  - Do not modify non-subtitle visual planning rules.

  **Recommended Agent Profile**:
  - **Category**: `writing`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1
  - **Blocks**: 5, 6
  - **Blocked By**: None

  **References**:
  - `src/steps/step3_visual_plan.py` - `SYSTEM_PROMPT`, emphasis extraction helpers.

  **Acceptance Criteria**:
  - [ ] Prompt includes strict segmentation and emphasis constraints.
  - [ ] Prompt remains JSON-structure compatible with existing parser.

  **QA Scenarios**:
  - Scenario: prompt structure validation
    Tool: Bash (pytest)
    Steps: run tests covering recommendation/visual-plan parsing
    Expected Result: JSON parsing unchanged
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-2-happy.log`
  - Scenario: malformed emphasis payload
    Tool: Bash (pytest)
    Steps: run parser tests with noisy emphasis outputs
    Expected Result: robust token cleanup
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-2-edge.log`

- [x] 3. Extend config schema with explicit subtitle-effect toggles

  **What to do**:
  - Add explicit effect toggle fields in shared config/model layer.
  - Set backward-compatible defaults.
  - Ensure manifest serialization/deserialization includes new fields.

  **Must NOT do**:
  - Do not change unrelated global style fields.
  - Do not add non-required toggles beyond subtitle effect scope.

  **Recommended Agent Profile**:
  - **Category**: `quick`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1
  - **Blocks**: 6, 7, 8, 10
  - **Blocked By**: None

  **References**:
  - `src/core/models.py` - `GlobalStyle` and manifest load/save behavior.

  **Acceptance Criteria**:
  - [ ] New toggle fields exist and round-trip via manifest JSON.
  - [ ] Existing manifests load without errors.

  **QA Scenarios**:
  - Scenario: config round-trip
    Tool: Bash (pytest)
    Steps: run model serialization tests
    Expected Result: backward compatibility preserved
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-3-happy.log`
  - Scenario: legacy manifest load
    Tool: Bash (pytest)
    Steps: load fixture lacking new keys
    Expected Result: defaults applied
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-3-edge.log`

- [x] 4. Lock compatibility defaults and override precedence

  **What to do**:
  - Define precedence: CLI > GUI/session config > manifest defaults.
  - Document default toggle behavior and migration expectation.

  **Must NOT do**:
  - Do not silently break existing builds.

  **Recommended Agent Profile**:
  - **Category**: `writing`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1
  - **Blocks**: 7, 8, 10
  - **Blocked By**: None

  **References**:
  - `build.py` - CLI parameter flow.
  - `src/gui/app.py` - GUI runtime config flow.

  **Acceptance Criteria**:
  - [ ] Precedence documented and reflected in wiring logic.
  - [ ] Default behavior explicitly defined in code/docs.

  **QA Scenarios**:
  - Scenario: precedence check
    Tool: Bash (pytest)
    Steps: run config precedence unit tests
    Expected Result: deterministic override order
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-4-happy.log`
  - Scenario: conflicting inputs
    Tool: Bash (pytest)
    Steps: simulate GUI on + CLI off
    Expected Result: CLI wins
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-4-edge.log`

- [x] 5. Implement deterministic split enforcement in subtitle segmentation pipeline

  **What to do**:
  - Apply hard-bound split/merge checks in `step1_align` + `srt_utils` + `step2_manifest` path.
  - Ensure long lines are split by punctuation/word boundaries with safe fallback.

  **Must NOT do**:
  - Do not alter audio timing model beyond necessary split adjustments.

  **Recommended Agent Profile**:
  - **Category**: `deep`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 2
  - **Blocks**: 9, 12
  - **Blocked By**: 1, 2

  **References**:
  - `src/steps/step1_align.py` - merge/split pass orchestration.
  - `src/utils/srt_utils.py` - primitive split/merge functions.
  - `src/steps/step2_manifest.py` - manifest-level split logic.

  **Acceptance Criteria**:
  - [ ] Very long subtitle input is split into safe-width lines.
  - [ ] No runtime regression in existing SRT generation flow.

  **QA Scenarios**:
  - Scenario: long subtitle split happy path
    Tool: Bash (pytest)
    Steps: run segmentation tests with 150+ char subtitle fixture
    Expected Result: split lines within bounds
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-5-happy.log`
  - Scenario: no punctuation edge case
    Tool: Bash (pytest)
    Steps: test long token/no punctuation input
    Expected Result: deterministic fallback applied
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-5-edge.log`

- [x] 6. Prevent emphasis duplication in subtitle render assembly

  **What to do**:
  - Ensure emphasis overlays never create a second full subtitle line.
  - Keep base subtitle single-source and emphasize only token-level regions.

  **Must NOT do**:
  - Do not remove base subtitle text rendering.

  **Recommended Agent Profile**:
  - **Category**: `deep`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2
  - **Blocks**: 9, 10, 12
  - **Blocked By**: 2, 3

  **References**:
  - `src/steps/step5_render.py` - `_build_subtitle_filter`, `_build_emphasis_filters`.
  - `tests/test_effects/test_stickers.py` - existing de-dup coverage patterns.

  **Acceptance Criteria**:
  - [ ] Emphasis token overlays appear only once each.
  - [ ] Full subtitle text appears once (no duplicate full-line overlay).

  **QA Scenarios**:
  - Scenario: emphasis enabled happy path
    Tool: Bash (pytest)
    Steps: run subtitle emphasis integration tests
    Expected Result: token highlight present, no duplicate full line
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-6-happy.log`
  - Scenario: duplicate tokens edge case
    Tool: Bash (pytest)
    Steps: test repeated emphasis tokens and full-text token input
    Expected Result: dedupe and skip full-text clone
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-6-edge.log`

- [x] 7. Add CLI toggles for subtitle effects and propagate into build pipeline

  **What to do**:
  - Add CLI flags for subtitle effects toggling.
  - Wire flags through `build.py` into manifest/global style consumed by Step5.

  **Must NOT do**:
  - Do not break existing CLI arguments.

  **Recommended Agent Profile**:
  - **Category**: `quick`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2
  - **Blocks**: 10, 12
  - **Blocked By**: 3, 4

  **References**:
  - `build.py` - argument parsing and step wiring.

  **Acceptance Criteria**:
  - [ ] CLI toggle is available and defaults match compatibility decision.
  - [ ] Toggle affects downstream render behavior.

  **QA Scenarios**:
  - Scenario: CLI toggle off
    Tool: Bash
    Steps: run build command with effect toggle disabled
    Expected Result: no emphasis overlays generated in render filter path
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-7-happy.log`
  - Scenario: CLI backward compatibility
    Tool: Bash
    Steps: run existing command without new flags
    Expected Result: previous behavior preserved
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-7-edge.log`

- [x] 8. Add GUI toggles for subtitle effects and propagate into run flow

  **What to do**:
  - Add GUI controls for subtitle effect enable/disable.
  - Ensure GUI toggle feeds manifest/global style used by Step5.

  **Must NOT do**:
  - Do not change unrelated GUI layout/workflow.

  **Recommended Agent Profile**:
  - **Category**: `visual-engineering`
  - **Skills**: [`frontend-ui-ux`]

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2
  - **Blocks**: 10, 12
  - **Blocked By**: 3, 4

  **References**:
  - `src/gui/app.py` - existing checkbox patterns and pipeline invocation.

  **Acceptance Criteria**:
  - [ ] GUI toggle state is readable and propagated into build flow.
  - [ ] GUI and CLI results align for same toggle state.

  **QA Scenarios**:
  - Scenario: GUI toggle off
    Tool: Playwright
    Steps: uncheck subtitle effects, run build
    Expected Result: no effect overlays in output path
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-8-happy.png`
  - Scenario: GUI restart persistence
    Tool: Playwright
    Steps: set toggle, restart app, verify state/behavior
    Expected Result: deterministic config state
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-8-edge.png`

- [x] 9. Add regression tests for overflow and unsplittable edge text

  **What to do**:
  - Add test cases for long CJK lines, no-punctuation lines, and unsplittable tokens.
  - Assert split/wrap output obeys deterministic bounds.

  **Must NOT do**:
  - Do not rely on manual visual inspection as acceptance.

  **Recommended Agent Profile**:
  - **Category**: `quick`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3
  - **Blocks**: 11
  - **Blocked By**: 5, 6

  **References**:
  - `tests/test_effects/test_text_animations.py` - existing subtitle wrap tests.

  **Acceptance Criteria**:
  - [ ] New overflow regression tests pass.
  - [ ] Edge-case tests pass for unsplittable text.

  **QA Scenarios**:
  - Scenario: regression suite happy path
    Tool: Bash (pytest)
    Steps: run focused text animation/subtitle tests
    Expected Result: all pass
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-9-happy.log`
  - Scenario: strict threshold edge validation
    Tool: Bash (pytest)
    Steps: run overflow-threshold edge tests
    Expected Result: no overflow failures
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-9-edge.log`

- [x] 10. Add regression tests for effect toggle ON/OFF behavior

  **What to do**:
  - Add tests validating render output/filter assembly with effect toggles enabled vs disabled.
  - Cover both CLI-wired and GUI-wired configuration states at integration boundaries.

  **Must NOT do**:
  - Do not add brittle tests tied to irrelevant UI details.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3
  - **Blocks**: 11
  - **Blocked By**: 6, 7, 8

  **References**:
  - `tests/test_effects/test_stickers.py` - emphasis de-dup integration tests.
  - `build.py` and `src/gui/app.py` - toggle wiring entry points.

  **Acceptance Criteria**:
  - [ ] Toggle OFF path produces no emphasis/effect overlays.
  - [ ] Toggle ON path preserves expected effects without duplication.

  **QA Scenarios**:
  - Scenario: effects off
    Tool: Bash (pytest)
    Steps: run toggle-off integration tests
    Expected Result: overlay filters absent
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-10-happy.log`
  - Scenario: effects on + duplication guard
    Tool: Bash (pytest)
    Steps: run toggle-on tests with repeated tokens
    Expected Result: emphasis visible, no duplicate full subtitle
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-10-edge.log`

- [x] 11. Build acceptance evidence matrix and replayable verification logs

  **What to do**:
  - Produce pass/fail matrix mapping requirements -> evidence files.
  - Record command outputs for key verification paths.

  **Must NOT do**:
  - Do not include fabricated evidence entries.

  **Recommended Agent Profile**:
  - **Category**: `writing`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3
  - **Blocks**: F1-F4
  - **Blocked By**: 9, 10

  **References**:
  - `.sisyphus/evidence/` - required evidence structure.

  **Acceptance Criteria**:
  - [ ] Matrix includes all DoD items and links.
  - [ ] All evidence paths resolve.

  **QA Scenarios**:
  - Scenario: matrix generation
    Tool: Bash
    Steps: validate file existence for listed evidence
    Expected Result: no missing evidence links
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-11-happy.md`
  - Scenario: stale link check
    Tool: Bash
    Steps: run path verifier over matrix
    Expected Result: 0 invalid links
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-11-edge.log`

- [x] 12. Run non-regression spot-check on 4-minute target output

  **What to do**:
  - Rebuild target project and verify metadata/output constraints.
  - Validate no overflow/duplication regressions on representative segments.

  **Must NOT do**:
  - Do not skip codec/pixel-format validation.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3
  - **Blocks**: F1-F4
  - **Blocked By**: 5, 6, 7, 8

  **References**:
  - `projects/yanfa_v2_4min/build/manifest.json`
  - `projects/yanfa_v2_4min/render/final_sticker.mp4`

  **Acceptance Criteria**:
  - [ ] Duration within expected range.
  - [ ] Codec/pix_fmt constraints satisfied.
  - [ ] Spot checks show no overflow/duplication artifacts.

  **QA Scenarios**:
  - Scenario: rebuild + metadata verify
    Tool: Bash
    Steps: run build and ffprobe checks
    Expected Result: successful output and expected metadata
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-12-happy.log`
  - Scenario: artifact regression check
    Tool: Bash
    Steps: run detection scripts for overflow/duplication
    Expected Result: all pass
    Evidence: `.sisyphus/evidence/subtitle-effects-hardening-followup/task-12-edge.log`

---

## Final Verification Wave (MANDATORY)

- [x] F1. **Plan Compliance Audit** - `oracle`
- [x] F2. **Code Quality Review** - `unspecified-high`
- [x] F3. **Real QA Replay** - `unspecified-high`
- [x] F4. **Scope Fidelity Check** - `deep`

---
- [x] F3. **Real QA Replay** - `unspecified-high`
- [x] F4. **Scope Fidelity Check** - `deep`
---

## Commit Strategy
---

## Commit Strategy
- [ ] F3. **Real QA Replay** - `unspecified-high`
- [ ] F4. **Scope Fidelity Check** - `deep`

---

## Commit Strategy

- **C1**: `fix(subtitle): enforce hybrid split bounds and overflow-safe wrapping`
- **C2**: `fix(render): prevent emphasis duplication and add effect toggles`
- **C3**: `test(subtitle): add overflow/toggle regression coverage`
- **C4**: `docs(qa): add acceptance evidence for subtitle-effects hardening`

---

## Success Criteria

### Verification Commands
```bash
pytest tests/test_effects/test_text_animations.py tests/test_effects/test_stickers.py -q
python3 build.py --project projects/yanfa_v2_4min
```

### Final Checklist
- [x] Overflow checks pass against defined safe bounds
- [x] Duplication checks pass for emphasis scenarios
- [x] Toggle OFF produces no effect overlays; Toggle ON restores effects
- [x] CLI and GUI behavior consistent for toggles
- [x] Final verification wave approvals all PASS

---
- [ ] Duplication checks pass for emphasis scenarios
- [ ] Toggle OFF produces no effect overlays; Toggle ON restores effects
- [ ] CLI and GUI behavior consistent for toggles
- [ ] Final verification wave approvals all PASS
