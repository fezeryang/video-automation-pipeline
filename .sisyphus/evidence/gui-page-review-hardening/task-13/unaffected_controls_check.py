#!/usr/bin/env python3
"""
Task 13: Non-Regression Spot-Check for Unaffected UI Controls

Validates that status bar, progress bar, tab headers, and result button row
remain sane after layout/contrast hardening changes from T6/T7.
"""
import sys
import json
from pathlib import Path
from datetime import datetime

# Path resolution (7 levels up: task-13 -> evidence -> gui-page-review-hardening -> .sisyphus -> root)
SCRIPT_DIR = Path(__file__).resolve().parent
APP_DIR = SCRIPT_DIR.parent.parent.parent.parent
sys.path.insert(0, str(APP_DIR))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

from src.gui.app import VideoAutomationApp


class UnaffectedControlsChecker:
    """Check unaffected controls for regression after T6/T7 hardening"""
    
    def __init__(self, width=1200, height=820):
        self.app = QApplication(sys.argv)
        self.window = VideoAutomationApp()
        self.target_width = width
        self.target_height = height
        self.results = {
            'timestamp': datetime.now().isoformat(),
            'target_size': {'width': width, 'height': height},
            'controls': {},
            'issues': [],
            'summary': ''
        }
    
    def setup_window(self):
        """Setup and show window at target size"""
        self.window.resize(self.target_width, self.target_height)
        self.window.show()
        # Populate sample data to trigger normal layout
        self.window._pdf_path_edit.setText(str(APP_DIR / "input" / "source.pdf"))
        self.window._project_name_edit.setText("test_project")
    
    def check_controls(self):
        """Check all unaffected controls for geometry and visibility"""
        # Status bar
        status_bar = self.window.statusBar()
        if status_bar:
            geom = status_bar.geometry()
            self.results['controls']['status_bar'] = {
                'x': geom.x(),
                'y': geom.y(),
                'width': geom.width(),
                'height': geom.height(),
                'visible': status_bar.isVisible(),
                'message': status_bar.currentMessage(),
                'check': 'PASS' if geom.height() >= 20 and geom.width() > 0 else 'FAIL'
            }
            if self.results['controls']['status_bar']['check'] == 'FAIL':
                self.results['issues'].append({
                    'control': 'status_bar',
                    'severity': 'medium',
                    'description': f'Status bar has unusual geometry: {geom.width()}x{geom.height()}'
                })
        
        # Progress bar
        progress_bar = self.window._progress_bar
        if progress_bar:
            geom = progress_bar.geometry()
            self.results['controls']['progress_bar'] = {
                'x': geom.x(),
                'y': geom.y(),
                'width': geom.width(),
                'height': geom.height(),
                'visible': progress_bar.isVisible(),
                'fixed_height': 8,  # Expected from app.py:427
                'check': 'PASS' if geom.height() == 8 and geom.width() > 100 else 'FAIL'
            }
            if self.results['controls']['progress_bar']['check'] == 'FAIL':
                self.results['issues'].append({
                    'control': 'progress_bar',
                    'severity': 'medium',
                    'description': f'Progress bar deviated from expected 8px height: {geom.height()}'
                })
        
        # Tab widget (find in hierarchy)
        tab_widget = None
        for child in self.window.findChildren(self.window.__class__.__bases__[0]):
            pass  # Initial scan
        
        # Find QTabWidget directly
        from PyQt5.QtWidgets import QTabWidget
        tab_widgets = self.window.findChildren(QTabWidget)
        if tab_widgets:
            tab_widget = tab_widgets[0]
            geom = tab_widget.geometry()
            tab_bar = tab_widget.tabBar()
            tab_bar_geom = tab_bar.geometry() if tab_bar else None
            
            self.results['controls']['tab_widget'] = {
                'x': geom.x(),
                'y': geom.y(),
                'width': geom.width(),
                'height': geom.height(),
                'visible': tab_widget.isVisible(),
                'tab_count': tab_widget.count(),
                'current_index': tab_widget.currentIndex(),
                'check': 'PASS' if geom.width() > 200 and tab_widget.count() >= 2 else 'FAIL'
            }
            if tab_bar is not None and tab_bar_geom is not None:
                self.results['controls']['tab_bar'] = {
                    'x': tab_bar_geom.x(),
                    'y': tab_bar_geom.y(),
                    'width': tab_bar_geom.width(),
                    'height': tab_bar_geom.height(),
                    'visible': tab_bar.isVisible(),
                    'check': 'PASS' if tab_bar_geom.height() >= 25 else 'FAIL'
                }
            if self.results['controls']['tab_widget']['check'] == 'FAIL':
                self.results['issues'].append({
                    'control': 'tab_widget',
                    'severity': 'high',
                    'description': f'Tab widget has insufficient width or missing tabs'
                })
        
        # Result button row
        result_buttons = ['_btn_open_video', '_btn_open_folder', '_btn_copy_path']
        for btn_name in result_buttons:
            btn = getattr(self.window, btn_name, None)
            if btn:
                geom = btn.geometry()
                self.results['controls'][btn_name.lstrip('_')] = {
                    'x': geom.x(),
                    'y': geom.y(),
                    'width': geom.width(),
                    'height': geom.height(),
                    'visible': btn.isVisible(),
                    'enabled': btn.isEnabled(),
                    'text': btn.text(),
                    'check': 'PASS' if geom.width() >= 60 and geom.height() >= 28 else 'FAIL'
                }
                if self.results['controls'][btn_name.lstrip('_')]['check'] == 'FAIL':
                    self.results['issues'].append({
                        'control': btn_name,
                        'severity': 'medium',
                        'description': f'{btn_name} button too small: {geom.width()}x{geom.height()}'
                    })
        
        # Check for clipping/overlap
        self._check_overlap()
    
    def _check_overlap(self):
        """Check for control overlap (basic heuristic)"""
        from PyQt5.QtWidgets import QPushButton
        
        buttons = self.window.findChildren(QPushButton)
        visible_buttons = [b for b in buttons if b.isVisible()]
        
        for i, btn1 in enumerate(visible_buttons):
            geom1 = btn1.geometry()
            pos1 = btn1.mapToGlobal(geom1.topLeft())
            rect1 = (pos1.x(), pos1.y(), geom1.width(), geom1.height())
            
            for btn2 in visible_buttons[i+1:]:
                geom2 = btn2.geometry()
                pos2 = btn2.mapToGlobal(geom2.topLeft())
                rect2 = (pos2.x(), pos2.y(), geom2.width(), geom2.height())
                
                # Check overlap
                if (rect1[0] < rect2[0] + rect2[2] and
                    rect1[0] + rect1[2] > rect2[0] and
                    rect1[1] < rect2[1] + rect2[3] and
                    rect1[1] + rect1[3] > rect2[1]):
                    self.results['issues'].append({
                        'control': f'{btn1.objectName()} vs {btn2.objectName()}',
                        'severity': 'high',
                        'description': f'Overlap detected between buttons'
                    })
        
        self.results['overlap_check'] = 'PASS' if not any(
            i['severity'] == 'high' and 'Overlap' in i['description'] 
            for i in self.results['issues']
        ) else 'FAIL'
    
    def capture_screenshot(self, output_path):
        """Capture screenshot of current state"""
        self.window.grab().save(str(output_path))
        print(f"✓ Screenshot saved: {output_path}")
    
    def generate_summary(self):
        """Generate compatibility summary"""
        total_checks = sum(
            1 for c in self.results['controls'].values() 
            if isinstance(c, dict) and 'check' in c
        )
        passed = sum(
            1 for c in self.results['controls'].values() 
            if isinstance(c, dict) and c.get('check') == 'PASS'
        )
        
        self.results['summary'] = {
            'total_controls': total_checks,
            'passed': passed,
            'failed': total_checks - passed,
            'issues_count': len(self.results['issues']),
            'verdict': 'PASS' if passed == total_checks and len(self.results['issues']) == 0 else 'ISSUES_FOUND'
        }
    
    def run(self, output_dir):
        """Run the spot-check"""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        def execute_check():
            try:
                self.check_controls()
                self.generate_summary()
                
                # Save geometry dump
                json_path = output_dir / 'unaffected-geometry.json'
                with open(json_path, 'w') as f:
                    json.dump(self.results, f, indent=2)
                print(f"✓ Geometry dump saved: {json_path}")
                
                # Capture screenshot
                png_path = output_dir / 'unaffected-controls.png'
                self.capture_screenshot(png_path)
                
                # Print summary
                summary = self.results['summary']
                print(f"\n=== Compatibility Summary ===")
                print(f"Controls checked: {summary['total_controls']}")
                print(f"Passed: {summary['passed']}")
                print(f"Failed: {summary['failed']}")
                print(f"Issues found: {summary['issues_count']}")
                print(f"Verdict: {summary['verdict']}")
                
                if self.results['issues']:
                    print(f"\nIssues:")
                    for issue in self.results['issues']:
                        print(f"  [{issue['severity'].upper()}] {issue['control']}: {issue['description']}")
                
                self.app.quit()
                sys.exit(0 if summary['verdict'] == 'PASS' else 1)
                
            except Exception as e:
                print(f"✗ Check failed: {e}")
                self.app.quit()
                sys.exit(2)
        
        QTimer.singleShot(500, execute_check)
        self.app.exec_()


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Task 13: Unaffected Controls Spot-Check')
    parser.add_argument('--width', type=int, default=1200, help='Window width')
    parser.add_argument('--height', type=int, default=820, help='Window height')
    parser.add_argument('--output', type=str, required=True, help='Output directory')
    
    args = parser.parse_args()
    
    checker = UnaffectedControlsChecker(width=args.width, height=args.height)
    checker.setup_window()
    checker.run(args.output)


if __name__ == "__main__":
    main()
