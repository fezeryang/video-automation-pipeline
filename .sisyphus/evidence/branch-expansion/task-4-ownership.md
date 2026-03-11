# Branch Scope Ownership Matrix

This document defines the ownership boundaries for the six feature branches in the expansion workstream. Each branch is restricted to specific paths to minimize merge conflicts and ensure domain isolation.

## 1. Ownership Matrix

| Branch | Allowed Paths | Forbidden Paths | Focus Area |
| :--- | :--- | :--- | :--- |
| **feat/pipeline-stability** | `src/core/`, `src/utils/` | All other paths | Stability improvements |
| **feat/material-matching** | `src/steps/step3_visual_plan.py`, `src/steps/step4_assets.py` | All other paths | Semantic matching |
| **feat/subtitle-effects** | `src/steps/step5_render.py`, `src/effects/text_animations.py` | All other paths | Subtitle effects |
| **feat/visual-effects** | `src/effects/stickers.py`, `src/effects/transitions.py`, `src/effects/preview_generator.py`, `src/steps/step5_render.py` | All other paths | Visual effects |
| **feat/testing-toolkit** | `tests/` | All other paths | Test helpers |
| **feat/gui-app** | `gui_app.py`, `src/gui/` | All other paths | GUI layer |
,

## 2. Shared Conflict Zones

The following files are identified as high-risk areas where multiple branches may require modifications:

1.  **`src/steps/step5_render.py`**: Shared between `feat/subtitle-effects` and `feat/visual-effects` for rendering logic integration.

## 3. Rules of Engagement

1. **Strict Scoping**: Developers must only modify files within their branch's allowed paths.
2. **Conflict Coordination**: Any changes to shared zones (e.g., `step5_render.py`) must be communicated between the respective branch owners.
3. **Forbidden Paths**: Modifications to forbidden paths will be rejected during code review unless explicitly justified and approved.
