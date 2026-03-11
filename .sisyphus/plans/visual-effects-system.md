# 视频自动化流水线 - 视觉特效系统 (Visual Effects System)

## TL;DR

> **Quick Summary**: 为视频自动化流水线添加完整的视觉特效子系统，包括动态贴纸(GIF/Lottie)、文字动画、转场效果，以及基于情感分析的 AI 智能推荐功能。
> 
> **Deliverables**:
> - 动态贴纸渲染系统 (GIF + Lottie 支持)
> - 文字动画效果 (fade, slide, scale 三种预设)
> - 片段转场效果 (8 种 xfade 预设)
> - 内置素材库 (40-50 项)
> - Tenor API 集成 + 降级策略
> - LLM 情感推荐引擎
> - GUI 效果面板 + 静态预览
> 
> **Estimated Effort**: Medium (2-3 weeks)
> **Parallel Execution**: YES - 3 waves
> **Critical Path**: Task 1 → Task 4 → Task 8 → Task 12 → Task 15 → F1-F4

---

## Context

### Original Request
用户希望对 video-automation-pipeline 仓库进行二次开发，添加类似剪映的贴纸、动画、转场等视觉特效功能。

### Interview Summary
**Key Discussions**:
- 视觉效果范围: 动态贴纸 (GIF/Lottie) + 文字动画 + 片段转场
- AI 智能推荐: LLM 基于内容情感推荐效果，用户可确认/修改
- 素材来源: 内置基础包 (40-50项) + Tenor API 集成
- UI 交互: AI 建议 + 确认模式，静态帧预览
- 效果密度: 高密度 (80%+ 段落)
- 性能预算: 2x 渲染时间可接受
- 故障处理: Tenor API 不可用时降级到内置素材

**Research Findings**:
- OverlayItem 数据模型已存在但 FFmpeg 命令未实现 — 完美扩展点
- FFmpeg 原生支持: drawtext 动画表达式, overlay 叠加, xfade 50+ 转场
- pylottie-convert 推荐用于 Lottie 渲染 (rlottie 后端)
- 文字动画需注意 CJK 字体支持和 fontcolor_expr 格式

### Metis Review
**Identified Gaps** (addressed):
- 性能预算未定义 → 已确认 2x 可接受
- 效果密度未明确 → 已确认 80%+ 高密度
- AI 推荐依据不清 → 已确认基于情感色彩
- API 故障处理策略 → 已确认降级到内置素材
- FFmpeg 滤镜语法转义 → 纳入技术任务
- CJK 字体验证 → 纳入 Phase 1 验证任务

---

## Work Objectives

### Core Objective
构建一个可扩展的视觉特效子系统，支持 AI 智能推荐 + 用户确认的交互模式，无缝集成到现有渲染流水线中。

### Concrete Deliverables
- `src/effects/` 新模块目录
- `src/effects/stickers.py` 贴纸渲染引擎
- `src/effects/text_animations.py` 文字动画引擎
- `src/effects/transitions.py` 转场效果引擎
- `src/effects/tenor_client.py` Tenor API 客户端
- `src/effects/recommendation.py` LLM 推荐引擎
- `assets/builtin_library/` 内置素材库
- GUI 效果配置面板 + 预览功能
- 完整测试套件 (TDD)

### Definition of Done
- [x] `pytest tests/test_effects/` 全部通过
- [x] 中文字幕视频能正常添加效果并渲染 (`测试文字动画` 不乱码)
- [x] Tenor API 故障时自动降级到内置素材
- [x] 渲染时间不超过基线 2 倍
- [x] GUI 静态预览在 <1s 内生成

### Must Have
- [x] GIF 叠加渲染 (透明度支持)
- [x] Lottie 转 PNG 序列并叠加
- [x] 3 种文字动画预设 (fade, slide, scale)
- [x] 8 种转场预设 (fade, dissolve, wipeleft 等)
- [x] LLM 情感分析推荐
- [x] Tenor API 搜索 + 缓存
- [x] 内置素材库 40-50 项
- [x] 静态帧预览
- [x] 用户确认/修改界面
### Must NOT Have (Guardrails)
- ❌ 超过 5 个叠加层/段落 (FFmpeg 复杂度限制)
- ❌ 处理 >10MB 的 GIF (内存安全)
- ❌ 超过 1920x1080 的素材分辨率
- ❌ 硬编码字体路径 (可移植性)
- ❌ 自动应用效果无需用户确认
- ❌ 修改 step1/step2 现有逻辑
- ❌ 超过 2x 基线渲染时间
- ❌ 用户自定义上传 (MVP 后期功能)
- ❌ 实时视频预览 (只做静态帧)
- ❌ 超过 3 种文字动画类型
- ❌ 超过 8 种转场类型

---

## Verification Strategy

> **ZERO HUMAN INTERVENTION** — ALL verification is agent-executed. No exceptions.

### Test Decision
- **Infrastructure exists**: YES
- **Automated tests**: TDD (RED → GREEN → REFACTOR)
- **Framework**: pytest
- **If TDD**: Each task follows RED (failing test) → GREEN (minimal impl) → REFACTOR

### QA Policy
Every task MUST include agent-executed QA scenarios.
Evidence saved to `.sisyphus/evidence/task-{N}-{scenario-slug}.{ext}`.

- **渲染效果验证**: Use Bash (ffprobe/ffmpeg) — 检查滤镜链、输出文件
- **GUI 预览验证**: Use Playwright (如果是 Web) 或 tmux + 截图 (PyQt5)
- **API 集成验证**: Use Bash (curl) — 测试 Tenor API 响应
- **性能验证**: Use Bash (time command) — 基准测试

---

## Execution Strategy

### Parallel Execution Waves

> Maximize throughput by grouping independent tasks into parallel waves.
> Target: 5-8 tasks per wave.

```
Wave 1 (Foundation — can start immediately):
├── Task 1: 基准性能测试 + CJK 字体验证 [quick]
├── Task 2: 效果数据模型设计 (扩展 OverlayItem) [quick]
├── Task 3: 内置素材库目录结构 + 初始素材 [quick]
├── Task 4: Tenor API 客户端 + 缓存 [unspecified-high]
├── Task 5: pylottie-convert PoC 验证 [quick]
└── Task 6: LLM 推荐 prompt 设计 [quick]

Wave 2 (Core Implementation — after Wave 1):
├── Task 7: GIF 贴纸渲染引擎 (depends: 2, 3) [deep]
├── Task 8: Lottie 贴纸渲染引擎 (depends: 2, 5) [deep]
├── Task 9: 文字动画渲染引擎 (depends: 2) [deep]
├── Task 10: 转场效果引擎 (depends: 2) [deep]
├── Task 11: LLM 情感推荐引擎 (depends: 6) [deep]
└── Task 12: Tenor 集成 + 降级策略 (depends: 3, 4) [unspecified-high]

Wave 3 (Integration — after Wave 2):
├── Task 13: step5_render.py 集成 (depends: 7, 8, 9) [deep]
├── Task 14: step6_concat.py 转场集成 (depends: 10) [deep]
├── Task 15: step3_visual_plan.py 推荐集成 (depends: 11) [deep]
├── Task 16: GUI 效果面板 (depends: 13, 14, 15) [visual-engineering]
└── Task 17: 静态预览生成器 (depends: 13) [unspecified-high]

Wave FINAL (Verification — after ALL tasks):
├── Task F1: Plan compliance audit [oracle]
├── Task F2: Code quality review [unspecified-high]
├── Task F3: End-to-end QA [deep]
└── Task F4: Scope fidelity check [deep]

Critical Path: Task 1 → Task 4 → Task 12 → Task 13 → Task 16 → F1-F4
Parallel Speedup: ~60% faster than sequential
Max Concurrent: 6 (Wave 1 & 2)
```

### Dependency Matrix

| Task | Depends On | Blocks | Wave |
|------|------------|--------|------|
| 1 | — | 7, 8, 9 | 1 |
| 2 | — | 7, 8, 9, 10 | 1 |
| 3 | — | 7, 12 | 1 |
| 4 | — | 12 | 1 |
| 5 | — | 8 | 1 |
| 6 | — | 11 | 1 |
| 7 | 2, 3 | 13 | 2 |
| 8 | 2, 5 | 13 | 2 |
| 9 | 2 | 13 | 2 |
| 10 | 2 | 14 | 2 |
| 11 | 6 | 15 | 2 |
| 12 | 3, 4 | 16 | 2 |
| 13 | 7, 8, 9 | 16, 17 | 3 |
| 14 | 10 | 16 | 3 |
| 15 | 11 | 16 | 3 |
| 16 | 13, 14, 15 | F1-F4 | 3 |
| 17 | 13 | F1-F4 | 3 |

### Agent Dispatch Summary

- **Wave 1**: 6 tasks — T1,3,5,6 → `quick`, T2 → `quick`, T4 → `unspecified-high`
- **Wave 2**: 6 tasks — T7,8,9,10,11 → `deep`, T12 → `unspecified-high`
- **Wave 3**: 5 tasks — T13,14,15 → `deep`, T16 → `visual-engineering`, T17 → `unspecified-high`
- **FINAL**: 4 tasks — F1 → `oracle`, F2,F3,F4 → `deep`/`unspecified-high`

---

## TODOs

> Implementation + Test = ONE Task. Never separate.
> EVERY task MUST have: Recommended Agent Profile + Parallelization info + QA Scenarios.

---
- [x] 1. **基准性能测试 + CJK 字体验证**
- [x] 2. **效果数据模型设计 (扩展 OverlayItem)**
- [x] 3. **内置素材库目录结构 + 初始素材**
- [x] 4. **Tenor API 客户端 + 缓存**
- [x] 5. **pylottie-convert PoC 验证**
- [x] 6. **LLM 推荐 prompt 设计**
- [x] 7. **GIF 贴纸渲染引擎**
- [x] 8. **Lottie 贴纸渲染引擎**
- [x] 9. **文字动画渲染引擎**
- [x] 10. **转场效果引擎**
- [x] 11. **LLM 情感推荐引擎**
- [x] 12. **Tenor 集成 + 降级策略**
- [x] 13. **step5_render.py 集成**
- [x] 14. **step6_concat.py 转场集成**
- [x] 16. **GUI 效果面板**
- [x] 17. **静态预览生成器**

  **What to do**:
  - 创建 `src/effects/preview_generator.py`
  - 实现单帧静态预览 (取视频中间帧)
  - 叠加效果预览 (贴纸位置、文字)
  - 优化生成速度 (<1s)
  - 缓存预览结果

  **Must NOT do**:
  - 生成视频预览 (只做静态帧)
  - 预览生成超过 1 秒

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: 图像处理、性能优化
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3 (with Tasks 13, 14, 15)
  - **Blocks**: Task 16
  - **Blocked By**: Task 13

  **References**:
  - `src/steps/step5_render.py` - FFmpeg 使用模式
  - FFmpeg single frame: `ffmpeg -ss TIME -i INPUT -frames:v 1 OUTPUT.png`

  - [x] Test file: `tests/test_effects/test_preview_generator.py`
- [x] `pytest tests/test_effects/test_preview_generator.py` → PASS
- [x] 预览图正确显示贴纸位置
- [x] 预览图包含文字动画起始状态
- [x] 生成时间 <1s
  #VQ|
#WQ|
#WW|  **QA Scenarios**:
#MW|
#PR|
#KY|
#ZR|
  #XQ|
#WQ|
- [x] 预览图正确显示贴纸位置
- [x] 预览图包含文字动画起始状态
- [x] 预览图正确显示贴纸位置
- [x] 预览图包含文字动画起始状态
- [x] 生成时间 <1s
#RY|
- [x] 预览图正确显示贴纸位置
- [x] 预览图包含文字动画起始状态
- [x] 预览图正确显示贴纸位置
- [x] 预览图包含文字动画起始状态
- [x] 预览图正确显示贴纸位置
- [x] 预览图包含文字动画起始状态
- [x] 预览图正确显示贴纸位置
- [x] 预览图包含文字动画起始状态
- [x] 预览图正确显示贴纸位置
- [x] 预览图包含文字动画起始状态
- [x] 预览图正确显示贴纸位置
- [x] 预览图包含文字动画起始状态
- [x] 生成时间 <1s
  - [x] 预览图正确显示贴纸位置
  - [x] 预览图包含文字动画起始状态
  - [x] 生成时间 <1s

  **QA Scenarios**:
  ```
  Scenario: 预览生成性能
    Tool: Bash (time + python)
    Steps:
      1. time python -c "from src.effects.preview_generator import generate_preview; generate_preview(segment, effect_plan)"
    Expected Result: real time < 1.0s
    Evidence: .sisyphus/evidence/task-17-preview-timing.txt

  Scenario: 预览内容验证
    Tool: Bash (python)
    Steps:
      1. 生成包含贴纸的预览
      2. 验证预览图中贴纸位置正确
    Expected Result: 预览图清晰，贴纸在正确位置
    Evidence: .sisyphus/evidence/task-17-preview-content.png
  ```

  **Commit**: YES (Wave 3 final commit)
  - Message: `feat(effects): integrate with pipeline steps + GUI panel`
  - Files: `src/steps/step5_render.py`, `src/steps/step6_concat.py`, `src/steps/step3_visual_plan.py`, `gui_app.py`, `src/effects/preview_generator.py`

---

## Final Verification Wave (MANDATORY — after ALL implementation tasks)

> 4 review agents run in PARALLEL. ALL must APPROVE. Rejection → fix → re-run.

- [x] F1. **Plan Compliance Audit** — `oracle`
- [x] F2. **Code Quality Review** — `unspecified-high`
- [x] F3. **End-to-End QA** — `deep`
- [x] F4. **Scope Fidelity Check** — `deep`
  For each task: read "What to do", read actual implementation. Verify 1:1 — everything in spec was built (no missing), nothing beyond spec was built (no creep). Check "Must NOT Have" compliance. Flag unaccounted changes.
  Output: `Tasks [N/N compliant] | Creep [CLEAN/N issues] | Unaccounted [CLEAN/N files] | VERDICT`

---

## Commit Strategy

| Wave | Commit Message | Files |
|------|---------------|-------|
| 1 | `feat(effects): add foundation - models, tenor client, lottie poc` | src/effects/, assets/ |
| 2 | `feat(effects): implement rendering engines - stickers, text, transitions` | src/effects/*.py |
| 3 | `feat(effects): integrate with pipeline steps + GUI panel` | src/steps/, gui_app.py |
| FINAL | `test(effects): add comprehensive test suite` | tests/test_effects/ |

---

## Success Criteria

### Verification Commands
```bash
# All tests pass
pytest tests/test_effects/ -v  # Expected: all PASSED

# Chinese text renders correctly
ffprobe render/final.mp4 2>&1 | grep drawtext  # Expected: filter present

# Performance within budget
time python build.py --project projects/demo --enable-effects
# Expected: < 2x baseline time

# Static preview generated
ls render/preview_*.png  # Expected: preview files exist
```

### Final Checklist
- [x] 所有 "Must Have" 功能已实现
- [x] 所有 "Must NOT Have" 限制已遵守
- [x] pytest 测试全部通过
- [x] 中文视频渲染正常
- [x] Tenor API 降级策略有效
- [x] 性能在 2x 预算内
- [x] GUI 预览功能可用
