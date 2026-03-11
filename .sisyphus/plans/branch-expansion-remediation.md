# Branch Expansion Remediation Plan

## TL;DR

> **Quick Summary**: Unblock rejected Tasks 10, 11, 13 by splitting them into atomic, single-purpose units with explicit evidence artifacts and strict file boundaries.
>
> **Deliverables**:
> - Atomic execution backlog for Task 10 (toolkit), Task 11 (sync), Task 13 (staged merge)
> - Evidence-first acceptance criteria for each atomic unit
> - Dependency-ordered execution waves with rollback drill
>
> **Estimated Effort**: Short
> **Parallel Execution**: YES - 4 waves
> **Critical Path**: 10A -> 10C -> 11A -> 11B* -> 13A -> 13B* -> 13D

---

## Context

### Original Request
Based on unresolved issues from prior execution, create a remediation plan for rejected Tasks 10, 11, 13.

### Interview Summary
**Key Discussions**:
- Rejections were caused by non-atomic delegation.
- Remaining work must be decomposed into smaller units.
- Evidence files are mandatory.

**Research Findings**:
- Existing execution plan already defines scope for tasks 10/11/13.
- Evidence convention exists under `.sisyphus/evidence/branch-expansion/`.

### Metis Review
**Identified Gaps** (addressed):
- Missing atomicity definition -> Added explicit atomic rules.
- Missing evidence format consistency -> Added naming/template standard.
- Missing regression guardrails -> Added mandatory gate after each wave.

---

## Work Objectives

### Core Objective
Finish the remaining branch-expansion work by converting blocked tasks into independently executable and verifiable units.

### Concrete Deliverables
- `.sisyphus/evidence/branch-expansion/task-10-*.{md,txt,sh}`
- `.sisyphus/evidence/branch-expansion/task-11-*.txt`
- `.sisyphus/evidence/branch-expansion/task-13-*.txt`

### Definition of Done
- [ ] All atomic tasks below completed with evidence files present
- [ ] No delegated task contains more than one logical change target
- [ ] Final staged merge + rollback drill evidence complete

### Must Have
- Single-task delegation format: one file/concern + one verification target
- Explicit command-level acceptance criteria
- Evidence path per atomic task

### Must NOT Have (Guardrails)
- No bundled requests like "create helpers + docs + run all checks" in one task
- No edits outside declared file scope for each atomic task
- No evidence omissions

---

## Verification Strategy

### Test Decision
- **Infrastructure exists**: YES
- **Automated tests**: Tests-after
- **Framework**: `pytest`

### QA Policy
- Every atomic task must emit one evidence file.
- After each wave, run: `python3 -m pytest tests/ -v` and store output log.
- Merge-related tasks must also include `git status`, `git log --oneline -n 5`, and target branch SHA snapshots.

Evidence naming template:
- `.sisyphus/evidence/branch-expansion/task-{N}{sub}-{slug}.txt`

---

## Execution Strategy

### Parallel Execution Waves

Wave 1 (Toolkit decomposition - Task 10):
- 10A: Add toolkit helper module only
- 10B: Add toolkit command wrapper script only
- 10C: Add toolkit usage doc only
- 10D: Run toolkit verification only

Wave 2 (Sync decomposition - Task 11):
- 11A: Generate divergence report (all target branches)
- 11B1: Rebase `feat/testing-toolkit` only
- 11B2: Rebase `feat/gui-app` only
- 11C: Post-rebase verification report

Wave 3 (Merge preparation - Task 13 preflight):
- 13A: Produce dependency merge order manifest
- 13B: Dry-run merge checks per branch (no final merge)
- 13C: Draft rollback drill script

Wave 4 (Merge execution + rollback drill):
- 13D1: Execute staged merges in agreed order with per-step gate
- 13D2: Execute simulated bad merge + rollback drill
- 13E: Final merge evidence + summary

### Dependency Matrix
- 10A -> 10D
- 10B -> 10D
- 10C -> 10D
- 11A -> 11B1, 11B2
- 11B1 -> 11C
- 11B2 -> 11C
- 13A -> 13B -> 13D1
- 13C -> 13D2
- 13D1, 13D2 -> 13E

---

## TODOs

- [x] 10A. Task 10 atomic: toolkit helper module
  **What to do**: Add only reusable helper module for branch workflow assertions.
  **Must NOT do**: No docs, no command runner, no global refactor.
  **Acceptance Criteria**: helper module import succeeds; evidence at `.sisyphus/evidence/branch-expansion/task-10a-helper-pass.txt`.

- [x] 10B. Task 10 atomic: toolkit command wrapper
  **What to do**: Add only one executable wrapper for toolkit checks.
  **Must NOT do**: No helper redesign, no docs edits.
  **Acceptance Criteria**: wrapper runs with exit code 0 on happy path; evidence at `.sisyphus/evidence/branch-expansion/task-10b-wrapper-pass.txt`.

- [x] 10C. Task 10 atomic: toolkit documentation
  **What to do**: Add usage documentation only.
  **Must NOT do**: No code logic changes.
  **Acceptance Criteria**: docs list exact commands and expected outputs; evidence at `.sisyphus/evidence/branch-expansion/task-10c-doc-pass.txt`.

- [x] 10D. Task 10 atomic: toolkit verification
  **What to do**: Run toolkit commands and save outputs.
  **Must NOT do**: No feature edits.
  **Acceptance Criteria**: deterministic pass/fail behavior confirmed; evidence at `.sisyphus/evidence/branch-expansion/task-10d-verify-pass.txt`.

- [x] 11A. Task 11 atomic: divergence analysis
  **What to do**: Report ahead/behind for all active feature branches.
  **Must NOT do**: No rebasing in this task.
  **Acceptance Criteria**: report exists with before-state table; evidence at `.sisyphus/evidence/branch-expansion/task-11a-divergence.txt`.

- [x] 11B1. Task 11 atomic: single-branch rebase #1
- [x] 11B2. Task 11 atomic: single-branch rebase #2
- [x] 11C. Task 11 atomic: after-state sync verification
  **What to do**: Rebase only `feat/testing-toolkit` onto latest `master`.
  **Must NOT do**: No other branch operations.
  **Acceptance Criteria**: branch rebased, status clean, no force push; evidence at `.sisyphus/evidence/branch-expansion/task-11b1-rebase.txt`.

- [ ] 11B2. Task 11 atomic: single-branch rebase #2
  **What to do**: Rebase only `feat/gui-app` onto latest `master`.
  **Must NOT do**: No other branch operations.
  **Acceptance Criteria**: branch rebased, status clean, no force push; evidence at `.sisyphus/evidence/branch-expansion/task-11b2-rebase.txt`.

- [ ] 11C. Task 11 atomic: after-state sync verification
  **What to do**: Regenerate divergence table after rebase tasks.
  **Must NOT do**: No new rebases.
  **Acceptance Criteria**: divergence threshold met for active branches; evidence at `.sisyphus/evidence/branch-expansion/task-11c-sync-pass.txt`.

- [x] 13A. Task 13 atomic: merge order manifest
- [x] 13B. Task 13 atomic: pre-merge dry gates
- [x] 13C. Task 13 atomic: rollback drill script
- [x] 13D1. Task 13 atomic: staged merge execution
- [x] 13D2. Task 13 atomic: simulated bad merge rollback
- [x] 13E. Task 13 atomic: final merge summary
  **What to do**: Produce exact branch merge sequence with blockers.
  **Must NOT do**: No actual merge.
  **Acceptance Criteria**: manifest exists and references dependencies; evidence at `.sisyphus/evidence/branch-expansion/task-13a-order.txt`.

- [ ] 13B. Task 13 atomic: pre-merge dry gates
  **What to do**: Execute per-branch dry gate checks (tests/build/lint if configured).
  **Must NOT do**: No final branch merge.
  **Acceptance Criteria**: per-branch gate results captured; evidence at `.sisyphus/evidence/branch-expansion/task-13b-gates.txt`.

- [ ] 13C. Task 13 atomic: rollback drill script
  **What to do**: Create rollback drill procedure for simulated bad merge.
  **Must NOT do**: No production branch reset.
  **Acceptance Criteria**: script/instructions validated in safe branch; evidence at `.sisyphus/evidence/branch-expansion/task-13c-rollback-plan.txt`.

- [ ] 13D1. Task 13 atomic: staged merge execution
  **What to do**: Merge branches in manifest order with gate after each merge.
  **Must NOT do**: No skipping gates.
  **Acceptance Criteria**: all staged merges succeed with green checks; evidence at `.sisyphus/evidence/branch-expansion/task-13d1-merge-pass.txt`.

- [ ] 13D2. Task 13 atomic: simulated bad merge rollback
  **What to do**: Create controlled bad merge scenario and execute rollback.
  **Must NOT do**: No destructive operations on protected branch.
  **Acceptance Criteria**: rollback returns to last known green SHA; evidence at `.sisyphus/evidence/branch-expansion/task-13d2-rollback-pass.txt`.

- [ ] 13E. Task 13 atomic: final merge summary
  **What to do**: Summarize executed merges, gates, rollback outcomes.
  **Must NOT do**: No additional merges.
  **Acceptance Criteria**: final summary complete; evidence at `.sisyphus/evidence/branch-expansion/task-13e-summary.txt`.

---

## Final Verification Wave

- [x] F1 Plan compliance audit: every atomic task has evidence file
- [x] F2 Code quality gate: tests and checks pass after merged state
- [x] F3 Workflow QA: run full branch workflow simulation once
- [x] F4 Scope fidelity: confirm no out-of-scope file edits

---
- [ ] F2 Code quality gate: tests and checks pass after merged state
- [ ] F3 Workflow QA: run full branch workflow simulation once
- [ ] F4 Scope fidelity: confirm no out-of-scope file edits

---

## Commit Strategy

- Group by original blocked task:
  - `chore(branch-expansion): complete task10 remediation atoms`
  - `chore(branch-expansion): complete task11 sync remediation atoms`
  - `chore(branch-expansion): complete task13 staged-merge remediation atoms`

## Success Criteria

### Verification Commands
```bash
python3 -m pytest tests/ -v
git branch -vv
git log --oneline -n 10
```

### Final Checklist
- [ ] Task 10 resolved with atomic evidence set
- [ ] Task 11 resolved with before/after sync evidence
- [ ] Task 13 resolved with staged merge + rollback evidence
- [ ] No further subagent rejection for "multiple tasks"
