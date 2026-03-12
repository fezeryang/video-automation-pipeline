#!/usr/bin/env python3
"""
Baseline GUI evidence capture script
Captures screenshots at 1200x820 and 1024x700 window sizes
"""
import sys
import os
from pathlib import Path
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

# Ensure project path in sys.path
APP_DIR = Path(__file__).parent.parent.parent.parent.parent
sys.path.insert(0, str(APP_DIR))

from src.gui.app import VideoAutomationApp

def capture_at_size(size_name, width, height):
    """Capture GUI screenshot at specified window size"""
    print(f"\n=== Capturing {size_name} ({width}x{height}) ===")
    
    app = QApplication(sys.argv)
    window = VideoAutomationApp()
    
    # Set exact window size
    window.resize(width, height)
    window.show()
    
    # Populate sample data
    window._pdf_path_edit.setText(str(APP_DIR / "input" / "source.pdf"))
    window._project_name_edit.setText("baseline_test_project")
    
    evidence_dir = Path(".sisyphus/evidence/gui-page-review-hardening/task-1")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    
    def take_screenshot():
        screenshot_path = str(evidence_dir / f"baseline-{size_name}.png")
        window.grab().save(screenshot_path)
        print(f"Screenshot saved: {screenshot_path}")
        
        # Record actual window size
        actual = window.size()
        size_log = evidence_dir / f"baseline-{size_name}-size.txt"
        with open(size_log, 'w') as f:
            f.write(f"Requested: {width}x{height}\n")
            f.write(f"Actual: {actual.width()}x{actual.height()}\n")
        
        app.quit()
    
    # Delay to ensure full render
    QTimer.singleShot(500, take_screenshot)
    app.exec_()
    print(f"✓ {size_name} capture complete\n")

if __name__ == "__main__":
    # Capture standard size
    capture_at_size("1200x820", 1200, 820)
    
    # Capture small size
    capture_at_size("1024x700", 1024, 700)
    
    print("=== All captures complete ===")
