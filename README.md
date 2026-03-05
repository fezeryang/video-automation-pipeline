# 视频自动化生产工作流 (Video Automation Pipeline)

这是一个功能齐全、模块化的 Python 工作流，旨在实现从 PDF 或文本脚本到最终成片的自动化视频生产。其核心特性是 **Segment 化** 和 **增量更新**，当字幕或脚本发生变更时，系统能智能地只重新渲染受影响的视频片段，从而极大地提升了修改和迭代的效率。

## 核心功能

- **全自动流程**: 从 PDF/脚本输入到 `final.mp4` 输出，全程自动化。
- **增量更新**: 修改字幕后，仅需数秒即可重新合成视频，无需全量渲染。
- **模块化设计**: 每个步骤（音频对齐、素材规划、渲染、合成）都解耦为独立模块，易于扩展和维护。
- **LLM 驱动的视觉规划**: 利用大型语言模型（如 GPT-4）为每句字幕自动生成视觉计划（`VisualPlan`），决定画面类型、关键词和镜头运动。
- **灵活的素材策略**: 支持多种素材来源，并按优先级选用：PDF 内嵌图表 > 自有素材库 > AI 生成图片 > 通用模板背景。
- **可配置的构建参数**: 视频画幅、分辨率、TTS 声音、LLM 模型等均可通过命令行参数或配置文件进行设置。
- **健壮的容错机制**: 在素材生成或渲染失败时，会自动降级到备用方案（如通用模板），确保主流程不被中断。

## 系统架构

工作流遵循“数据驱动”的核心理念，以 `manifest.json` 文件作为生产过程的“唯一事实来源 (SSOT)”。

1.  **输入 (Input)**: 可以是一个 PDF 文档，或者一个写好的口播脚本 (`script.md`) 和对应的 TTS 语音 (`voice_full.wav`)。
2.  **音频对齐 (Alignment)**: 将语音和脚本对齐，生成带精确时间戳的 SRT 字幕文件 (`subtitle.srt`)。
3.  **清单生成 (Manifest Generation)**: 将 SRT 文件解析成 `manifest.json`。此文件将视频拆分为多个 `Segment`，每个 `Segment` 包含文本、时间、ID 等元数据。
4.  **视觉规划 (Visual Planning)**: 对每个 `Segment`，调用 LLM 生成 `VisualPlan`，这是一个结构化的 JSON 对象，描述了该片段的画面构成。
5.  **素材执行 (Asset Execution)**: 根据 `VisualPlan`，系统自动去查找或生成（例如使用 DALL-E 3）所需素材。
6.  **分段渲染 (Segment Rendering)**: 使用 FFmpeg 将每个 `Segment` 的素材、音频片段和字幕文本渲染成独立的短视频 (`seg_xxxx.mp4`)。
7.  **拼接合成 (Concatenation)**: 将所有渲染好的 `Segment` 视频按顺序拼接，并混入完整的旁白音轨和背景音乐，最终输出 `final.mp4`。

### 增量更新机制

当用户修改了字幕并重新生成 SRT 文件后，增量构建脚本 (`build_incremental.py`) 会：

1.  生成一份新的 `manifest.json`。
2.  与旧的 `manifest.json`进行 **Diff**，找出 `added`（新增）、`removed`（删除）、`changed`（变更）和 `unchanged`（未变）的 `Segment`。
3.  对于 `unchanged` 的 `Segment`，直接复用其已有的视频片段和素材。
4.  只对 `added` 和 `changed` 的 `Segment` 重新执行视觉规划、素材获取和渲染步骤。
5.  最后，重新拼接所有视频片段，快速生成最终视频。

## 如何使用

### 环境要求

- Python 3.10+
- FFmpeg
- Poppler (`pdftotext`, `pdfimages`)
- OpenAI API Key (需要配置环境变量 `OPENAI_API_KEY`)

### 安装依赖

```bash
sudo pip3 install -r requirements.txt
```
*(注：`requirements.txt` 文件尚未创建，但已包含必要的库如 `openai`, `openai-whisper`, `Pillow` 等)*

### 1. 初始化项目

首先，使用 `init_project.py` 脚本创建一个新的项目目录。

```bash
# 创建一个名为 'my_first_video' 的项目，画幅为 9:16
python3.11 init_project.py --name my_first_video --base-dir ./projects
```

这会生成一个包含标准目录结构和配置文件的项目文件夹 `projects/my_first_video`。

### 2. 准备输入文件

进入项目 `input` 目录 (`projects/my_first_video/input/`)，准备以下文件：

- **`script.md`**: 你的口播脚本，每句话占一行。
- **`voice_full.wav` 或 `voice_full.mp3`**: 与脚本内容匹配的完整旁白音频。

如果你想从 PDF 开始，只需将 PDF 文件放入 `input` 目录。

### 3. 执行构建

#### 全量构建 (首次运行)

```bash
# 从脚本和音频开始构建
python3.11 build.py --project ./projects/my_first_video

# 或者，从 PDF 开始全自动构建（将自动生成脚本和语音）
python3.11 build.py --project ./projects/my_first_video --from-pdf ./projects/my_first_video/input/your_doc.pdf

# 使用本地 Whisper 模型进行语音转写（更快，但可能需要 GPU）
python3.11 build.py --project ./projects/my_first_video --local-whisper
```

构建成功后，最终视频会出现在 `render/final.mp4`。

#### 增量更新 (修改字幕后)

1.  打开 `build/subtitle.srt` 文件，手动修改你想要的字幕文本或时间。
2.  运行增量构建脚本：

```bash
python3.11 build_incremental.py --project ./projects/my_first_video
```

系统将自动检测变更并只重新渲染必要的片段，然后在几秒钟内完成最终视频的合成。

## 目录结构

```
video_pipeline/
├── build.py                # 全量构建入口
├── build_incremental.py    # 增量构建入口
├── init_project.py         # 项目初始化脚本
├── README.md               # 本文档
├── projects/
│   └── demo/               # 示例项目
│       ├── input/
│       ├── build/
│       ├── render/
│       └── ...
└── src/
    ├── core/               # 核心模型、配置、Diff引擎
    ├── steps/              # 各构建步骤的实现
    └── utils/              # 日志、SRT处理等工具
```
