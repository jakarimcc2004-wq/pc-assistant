import os
import sys
import shutil
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime

import psutil
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QSize
from PyQt6.QtGui import QIcon, QFont, QAction
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QListWidget, QListWidgetItem, QStackedWidget,
    QTextEdit, QFrame, QProgressBar, QMessageBox, QSpacerItem, QSizePolicy,
    QCheckBox, QToolBar
)

# ---------------------------
# Utility / system functions
# ---------------------------

KILL_PROCESSES = [
    "Discord.exe",
    "steam.exe",
    "EpicGamesLauncher.exe",
    "chrome.exe",
    "opera.exe",
    "msedge.exe",
    "OneDrive.exe",
    "Spotify.exe",
]

FIVEM_DEFAULT_CACHE = str(
    Path(os.getenv("LOCALAPPDATA", "")) / "FiveM" / "FiveM.app" / "data"
)


def run_command(cmd):
    try:
        completed = subprocess.run(
            cmd, shell=True, capture_output=True, text=True
        )
        return completed.returncode, completed.stdout.strip(), completed.stderr.strip()
    except Exception as e:
        return -1, "", str(e)


def kill_background_processes(log):
    killed = 0
    for proc in psutil.process_iter(["name", "pid"]):
        try:
            name = proc.info["name"]
            if name in KILL_PROCESSES:
                proc.kill()
                killed += 1
                log(f"Killed process: {name} (PID {proc.pid})")
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    if killed == 0:
        log("No target background processes found.")
    else:
        log(f"Total processes killed: {killed}")


def set_high_performance_power_plan(log):
    # List power schemes
    code, out, err = run_command("powercfg /L")
    if code != 0:
        log(f"Failed to list power plans: {err}")
        return

    high_perf_guid = None
    for line in out.splitlines():
        if "High performance" in line or "Ultimate Performance" in line:
            # Extract GUID between parentheses
            start = line.find("GUID:") + 5
            if start > 4:
                guid = line[start:].split()[0]
                high_perf_guid = guid.strip()
                break

    if not high_perf_guid:
        log("High performance plan not found. You may need to enable it manually.")
        return

    code, out, err = run_command(f"powercfg /S {high_perf_guid}")
    if code == 0:
        log(f"Switched to High Performance power plan ({high_perf_guid}).")
    else:
        log(f"Failed to switch power plan: {err}")


def clear_temp_files(log):
    temp_dir = tempfile.gettempdir()
    removed = 0
    failed = 0

    for root, dirs, files in os.walk(temp_dir):
        for name in files:
            path = os.path.join(root, name)
            try:
                os.remove(path)
                removed += 1
            except Exception:
                failed += 1
        for name in dirs:
            path = os.path.join(root, name)
            try:
                shutil.rmtree(path, ignore_errors=True)
            except Exception:
                failed += 1

    log(f"Temp cleanup complete. Removed ~{removed} items, {failed} failed.")


def clear_fivem_cache(log, cache_path):
    if not cache_path or not os.path.exists(cache_path):
        log("FiveM cache path not found or invalid.")
        return

    removed = 0
    for item in os.listdir(cache_path):
        full = os.path.join(cache_path, item)
        try:
            if os.path.isfile(full) or os.path.islink(full):
                os.remove(full)
            else:
                shutil.rmtree(full, ignore_errors=True)
            removed += 1
        except Exception as e:
            log(f"Failed to remove {full}: {e}")

    log(f"FiveM cache cleanup complete. Removed {removed} items from {cache_path}.")


# ---------------------------
# UI Components
# ---------------------------

class StatusBadge(QLabel):
    def __init__(self, text, color="#4CAF50"):
        super().__init__(text)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {color};
                color: white;
                border-radius: 10px;
                padding: 4px 10px;
                font-weight: 600;
            }}
        """)


class SectionCard(QFrame):
    def __init__(self, title, subtitle=None):
        super().__init__()
        self.setObjectName("SectionCard")
        self.setStyleSheet("""
            QFrame#SectionCard {
                background-color: #1E1E1E;
                border-radius: 12px;
                border: 1px solid #333333;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(6)

        title_label = QLabel(title)
        title_label.setStyleSheet("color: white; font-size: 16px; font-weight: 600;")
        layout.addWidget(title_label)

        if subtitle:
            sub_label = QLabel(subtitle)
            sub_label.setStyleSheet("color: #AAAAAA; font-size: 12px;")
            sub_label.setWordWrap(True)
            layout.addWidget(sub_label)

        self.body_layout = layout


class LogConsole(QTextEdit):
    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.setStyleSheet("""
            QTextEdit {
                background-color: #111111;
                color: #DDDDDD;
                border-radius: 8px;
                border: 1px solid #333333;
                font-family: Consolas, monospace;
                font-size: 11px;
            }
        """)

    def log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.append(f"[{timestamp}] {message}")


# ---------------------------
# Main Window
# ---------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("FiveM Performance Hub")
        self.resize(1100, 700)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #121212;
            }
            QListWidget {
                background-color: #181818;
                color: #DDDDDD;
                border: none;
            }
            QListWidget::item {
                padding: 12px;
            }
            QListWidget::item:selected {
                background-color: #2D7DFF;
                color: white;
                border-radius: 6px;
            }
            QPushButton {
                background-color: #2D7DFF;
                color: white;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #3E8BFF;
            }
            QPushButton:pressed {
                background-color: #1F5FCC;
            }
            QLabel {
                color: #DDDDDD;
            }
        """)

        self.log_console = LogConsole()
        self.fivem_cache_path = FIVEM_DEFAULT_CACHE

        self._init_ui()

    def _init_ui(self):
        central = QWidget()
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Sidebar
        self.sidebar = QListWidget()
        self.sidebar.setFixedWidth(200)
        self.sidebar.addItem(self._make_nav_item("Dashboard"))
        self.sidebar.addItem(self._make_nav_item("Optimize"))
        self.sidebar.addItem(self._make_nav_item("Cleanup"))
        self.sidebar.addItem(self._make_nav_item("FiveM"))
        self.sidebar.currentRowChanged.connect(self._on_nav_changed)

        # Stacked pages
        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_dashboard_page())
        self.pages.addWidget(self._build_optimize_page())
        self.pages.addWidget(self._build_cleanup_page())
        self.pages.addWidget(self._build_fivem_page())

        root_layout.addWidget(self.sidebar)
        root_layout.addWidget(self.pages, 1)

        self.setCentralWidget(central)

        # Toolbar
        toolbar = QToolBar("Main")
        toolbar.setIconSize(QSize(16, 16))
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, toolbar)

        refresh_action = QAction("Quick Status Refresh", self)
        refresh_action.triggered.connect(self.refresh_status)
        toolbar.addAction(refresh_action)

        self.status_label = QLabel("Ready.")
        self.statusBar().addWidget(self.status_label)

        self.sidebar.setCurrentRow(0)

    def _make_nav_item(self, text):
        item = QListWidgetItem(text)
        item.setSizeHint(QSize(180, 40))
        return item

    # ---------------------------
    # Pages
    # ---------------------------

    def _build_dashboard_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("FiveM Performance Hub")
        title.setStyleSheet("color: white; font-size: 22px; font-weight: 700;")
        layout.addWidget(title)

        subtitle = QLabel("One place to prep your PC for smooth FiveM sessions.")
        subtitle.setStyleSheet("color: #AAAAAA;")
        layout.addWidget(subtitle)

        # Status row
        status_row = QHBoxLayout()
        self.badge_perf = StatusBadge("Performance: Unknown", "#555555")
        self.badge_temp = StatusBadge("Temp: Not checked", "#555555")
        self.badge_net = StatusBadge("Network: Not tested", "#555555")

        status_row.addWidget(self.badge_perf)
        status_row.addWidget(self.badge_temp)
        status_row.addWidget(self.badge_net)
        status_row.addStretch()
        layout.addLayout(status_row)

        # Cards
        cards_row = QHBoxLayout()

        card1 = SectionCard("Quick Start", "Run a full optimization before launching FiveM.")
        btn_full_opt = QPushButton("Run Full Optimization")
        btn_full_opt.clicked.connect(self.run_full_optimization)
        card1.body_layout.addWidget(btn_full_opt)
        cards_row.addWidget(card1)

        card2 = SectionCard("Live Log", "See exactly what the app is doing.")
        card2.body_layout.addWidget(self.log_console)
        cards_row.addWidget(card2, 2)

        layout.addLayout(cards_row)

        layout.addStretch()
        return page

    def _build_optimize_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("System Optimization")
        title.setStyleSheet("color: white; font-size: 20px; font-weight: 700;")
        layout.addWidget(title)

        row = QHBoxLayout()

        # Left: actions
        left = QVBoxLayout()

        card_proc = SectionCard("Background Processes", "Close common apps that steal CPU/RAM.")
        btn_kill = QPushButton("Kill Background Apps")
        btn_kill.clicked.connect(self.action_kill_processes)
        card_proc.body_layout.addWidget(btn_kill)
        left.addWidget(card_proc)

        card_power = SectionCard("Power Plan", "Switch Windows to High Performance mode.")
        btn_power = QPushButton("Set High Performance Plan")
        btn_power.clicked.connect(self.action_set_power_plan)
        card_power.body_layout.addWidget(btn_power)
        left.addWidget(card_power)

        left.addStretch()
        row.addLayout(left, 1)

        # Right: progress + log
        right = QVBoxLayout()
        card_prog = SectionCard("Optimization Progress")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #111111;
                border-radius: 6px;
                border: 1px solid #333333;
                color: white;
            }
            QProgressBar::chunk {
                background-color: #2D7DFF;
                border-radius: 6px;
            }
        """)
        card_prog.body_layout.addWidget(self.progress_bar)
        right.addWidget(card_prog)

        card_log = SectionCard("Log")
        card_log.body_layout.addWidget(self.log_console)
        right.addWidget(card_log, 2)

        row.addLayout(right, 2)

        layout.addLayout(row)
        return page

    def _build_cleanup_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("System Cleanup")
        title.setStyleSheet("color: white; font-size: 20px; font-weight: 700;")
        layout.addWidget(title)

        row = QHBoxLayout()

        left = QVBoxLayout()
        card_temp = SectionCard("Temporary Files", "Clear Windows temporary files to free space and reduce clutter.")
        btn_temp = QPushButton("Clear Temp Files")
        btn_temp.clicked.connect(self.action_clear_temp)
        card_temp.body_layout.addWidget(btn_temp)
        left.addWidget(card_temp)

        left.addStretch()
        row.addLayout(left, 1)

        right = QVBoxLayout()
        card_log = SectionCard("Log")
        card_log.body_layout.addWidget(self.log_console)
        right.addWidget(card_log)
        row.addLayout(right, 2)

        layout.addLayout(row)
        return page

    def _build_fivem_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("FiveM Specific Tools")
        title.setStyleSheet("color: white; font-size: 20px; font-weight: 700;")
        layout.addWidget(title)

        row = QHBoxLayout()

        left = QVBoxLayout()
        card_cache = SectionCard("FiveM Cache", "Clear FiveM cache to fix some stutters and streaming issues.")
        self.chk_confirm_cache = QCheckBox("I understand this may reset some local FiveM data.")
        self.chk_confirm_cache.setStyleSheet("color: #CCCCCC;")
        btn_cache = QPushButton("Clear FiveM Cache")
        btn_cache.clicked.connect(self.action_clear_fivem_cache)
        card_cache.body_layout.addWidget(self.chk_confirm_cache)
        card_cache.body_layout.addWidget(btn_cache)
        left.addWidget(card_cache)

        left.addStretch()
        row.addLayout(left, 1)

        right = QVBoxLayout()
        card_log = SectionCard("Log")
        card_log.body_layout.addWidget(self.log_console)
        right.addWidget(card_log)
        row.addLayout(right, 2)

        layout.addLayout(row)
        return page

    # ---------------------------
    # Navigation / status
    # ---------------------------

    def _on_nav_changed(self, index):
        self.pages.setCurrentIndex(index)

    def refresh_status(self):
        # Very simple status approximation
        cpu = psutil.cpu_percent(interval=0.5)
        mem = psutil.virtual_memory().percent

        perf_color = "#4CAF50"
        if cpu > 80 or mem > 85:
            perf_color = "#F44336"
        elif cpu > 60 or mem > 70:
            perf_color = "#FFC107"

        self.badge_perf.setText(f"Performance: CPU {cpu:.0f}% / RAM {mem:.0f}%")
        self.badge_perf.setStyleSheet(f"""
            QLabel {{
                background-color: {perf_color};
                color: white;
                border-radius: 10px;
                padding: 4px 10px;
                font-weight: 600;
            }}
        """)

        self.status_label.setText("Status refreshed.")

    # ---------------------------
    # Actions
    # ---------------------------

    def log(self, msg):
        self.log_console.log(msg)
        self.status_label.setText(msg)

    def animate_progress(self, target):
        anim = QPropertyAnimation(self.progress_bar, b"value")
        anim.setDuration(400)
        anim.setStartValue(self.progress_bar.value())
        anim.setEndValue(target)
        anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        anim.start()
        # Keep reference
        self._progress_anim = anim

    def action_kill_processes(self):
        self.log("Killing background processes...")
        self.animate_progress(25)
        kill_background_processes(self.log)
        self.animate_progress(40)
        self.log("Background process cleanup done.")

    def action_set_power_plan(self):
        self.log("Switching to High Performance power plan...")
        self.animate_progress(60)
        set_high_performance_power_plan(self.log)
        self.animate_progress(75)
        self.log("Power plan action complete.")

    def action_clear_temp(self):
        self.log("Clearing temporary files...")
        self.animate_progress(50)
        clear_temp_files(self.log)
        self.animate_progress(80)
        self.log("Temp cleanup complete.")

    def action_clear_fivem_cache(self):
        if not self.chk_confirm_cache.isChecked():
            QMessageBox.warning(
                self,
                "Confirmation required",
                "Please confirm you understand this may reset some local FiveM data."
            )
            return
        self.log("Clearing FiveM cache...")
        self.animate_progress(90)
        clear_fivem_cache(self.log, self.fivem_cache_path)
        self.animate_progress(100)
        self.log("FiveM cache cleanup complete.")

    def run_full_optimization(self):
        self.log("Running full optimization sequence...")
        self.progress_bar.setValue(0)
        self.action_kill_processes()
        self.action_set_power_plan()
        self.action_clear_temp()
        self.animate_progress(100)
        self.log("Full optimization complete. You’re ready to launch FiveM.")


# ---------------------------
# Entry point
# ---------------------------

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("FiveM Performance Hub")

    font = QFont("Segoe UI", 10)
    app.setFont(font)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()