# Architectural Decisions - Visual Effects System

## Key Decisions

(To be populated as work progresses)


## 2026-03-05 10:08:01Z - Transition scope boundaries

- Kept transition module scoped to two required APIs only: `generate_transition()` and `calculate_transition_offset()` to match task contract.
- Enforced exact preset allowlist (8 values) to prevent silent use of unsupported or out-of-scope transition types.
