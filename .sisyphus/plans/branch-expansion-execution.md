# Branch Expansion Execution Plan

## TL;DR

> Merge `fix/core-pipeline` into `master` first, then create and execute feature branches from clean `master` with strict scope ownership, tests-after + strong QA gates, and dependency-ordered merges.

**Deliverables**:
- Conflict-resistant branch architecture for 6 expansion branches
- Branch ownership matrix and merge/dependency protocol
- CI/QA gates and rollback protocol
- PR checklist and anti-scope-creep guardrails

**Estimated Effort**: Medium
**Parallel Execution**: YES - 4 waves
**Critical Path**: Baseline merge -> branch scaffolding -> core/stability -> matching/subtitles/effects -> GUI + final verification

---

## Context

### Original Request
User requested plan mode and a practical strategy to expand features through multiple branches while avoiding conflicts and integration failures.

### Interview Summary
**Key Discussions**:
- Branches should be extension-oriented and capability-specific.
- Branching baseline concern resolved: merge `fix/core-pipeline` first.
- User approved planning-first and requested an executable strategy.

**Research Findings**:
- Existing branch names already present for target domains.
- Local workspace includes generated artifacts and mixed state risk; hygiene controls are required in plan.

### Metis Review
**Identified Gaps** (addressed in this plan):
- Missing explicit scope ownership per branch -> added ownership matrix tasks
- Missing exact QA gate protocol -> added branch-level and final-wave QA tasks
- Missing drift/conflict prevention cadence -> added sync + rebase policy tasks
- Missing rollback protocol -> added explicit rollback tasks and criteria

---

## Work Objectives

### Core Objective
Establish a safe multi-branch expansion workflow that lets teams ship visual effects, subtitle effects, material matching, pipeline stability, and GUI features with predictable merges and minimal conflicts.

### Concrete Deliverables
- Feature branches aligned to domain responsibility
- Merge-order playbook with dependency matrix
- Enforceable QA gate policy (tests-after + strong QA)
- PR template/checklist enforcing scope and quality

### Definition of Done
- [x] `fix/core-pipeline` merged or ready-to-merge with green checks
- [x] All target feature branches exist from updated `master`
- [x] Every branch has scope boundaries + acceptance gates
- [x] Final integrated `master` passes agreed QA suite

### Must Have
- Branches from `master` only (post-baseline merge)
- Tests-after strategy with mandatory agent-executed QA per branch
- Explicit rollback protocol for broken merges

### Must NOT Have (Guardrails)
- No feature branch directly based on another feature branch
- No large generated media/cache artifacts in feature commits
- No scope creep (unrelated refactor mixed in feature PR)

---

## Verification Strategy

> ZERO HUMAN INTERVENTION for acceptance checks where possible. Every branch task includes command-driven verification and QA scenarios.

### Test Decision
- **Infrastructure exists**: YES
- **Automated tests**: Tests-after
- **Framework**: Python test stack + branch-specific checks
- **Agent-Executed QA**: Mandatory for all branch tasks

### QA Policy
- Branch-level: lint/type/test/build checks + targeted behavior checks
- Integration-level: merged-flow end-to-end build and artifact validation
- Evidence location: `.sisyphus/evidence/branch-expansion/`

---

## Execution Strategy

### Parallel Execution Waves

Wave 1 (Start Immediately — baseline and governance):
- Task 1: Baseline readiness audit for `fix/core-pipeline`
- Task 2: Merge baseline into `master` with clean-state enforcement
- Task 3: Create/normalize feature branches from updated `master`
- Task 4: Publish branch scope ownership + protected-file map
- Task 5: Add QA gate command set + PR checklist template

Wave 2 (After Wave 1 — foundation branches):
- Task 6: Execute `feat/pipeline-stability` workstream
- Task 7: Execute `feat/material-matching` workstream
- Task 8: Execute `feat/subtitle-effects` workstream

Wave 3 (After Wave 2 — dependent feature integration):
- Task 9: Execute `feat/visual-effects` integration over subtitle/effects contracts
- Task 10: Execute `feat/testing-toolkit` hardening for cross-branch QA
- Task 11: Rebase/sync validation for all open branches

Wave 4 (After Wave 3 — product layer):
- Task 12: Execute `feat/gui-app` integration branch
- Task 13: Perform staged merges following dependency order

Wave FINAL (After ALL tasks — independent review):
- Task F1: Plan compliance audit
- Task F2: Code quality + regression gate
- Task F3: End-to-end branch workflow QA
- Task F4: Scope fidelity and contamination audit

### Dependency Matrix
- 1 -> 2, 3, 4, 5
- 2 -> 3, 6, 7, 8
- 3 -> 6, 7, 8
- 4 -> 6, 7, 8, 9, 12
- 5 -> 6, 7, 8, 9, 10, 12
- 6 -> 9, 12, 13
- 7 -> 9, 12, 13
- 8 -> 9, 12, 13
- 9 -> 12, 13
- 10 -> 13, F2, F3
- 11 -> 13
- 12 -> 13, F3
- 13 -> F1, F2, F3, F4

---

## TODOs

- [x] 1. Baseline readiness audit (`fix/core-pipeline`)

  **What to do**:
  - Verify baseline branch has no blocked commits, no secret leakage, and reproducible checks.
  - Produce baseline readiness report with go/no-go.

  **Must NOT do**:
  - Do not merge baseline before audit pass.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high` (cross-cutting repo audit)
  - **Skills**: `git-master`

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 1
  - **Blocks**: 2, 3, 4, 5
  - **Blocked By**: None

  **References**:
  - `build.py` - pipeline entrypoint impacted by recent branch work.
  - `src/steps/step3_visual_plan.py` - prompt/keyword behavior baseline.
  - `src/steps/step4_assets.py` - Pexels/material selection behavior.
  - `src/steps/step5_render.py` - subtitle rendering behavior.
  - `src/core/api_config.py` - key handling and secret guardrails.

  **Acceptance Criteria**:
- [x] Audit report created with PASS/FAIL for baseline merge.
- [x] Secret review explicitly passes or blockers listed.

  **QA Scenarios**:
  ```
  Scenario: Baseline check pass path
    Tool: Bash
    Steps: run git status; run test/build commands used by pipeline
    Expected Result: clean and reproducible pass/fail report
    Evidence: .sisyphus/evidence/branch-expansion/task-1-baseline-audit.txt

  Scenario: Baseline blocker path
    Tool: Bash
    Steps: simulate blocked check (missing secret or failed test)
    Expected Result: blocker captured with exact remediation note
    Evidence: .sisyphus/evidence/branch-expansion/task-1-baseline-blocker.txt
  ```

- [x] 2. Merge baseline into `master` with safe protocol

  **What to do**:
  - Rebase baseline branch on latest `master`, resolve conflicts, merge via PR policy.
  - Tag merge point for downstream branch creation.

  **Must NOT do**:
  - No direct force pushes to `master`.

  **Recommended Agent Profile**:
  - **Category**: `quick`
  - **Skills**: `git-master`

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 1
  - **Blocks**: 3, 6, 7, 8
  - **Blocked By**: 1

  **References**:
  - `.gitignore` - artifacts exclusion before merge.
  - `git log --oneline` output - commit style consistency.

  **Acceptance Criteria**:
- [x] `master` contains baseline commit(s).
- [x] Merge record and merge SHA documented.

  **QA Scenarios**:
  ```
  Scenario: Clean merge path
    Tool: Bash
    Steps: rebase, run checks, merge
    Expected Result: merge completes with green checks
    Evidence: .sisyphus/evidence/branch-expansion/task-2-merge.txt

  Scenario: Conflict merge path
    Tool: Bash
    Steps: trigger rebase conflict and resolve
    Expected Result: resolved commit history remains linear/clean
    Evidence: .sisyphus/evidence/branch-expansion/task-2-conflict-resolution.txt
  ```

- [x] 3. Create/normalize feature branches from updated `master`

  **What to do**:
  - Ensure these branches exist from merge SHA: `feat/pipeline-stability`, `feat/material-matching`, `feat/subtitle-effects`, `feat/visual-effects`, `feat/testing-toolkit`, `feat/gui-app`.
  - Push upstream tracking branches.

  **Must NOT do**:
  - No branch from another feature branch.

  **Recommended Agent Profile**:
  - **Category**: `quick`
  - **Skills**: `git-master`

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1
  - **Blocks**: 6, 7, 8, 9, 10, 12
  - **Blocked By**: 2

  **References**:
  - `git branch -vv` - source of truth for branch pointers.

  **Acceptance Criteria**:
- [x] All target branches point to post-baseline `master` SHA.

  **QA Scenarios**:
  ```
  Scenario: Branch creation verification
    Tool: Bash
    Steps: list branches with commit SHAs
    Expected Result: all feature branches share baseline parent SHA
    Evidence: .sisyphus/evidence/branch-expansion/task-3-branches.txt

  Scenario: Wrong-base prevention
    Tool: Bash
    Steps: check merge-base against master
    Expected Result: any wrong-base branch flagged
    Evidence: .sisyphus/evidence/branch-expansion/task-3-wrong-base.txt
  ```

- [x] 4. Publish branch scope ownership matrix

  **What to do**:
  - Create file ownership table mapping branch -> allowed paths -> forbidden paths.
  - Define shared-file coordination rule.

  **Must NOT do**:
  - No ambiguous ownership.

  **Recommended Agent Profile**:
  - **Category**: `writing`
  - **Skills**: `git-master`

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1
  - **Blocks**: 6, 7, 8, 9, 12
  - **Blocked By**: 2

  **References**:
  - `src/effects/` - owned primarily by effects branches.
  - `src/steps/step3_visual_plan.py` - matching/prompt ownership boundary.
  - `src/steps/step5_render.py` - subtitle/effects shared conflict zone.

  **Acceptance Criteria**:
- [x] Ownership matrix published and approved.

  **QA Scenarios**:
  ```
  Scenario: Ownership matrix complete
    Tool: Bash
    Steps: validate every target branch has include/exclude paths
    Expected Result: no branch has undefined scope
    Evidence: .sisyphus/evidence/branch-expansion/task-4-ownership.txt

  Scenario: Conflict zone detection
    Tool: Bash
    Steps: detect overlapping owned paths
    Expected Result: overlaps explicitly marked as coordinated zones
    Evidence: .sisyphus/evidence/branch-expansion/task-4-overlap.txt
  ```

- [x] 5. Define QA gate commands + PR checklist

  **What to do**:
  - Standardize checks for each PR: lint/type/test/build + pipeline smoke run.
  - Add PR template checklist enforcing scope, risk, rollback note.

  **Must NOT do**:
  - No vague “run tests” wording.

  **Recommended Agent Profile**:
  - **Category**: `writing`
  - **Skills**: `git-master`

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1
  - **Blocks**: 6, 7, 8, 9, 10, 12, 13
  - **Blocked By**: 2

  **References**:
  - `tests/test_effects/` - branch-level regression suite source.
  - `build.py` - smoke pipeline command reference.

  **Acceptance Criteria**:
- [x] PR checklist file present and used.
- [x] QA commands executable in CI/local.

  **QA Scenarios**:
  ```
  Scenario: QA gate happy path
    Tool: Bash
    Steps: execute full gate command list on clean branch
    Expected Result: all checks pass and produce logs
    Evidence: .sisyphus/evidence/branch-expansion/task-5-qa-pass.txt

  Scenario: QA gate fail path
    Tool: Bash
    Steps: introduce lint/test failure and run gate
    Expected Result: gate blocks merge with clear failure output
    Evidence: .sisyphus/evidence/branch-expansion/task-5-qa-fail.txt
  ```

- [x] 6. Execute `feat/pipeline-stability`

  **What to do**:
  - Implement stability-only improvements (retry/timeout/log/guardrail) inside assigned scope.
  - Run tests-after and QA gate before PR.

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
  - **Skills**: `git-master`

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2
  - **Blocks**: 9, 12, 13
  - **Blocked By**: 3, 4, 5

  **Acceptance Criteria**:
- [x] PR merged with stability checks green.

  **QA Scenarios**:
  ```
  Scenario: Stability improvement path
    Tool: Bash
    Steps: run failure-prone pipeline step with retry-enabled config
    Expected Result: graceful recovery and structured log output
    Evidence: .sisyphus/evidence/branch-expansion/task-6-stability-pass.txt

  Scenario: Non-recoverable error path
    Tool: Bash
    Steps: force unrecoverable failure
    Expected Result: controlled fail with actionable message
    Evidence: .sisyphus/evidence/branch-expansion/task-6-stability-fail.txt
  ```

- [x] 7. Execute `feat/material-matching`

  **What to do**:
  - Improve semantic keyword/prompt-to-asset mapping in owned modules.
  - Keep non-matching concerns out of scope.

  **Recommended Agent Profile**:
  - **Category**: `deep`
  - **Skills**: `git-master`

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2
  - **Blocks**: 9, 12, 13
  - **Blocked By**: 3, 4, 5

  **References**:
  - `src/steps/step3_visual_plan.py`
  - `src/steps/step4_assets.py`

  **Acceptance Criteria**:
- [x] Material relevance metrics improve on curated sample scripts.

  **QA Scenarios**:
  ```
  Scenario: Semantic matching happy path
    Tool: Bash
    Steps: run sample script through plan->asset pipeline
    Expected Result: keywords and selected assets align with sentence intent
    Evidence: .sisyphus/evidence/branch-expansion/task-7-matching-pass.txt

  Scenario: Ambiguous sentence path
    Tool: Bash
    Steps: use ambiguous text sample
    Expected Result: fallback selection strategy triggers predictably
    Evidence: .sisyphus/evidence/branch-expansion/task-7-matching-fallback.txt
  ```

- [x] 8. Execute `feat/subtitle-effects`

  **What to do**:
  - Implement subtitle animation presets (including flashing style) with bounded config.
  - Preserve readability and rendering stability.

  **Recommended Agent Profile**:
  - **Category**: `visual-engineering`
  - **Skills**: `git-master`

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2
  - **Blocks**: 9, 12, 13
  - **Blocked By**: 3, 4, 5

  **References**:
  - `src/steps/step5_render.py`
  - `tests/test_effects/test_text_animations.py`

  **Acceptance Criteria**:
- [x] Subtitle effect presets render correctly in sample outputs.

  **QA Scenarios**:
  ```
  Scenario: Subtitle flashing happy path
    Tool: Bash
    Steps: render sample segment with flashing preset
    Expected Result: timed flash effect visible; text remains legible
    Evidence: .sisyphus/evidence/branch-expansion/task-8-subtitle-pass.txt

  Scenario: Extreme style input path
    Tool: Bash
    Steps: pass invalid/high-intensity style settings
    Expected Result: settings clamped or rejected with clear error
    Evidence: .sisyphus/evidence/branch-expansion/task-8-subtitle-invalid.txt
  ```

- [x] 9. Execute `feat/visual-effects` integration

  **What to do**:
  - Integrate sticker/transition/effect modules with subtitle and matching outputs.
  - Validate no regression to base render pipeline.

  **Recommended Agent Profile**:
  - **Category**: `visual-engineering`
  - **Skills**: `git-master`

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 3
  - **Blocks**: 12, 13
  - **Blocked By**: 6, 7, 8

  **References**:
  - `src/effects/stickers.py`
  - `src/effects/transitions.py`
  - `src/effects/preview_generator.py`

  **Acceptance Criteria**:
- [x] Combined effect pipeline works on demo flow.

  **QA Scenarios**:
  ```
  Scenario: Integrated effects happy path
    Tool: Bash
    Steps: render multi-segment demo with stickers+transitions+subtitle effects
    Expected Result: all effect layers render in expected order
    Evidence: .sisyphus/evidence/branch-expansion/task-9-effects-pass.txt

  Scenario: Missing asset/effect path
    Tool: Bash
    Steps: remove one optional effect asset and render
    Expected Result: graceful fallback without render crash
    Evidence: .sisyphus/evidence/branch-expansion/task-9-effects-fallback.txt
  ```

- [x] 10. Execute `feat/testing-toolkit`

  **What to do**:
  - Add reusable test helpers and branch workflow checks.
  - Ensure toolkit is adopted by remaining branches.

  **Recommended Agent Profile**:
  - **Category**: `quick`
  - **Skills**: `git-master`

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3
  - **Blocks**: 13, F2, F3
  - **Blocked By**: 5

  **Acceptance Criteria**:
- [x] Toolkit commands documented and runnable.

  **QA Scenarios**:
  ```
  Scenario: Toolkit command success
    Tool: Bash
    Steps: run toolkit checks on a feature branch
    Expected Result: pass/fail outputs are deterministic
    Evidence: .sisyphus/evidence/branch-expansion/task-10-toolkit-pass.txt

  Scenario: Toolkit catches regression
    Tool: Bash
    Steps: introduce intentional regression and run toolkit
    Expected Result: regression detected with actionable output
    Evidence: .sisyphus/evidence/branch-expansion/task-10-toolkit-fail.txt
  ```

- [x] 11. Rebase/sync enforcement run

  **What to do**:
  - Enforce sync cadence (every active branch rebased on latest `master`).
  - Record divergence before/after.

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3
  - **Blocks**: 13
  - **Blocked By**: 3

  **Acceptance Criteria**:
- [x] No active branch exceeds divergence threshold.

  **QA Scenarios**:
  ```
  Scenario: Sync cadence happy path
    Tool: Bash
    Steps: run divergence report and rebase stale branches
    Expected Result: divergence reduced to policy threshold
    Evidence: .sisyphus/evidence/branch-expansion/task-11-sync-pass.txt

  Scenario: Rebase conflict path
    Tool: Bash
    Steps: rebase branch with known conflict
    Expected Result: conflict resolved and logged
    Evidence: .sisyphus/evidence/branch-expansion/task-11-sync-conflict.txt
  ```

- [x] 12. Execute `feat/gui-app`

  **What to do**:
  - Build GUI orchestration layer that consumes merged/stable branch contracts.
  - Keep GUI branch from refactoring core pipeline modules.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 4
  - **Blocks**: 13, F3
  - **Blocked By**: 6, 7, 8, 9, 5

  **References**:
  - `build.py` - execution contract GUI invokes.
  - `src/effects/` - capabilities exposed to GUI.

  **Acceptance Criteria**:
- [x] GUI triggers planned pipeline flow end-to-end.

  **QA Scenarios**:
  ```
  Scenario: GUI workflow happy path
    Tool: Playwright
    Steps: open app, configure run, trigger build, verify completion state
    Expected Result: successful run and output path displayed
    Evidence: .sisyphus/evidence/branch-expansion/task-12-gui-pass.png

  Scenario: GUI invalid config path
    Tool: Playwright
    Steps: submit missing/invalid required settings
    Expected Result: validation error shown; run blocked
    Evidence: .sisyphus/evidence/branch-expansion/task-12-gui-invalid.png
  ```

- [x] 13. Staged merge execution + rollback drill

  **What to do**:
  - Merge branches in dependency order, run post-merge gate after each merge.
  - Execute one rollback drill on a simulated bad merge.

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 4
  - **Blocks**: F1, F2, F3, F4
  - **Blocked By**: 5, 6, 7, 8, 9, 10, 11, 12

  **Acceptance Criteria**:
- [x] Ordered merges complete with green gates.
- [x] Rollback drill proven and documented.

  **QA Scenarios**:
  ```
  Scenario: Ordered merge happy path
    Tool: Bash
    Steps: merge branches one by one with gate per step
    Expected Result: master stays green after each merge
    Evidence: .sisyphus/evidence/branch-expansion/task-13-merge-pass.txt

  Scenario: Rollback path
    Tool: Bash
    Steps: simulate breaking merge then apply rollback protocol
    Expected Result: master restored to last green commit quickly
    Evidence: .sisyphus/evidence/branch-expansion/task-13-rollback.txt
  ```

## Final Verification Wave

- [x] F1. **Plan Compliance Audit** — verify every must-have/must-not-have against merged result and evidence artifacts.
- [x] F2. **Code Quality Review** — run lint/type/tests/build; detect forbidden patterns and regressions.
- [x] F3. **Real Workflow QA** — execute branch lifecycle drill (create/rebase/merge/rollback) and capture evidence.
- [x] F4. **Scope Fidelity Check** — ensure each branch changed only owned domains and no cross-task contamination.

---

## Commit Strategy

- Use atomic commits by domain (`stability`, `matching`, `subtitle-effects`, `visual-effects`, `gui`, `testing-toolkit`).
- Merge via PR only, rebase-on-master before merge.

---

## Success Criteria

### Verification Commands
```bash
git branch --list
git status
python3 -m pytest
python3 build.py --project ./projects/demo --srt projects/demo/build/subtitle.srt
```

### Final Checklist
- [x] All target branches created from updated `master`
- [x] All branch-level QA gates passed
- [x] Merge order respected and documented
- [x] Rollback protocol tested and proven
- [x] Final integration passes end-to-end verification
