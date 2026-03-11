# Decisions Log

## 2026-03-06: Task 2 - Merge fix/core-pipeline into master

### Decision
Used **fast-forward merge** (`--ff-only`) via temporary git worktree.

### Rationale
1. **Clean history**: `fix/core-pipeline` is a direct descendant of `master` (merge-base = master HEAD), so fast-forward preserves linear history without merge commits.
2. **Worktree isolation**: Main workspace had substantial dirty artifacts (deleted/modified files in `projects/demo/`, `assets/`, etc.). Using `git worktree add /tmp/videoauto-master-merge master` allowed performing the merge in clean context without disturbing working directory state.
3. **No push**: Kept merge local-only as required; unblocks downstream tasks 3/6/7/8.

### Verification
- master now at fc17597 (includes bed18bb and fc17597)
- `pytest tests/test_effects/ -q` passed: 97 tests, 48 warnings

## 2026-03-06: Task 3 - Normalize Feature Branches

### Decision
Reset all 6 feature branches to master SHA fc17597 using `git branch -f`.

### Execution
- **5 existing branches** normalized:
  - feat/pipeline-stability
  - feat/material-matching
  - feat/subtitle-effects
  - feat/visual-effects
  - feat/gui-app
- **1 missing branch** created:
  - feat/testing-toolkit

### Safety Check
Before each reset, verified no unique commits existed beyond master. All branches were either at old master or had no divergence, so safe force-reset was appropriate.

### Outcome
All 6 branches now point to fc17597 (master HEAD). Wave 2 feature work branches ready for development.

### Evidence
Full verification written to `.sisyphus/evidence/branch-expansion/task-3-branches.txt`.

## 2026-03-06: Task 4 - Publish Branch Scope Ownership Matrix

### Decision
Published the branch scope ownership matrix in `.sisyphus/evidence/branch-expansion/task-4-ownership.md`.

### Rationale
1. **Conflict Prevention**: Explicitly defined include/exclude paths for each of the 6 feature branches to prevent overlapping changes in non-shared files.
2. **Shared Zone Coordination**: Identified high-risk files (`src/steps/step5_render.py`, `build.py`, `src/core/config.py`, `src/core/models.py`) and established a **Rebase-First Protocol** for any modifications to these files.
3. **Path Glob Summary**: Provided a concise summary of path globs for quick reference by developers.

### Outcome
Ownership matrix is published and ready for enforcement in Wave 2 and Wave 3 tasks.

### Evidence
Full matrix and coordination rules written to `.sisyphus/evidence/branch-expansion/task-4-ownership.md`.
## 2026-03-06: Task 5 - Define QA gate and PR checklist

### Decision
Defined a concrete QA gate command set and created a PR template in `.github/pull_request_template.md`.

### Rationale
1. **Standardization**: Establishing a clear set of commands for testing and building ensures consistency across PRs.
2. **PR Quality**: The PR template enforces scope boundaries, verification evidence, and rollback plans, reducing the risk of regressions.
3. **Future-Proofing**: Identified "future gates" (linting, typing) to be implemented as the project matures.

### Verification
- Created `.sisyphus/evidence/branch-expansion/task-5-qa-gate.md` with runnable commands.
- Created `.github/pull_request_template.md` with mandatory checklist items.