import sys
import os
import time
from pathlib import Path
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

# 确保项目路径在 sys.path 中
APP_DIR = Path(__file__).parent
sys.path.insert(0, str(APP_DIR))

from src.gui.app import VideoAutomationApp

def run_test():
    print("Starting app...")
    app = QApplication(sys.argv)
    print("App created")
    window = VideoAutomationApp()
    print("Window created")
    window.show()
    print("Window shown")

    # 模拟用户输入
    window._pdf_path_edit.setText(str(APP_DIR / "input" / "source.pdf"))
    window._project_name_edit.setText("test_gui_project")
    
    # Mock the worker thread's run method to simulate success
    def mock_run(self):
        print("Worker thread started")
        self.step_signal.emit(0, "active")
        self.progress_signal.emit("抽取 PDF 文本...")
        time.sleep(0.1)
        self.step_signal.emit(0, "done")
        self.percent_signal.emit(10)
        
        self.step_signal.emit(1, "active")
        self.progress_signal.emit("DeepSeek 生成脚本...")
        time.sleep(0.1)
        self.step_signal.emit(1, "done")
        self.percent_signal.emit(20)
        
        self.step_signal.emit(2, "active")
        self.progress_signal.emit("ElevenLabs TTS 语音...")
        time.sleep(0.1)
        self.step_signal.emit(2, "done")
        self.percent_signal.emit(32)
        
        self.step_signal.emit(3, "active")
        self.progress_signal.emit("Whisper 字幕对齐...")
        time.sleep(0.1)
        self.step_signal.emit(3, "done")
        self.percent_signal.emit(45)
        
        self.step_signal.emit(4, "active")
        self.progress_signal.emit("生成 Manifest...")
        time.sleep(0.1)
        self.step_signal.emit(4, "done")
        self.percent_signal.emit(55)
        
        self.step_signal.emit(5, "active")
        self.progress_signal.emit("DeepSeek 生成 Visual Plan...")
        time.sleep(0.1)
        self.step_signal.emit(5, "done")
        self.percent_signal.emit(65)
        
        self.step_signal.emit(6, "active")
        self.progress_signal.emit("素材处理...")
        time.sleep(0.1)
        self.step_signal.emit(6, "done")
        self.percent_signal.emit(72)
        
        self.step_signal.emit(7, "active")
        self.progress_signal.emit("FFmpeg 分段渲染...")
        time.sleep(0.1)
        self.step_signal.emit(7, "done")
        self.percent_signal.emit(90)
        
        self.step_signal.emit(8, "active")
        self.progress_signal.emit("拼接合成 final.mp4...")
        time.sleep(0.1)
        self.step_signal.emit(8, "done")
        self.percent_signal.emit(100)
        
        self.finished_signal.emit(True, str(APP_DIR / "projects" / "test_gui_project" / "render" / "final.mp4"))
        print("Worker thread finished")

    from src.gui.worker import WorkerThread
    WorkerThread.run = mock_run

    # 触发构建
    print("Starting build...")
    window._start_build()
    
    # 截图
    def take_screenshot():
        print("Taking screenshot...")
        evidence_dir = Path(".sisyphus/evidence/branch-expansion")
        evidence_dir.mkdir(parents=True, exist_ok=True)
        screenshot_path = str(evidence_dir / "task-12-gui-pass.png")
        window.grab().save(screenshot_path)
        print(f"Screenshot saved to {screenshot_path}")
        os._exit(0)

    QTimer.singleShot(2000, take_screenshot)
    print("Entering event loop...")
    app.exec_()

if __name__ == "__main__":
    run_test()
