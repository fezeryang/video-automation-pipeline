# Decisions

- 2026-03-12: Worktree path set to `/home/fezer/intern/videoauto` for this session.
- 2026-03-12: Use tests-after strategy with agent-executed QA evidence.

## Task 2: GUI Entrypoint Scope Lock (2026-03-12)

### Decision: Primary Target = `src/gui/app.py`

**SCOPE IN**:
- `src/gui/app.py` — modular architecture, test-integrated, contains BG-001 blocker
- `src/gui/styles.py` — contrast token source

**SCOPE OUT**:
- `gui_app.py` — standalone launcher variant with inlined styles/widgets/worker (deferred)

### Rationale
1. **Test Integration**: `test_gui.py:12` imports `from src.gui.app`, all baseline evidence depends on this
2. **Modular Structure**: `src/gui/app.py` separates concerns (styles.py, widgets.py, worker.py)
3. **Plan Alignment**: All line-level references in plan point to `src/gui/app.py:67`, etc.
4. **Blocker Location**: BG-001 minimum size constraint is in `src/gui/app.py:67`

### Key Divergence Points (src/gui/app.py vs gui_app.py)
- **APP_DIR**: `parent.parent.parent` vs `parent` (different project root assumptions)
- **Architecture**: Modular imports vs monolithic inline (300+ line delta)
- **Subtitle Effects**: Latest feature in `src/gui/app.py:686`, missing in `gui_app.py:977`

### Deferred Work
- `gui_app.py` sync/mirror is out-of-scope for this hardening pass
- Treat as separate maintenance task after T1-T13 completion
- Violates plan guardrail: "No broad cross-project refactor"

### F4 Scope Fidelity Lock
Approved edit targets: `src/gui/app.py`, `src/gui/styles.py`, `test_gui.py`, `tests/*gui*`
MUST NOT EDIT: `gui_app.py`, `src/gui/widgets.py`, `src/gui/worker.py`

## Task 5: Harness Architecture Decisions (2026-03-12)

### Decision: CLI-Based Harness over Pytest Fixtures

**CHOSEN**: Standalone CLI script with argparse commands (`gui_harness.py capture/geometry/verify`)

**REJECTED**: pytest fixture-based approach

**Rationale**:
1. **Task Independence**: T6-T13 QA scenarios need standalone execution without pytest runner dependency
2. **Evidence Portability**: Bash-scriptable commands produce discrete artifacts per scenario
3. **Reusability**: Same harness serves T6 layout checks, T8 geometry tests, T10 smoke replay, T13 spot-check
4. **Deterministic Output**: Direct file output paths avoid pytest capture/fixture indirection

### Decision: Contrast Checker as Separate Script

**CHOSEN**: Standalone `contrast_checker.py` with JSON I/O

**REJECTED**: Inline contrast checks in GUI harness

**Rationale**:
1. **Separation of Concerns**: Color token parsing vs. GUI window management are orthogonal
2. **T7/T9 Reuse**: Both tasks need identical contrast validation but at different pipeline stages
3. **No GUI Dependency**: Contrast checks only need `src/gui/styles.py`, no PyQt runtime required
4. **Machine-Readable Output**: JSON reports enable T9 threshold assertions and T12 evidence matrix links

### Decision: Evidence Directory Pre-Creation

**CHOSEN**: Bootstrap all T6-T13 directories upfront in T5

**REJECTED**: Lazy directory creation per task

**Rationale**:
1. **Plan Visibility**: Empty directories signal upcoming tasks and scaffold readiness
2. **Harness Validation**: Bootstrap test confirms write permissions and structure before heavy tasks
3. **Idempotency Proof**: Immediate rerun confirms `mkdir -p` pattern works correctly
4. **No Path Edits**: Commands written now remain valid through T6-T13 execution

### Decision: QA Scenarios as Markdown Reference

**CHOSEN**: `.md` documentation file with bash code blocks

**REJECTED**: Shell script files per task

**Rationale**:
1. **Context Preservation**: Each command includes precondition, expected result, evidence path in one place
2. **Human + Machine Readable**: Markdown supports both documentation and copy-paste execution
3. **Plan Alignment**: Mirrors plan's QA Scenarios structure exactly
4. **Flexibility**: Tasks can extract and customize commands without rigid script templates

## Task 9: Contrast Verification Decisions (2026-03-12)

### Decision: Add task-level contrast wrapper under `scripts/contrast/`

**CHOSEN**: `scripts/contrast/verify_gui_contrast.py` as a deterministic wrapper over Task-5 checker primitives.

**REJECTED**: Re-implementing WCAG contrast math in a new script.

**Rationale**:
1. **Reuse Mandate**: Directly reuses Task-5 `parse_style_tokens` and `check_pairs` logic.
2. **Determinism**: Encodes mapped pair set and thresholds in one executable place for T11/T12/F3 replay.
3. **Evidence Quality**: Produces both machine-readable JSON and human-triage failure lines.

### Decision: Per-token threshold policy for dark theme pairs

**CHOSEN**: `text_secondary` threshold 4.5, `text_muted` threshold 3.0 across `bg_dark/bg_card/bg_input`.

**REJECTED**: Single global threshold for all mapped pairs.

**Rationale**:
1. **Prior Baseline Alignment**: Task-7 validated muted token against 3.0 requirement.
2. **Stronger Guard**: Secondary text is expected to remain comfortably above normal-text threshold.
3. **Signal Clarity**: Failures identify which semantic token class regressed.

## Task 8: Test Design Decisions (2026-03-12)

### Decision: Assert Clickability via Signal Emission, Not Business Action
- **CHOSEN**: Validate button usability by asserting  signal emission behavior (, , ).
- **Rationale**: Prevents modal dialogs/thread side effects while still proving critical controls are interactable at .

### Decision: Geometry Assertions Bound to Fixed Acceptance Target
- **CHOSEN**: Assert exact window size () plus minimum button dimensions () for critical controls.
- **Rationale**: Keeps regression deterministic and aligned with T6 acceptance target and harness thresholds from task-5.

### Task 8 Decision Addendum (2026-03-12)
- Clickability contract is asserted on _btn_start, _btn_stop, and _btn_inc_start via clicked signal behavior, not action side effects.
- Geometry contract is asserted as exact 1024x700 window size plus minimum button dimensions 60x28 for critical controls.

## Task F4: Scope Fidelity Decisions (2026-03-12)

### Decision: Treat scope compliance per touched-path allowlist

**CHOSEN**: Evaluate each touched path against plan-approved surfaces (`src/gui/app.py`, `src/gui/styles.py`, `test_gui.py`, `tests/*gui*`, `scripts/contrast/*`, GUI hardening evidence/notepads).

**REJECTED**: Blanket staging of all current worktree changes.

**Rationale**:
1. Preserves plan fidelity and keeps final commit auditable.
2. Prevents branch-expansion artifacts and BFG noise from contaminating GUI hardening deliverables.
3. Aligns with F4 output contract: `Tasks [N/N compliant] | Contamination [CLEAN/ISSUES] | VERDICT`.
