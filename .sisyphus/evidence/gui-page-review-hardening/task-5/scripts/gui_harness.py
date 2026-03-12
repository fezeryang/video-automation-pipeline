#!/usr/bin/env python3
"""
Reusable GUI QA Harness for Tasks 6-13
Provides deterministic capture, resize, geometry dump, and verification commands.
"""
import sys
import json
from pathlib import Path
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer, Qt

# Ensure project path in sys.path
# Ensure project path in sys.path (6 levels up: scripts -> task-5 -> evidence -> gui-page-review-hardening -> .sisyphus -> root)
APP_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent.parent
sys.path.insert(0, str(APP_DIR))

from src.gui.app import VideoAutomationApp


class GUIHarness:
    """Deterministic GUI test harness with reusable commands"""
    
    def __init__(self, width=1200, height=820):
        """Initialize harness with target window size"""
        self.app = QApplication(sys.argv)
        self.window = VideoAutomationApp()
        self.target_width = width
        self.target_height = height
        self.evidence_data = {}
    
    def setup_window(self, populate_sample=True):
        """Setup and show window at target size"""
        self.window.resize(self.target_width, self.target_height)
        self.window.show()
        
        if populate_sample:
            self.window._pdf_path_edit.setText(str(APP_DIR / "input" / "source.pdf"))
            self.window._project_name_edit.setText("harness_test_project")
    
    def capture_screenshot(self, output_path, delay_ms=500):
        """Capture screenshot with render delay"""
        def take_screenshot():
            self.window.grab().save(str(output_path))
            print(f"✓ Screenshot saved: {output_path}")
            self._record_geometry()
            self.app.quit()
        
        QTimer.singleShot(delay_ms, take_screenshot)
        self.app.exec_()
    
    def _record_geometry(self):
        """Record actual window and critical widget geometry"""
        actual = self.window.size()
        self.evidence_data['window'] = {
            'requested': {'width': self.target_width, 'height': self.target_height},
            'actual': {'width': actual.width(), 'height': actual.height()}
        }
        
        # Capture critical control geometry
        # Capture critical control geometry (using actual widget names from src/gui/app.py)
        controls = {
            'pdf_path_edit': self.window._pdf_path_edit,
            'project_name_edit': self.window._project_name_edit,
            'btn_start': self.window._btn_start,
            'btn_stop': self.window._btn_stop,
        }
        
        self.evidence_data['controls'] = {}
        for name, widget in controls.items():
            if widget:
                geom = widget.geometry()
                self.evidence_data['controls'][name] = {
                    'x': geom.x(),
                    'y': geom.y(),
                    'width': geom.width(),
                    'height': geom.height(),
                    'visible': widget.isVisible(),
                    'enabled': widget.isEnabled()
                }
    
    def dump_geometry(self, output_path):
        """Dump window and widget geometry to JSON"""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        def dump_and_quit():
            self._record_geometry()
            with open(output_path, 'w') as f:
                json.dump(self.evidence_data, f, indent=2)
            print(f"✓ Geometry dumped: {output_path}")
            self.app.quit()
        
        QTimer.singleShot(500, dump_and_quit)
        self.app.exec_()
    
    def verify_minimum_bounds(self, min_button_width=60, min_button_height=28):
        """Verify critical controls meet minimum readable bounds"""
        def verify_and_quit():
            self._record_geometry()
            failures = []
            
            for name, data in self.evidence_data.get('controls', {}).items():
                if 'btn' in name:
                    if data['width'] < min_button_width:
                        failures.append(f"{name}: width {data['width']} < {min_button_width}")
                    if data['height'] < min_button_height:
                        failures.append(f"{name}: height {data['height']} < {min_button_height}")
                    if not data['visible']:
                        failures.append(f"{name}: not visible")
            
            if failures:
                print("✗ Geometry verification FAILED:")
                for failure in failures:
                    print(f"  - {failure}")
                sys.exit(1)
            else:
                print("✓ All controls meet minimum bounds")
            
            self.app.quit()
        
        QTimer.singleShot(500, verify_and_quit)
        self.app.exec_()


def main():
    """CLI entry point for harness commands"""
    import argparse
    
    parser = argparse.ArgumentParser(description='GUI QA Harness')
    parser.add_argument('command', choices=['capture', 'geometry', 'verify'],
                        help='Command to run')
    parser.add_argument('--width', type=int, default=1200,
                        help='Target window width')
    parser.add_argument('--height', type=int, default=820,
                        help='Target window height')
    parser.add_argument('--output', type=str, required=True,
                        help='Output file path')
    parser.add_argument('--min-button-width', type=int, default=60,
                        help='Minimum button width for verification')
    parser.add_argument('--min-button-height', type=int, default=28,
                        help='Minimum button height for verification')
    
    args = parser.parse_args()
    
    harness = GUIHarness(width=args.width, height=args.height)
    harness.setup_window()
    
    if args.command == 'capture':
        harness.capture_screenshot(args.output)
    elif args.command == 'geometry':
        harness.dump_geometry(args.output)
    elif args.command == 'verify':
        harness.verify_minimum_bounds(
            min_button_width=args.min_button_width,
            min_button_height=args.min_button_height
        )


if __name__ == "__main__":
    main()
