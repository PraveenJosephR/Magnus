
import sys
import os
from collections import defaultdict

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QSlider,
    QScrollArea,
    QFrame,
    QPushButton,
    QToolButton,
    QFileIconProvider,
    QStyle,
)

from PySide6.QtCore import Qt, QTimer, QSize, QFileInfo
from PySide6.QtGui import QIcon
from comtypes import CoInitialize, CoUninitialize
from pycaw.pycaw import AudioUtilities
from pycaw.api.audiopolicy import IAudioSessionControl2

def resource_path(filename):
    """Find bundled resources in both Python and PyInstaller."""
    if getattr(sys, "frozen", False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base_path, filename)


class AudioRow(QFrame):

    def __init__(self, sessions, name, pid, exe_path):

        super().__init__()
        
        self.sessions = sessions
        self.name = name
        self.pid = pid
        self.exe_path = exe_path

        self.setObjectName("audioRow")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 10, 4, 10)
        layout.setSpacing(7)

        # Application header
        header = QHBoxLayout()
        header.setSpacing(10)

        # Application icon
        self.app_icon = QToolButton()
        self.app_icon.setFixedSize(38, 38)
        self.app_icon.setIconSize(QSize(30, 30))
        self.app_icon.setCursor(Qt.CursorShape.PointingHandCursor)
        self.app_icon.setToolTip("Click to mute / unmute")

        self.load_app_icon()

        self.app_icon.clicked.connect(self.toggle_mute)

        self.load_app_icon()

        # Application name (without .exe)
        self.name_label = QLabel(name)
        self.name_label.setObjectName("appName")


        header.addWidget(self.app_icon)
        header.addWidget(self.name_label)
        header.addStretch()

        layout.addLayout(header)

        # Volume slider
        controls = QHBoxLayout()

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 100)

        self.volume_label = QLabel("100%")
        self.volume_label.setMinimumWidth(42)
        self.volume_label.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )

        controls.addWidget(self.slider, 1)
        controls.addWidget(self.volume_label)

        layout.addLayout(controls)

        self.slider.valueChanged.connect(self.change_volume)

        self.update_sessions(sessions)

    def load_app_icon(self):

        try:
            if self.exe_path:

                provider = QFileIconProvider()

                icon = provider.icon(
                    QFileInfo(self.exe_path)
                )

                if not icon.isNull():
                    self.app_icon.setIcon(icon)
                    return

        except Exception:
            pass

        icon = QApplication.style().standardIcon(
            QStyle.StandardPixmap.SP_FileIcon
        )

        self.app_icon.setIcon(icon)

    def update_sessions(self, sessions):

        self.sessions = sessions

        try:
            # Read volume from the first active session.
            volume = (
                sessions[0].SimpleAudioVolume.GetMasterVolume()
            )

            percentage = round(volume * 100)

            if not self.slider.isSliderDown():

                self.slider.blockSignals(True)
                self.slider.setValue(percentage)
                self.slider.blockSignals(False)

                self.volume_label.setText(
                    f"{percentage}%"
                )

        except Exception:
            pass

        self.update_mute_icon()

    def update_mute_icon(self):

        try:
            mute_states = [
                bool(session.SimpleAudioVolume.GetMute())
                for session in self.sessions
            ]

            all_muted = bool(mute_states) and all(mute_states)

            if all_muted:


                mute_icon = QIcon(resource_path("mute_white.svg"))
                self.app_icon.setIcon(mute_icon)
                self.app_icon.setToolTip(
                    f"{self.name} is muted. Click to unmute."
                )

            else:

                # Restore the original application icon.
                self.load_app_icon()

                self.app_icon.setToolTip(
                    f"Click to mute {self.name}"
                )

        except Exception:
            pass
    def toggle_mute(self):

        try:
            mute_states = [
                bool(session.SimpleAudioVolume.GetMute())
                for session in self.sessions
            ]

            # If all are muted, unmute all.
            # Otherwise mute all.
            should_mute = not (
                bool(mute_states) and all(mute_states)
            )

            for session in self.sessions:

                try:
                    session.SimpleAudioVolume.SetMute(
                        should_mute,
                        None
                    )
                except Exception:
                    pass

            self.update_mute_icon()

        except Exception:
            pass

    def change_volume(self, value):

        self.volume_label.setText(f"{value}%")

        safe_volume = max(
            0.0,
            min(1.0, value / 100.0)
        )

        # Apply the same volume to every session
        # belonging to this application PID.
        for session in self.sessions:

            try:
                session.SimpleAudioVolume.SetMasterVolume(
                    safe_volume,
                    None
                )

            except Exception:
                pass


class Magnus(QWidget):

    def __init__(self):

        super().__init__()

        self.rows = {}

        self.setWindowTitle("Magnus")
        
        self.resize(430, 350)
        self.setMinimumSize(350, 260)

        self.setStyleSheet("""

            QWidget {
                background-color: #17191f;
                color: #eeeeee;
                font-family: Segoe UI;
                font-size: 10pt;
            }

            QLabel {
                background: transparent;
                border: none;
            }

            QLabel#title {
                font-size: 25px;
                font-weight: bold;
                color: white;
            }

            QLabel#subtitle {
                color: #9299a8;
                font-size: 10px;
            }

            QLabel#appName {
                font-size: 12px;
                font-weight: bold;
                color: #f0f0f0;
            }

            QFrame#audioRow {
                background: transparent;
                border: none;
                border-bottom: 1px solid #343844;
            }

            QToolButton {
                background: transparent;
                border: none;
                border-radius: 7px;
            }

            QToolButton:hover {
                background-color: #303643;
            }

            QSlider::groove:horizontal {
                height: 5px;
                background: #393e49;
                border-radius: 2px;
            }

            QSlider::sub-page:horizontal {
                background: #4c9aff;
                border-radius: 2px;
            }

            QSlider::handle:horizontal {
                background: white;
                width: 13px;
                height: 13px;
                margin: -5px 0;
                border-radius: 6px;
            }

            QPushButton {
                background-color: #292e39;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 9px;
            }

            QPushButton:hover {
                background-color: #394252;
            }

            QScrollArea {
                background: transparent;
                border: none;
            }

            QScrollArea QWidget#qt_scrollarea_viewport {
                background: transparent;
            }

        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 16, 18, 16)
        main_layout.setSpacing(10)

        # Header
        title = QLabel("MAGNUS")
        title.setObjectName("title")

        main_layout.addWidget(title)

        self.status = QLabel("Scanning audio sessions...")
        self.status.setObjectName("subtitle")

        main_layout.addWidget(self.status)

        # Application list
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)

        self.container = QWidget()

        self.list_layout = QVBoxLayout(self.container)
        self.list_layout.setSpacing(2)
        self.list_layout.setContentsMargins(2, 2, 2, 2)

        self.list_layout.addStretch()

        self.scroll.setWidget(self.container)

        main_layout.addWidget(self.scroll, 1)

        # Refresh button
        # refresh_button = QPushButton("Refresh")
        # refresh_button.clicked.connect(self.refresh_sessions)

        # main_layout.addWidget(refresh_button)

        # Automatic detection
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_sessions)
        self.timer.start(1500)

        self.refresh_sessions()

    def get_session_info(self, session):

        try:
            # Only show ACTIVE audio sessions.
            # Windows: Active = 1, Inactive = 0, Expired = 2.
            if int(session.State) != 1:
                return None

            process = session.Process

            if process is None:
                return None

            pid = process.pid

            if not pid:
                return None

            raw_name = process.name()

            # Remove .exe from application names.
            name = os.path.splitext(raw_name)[0]

            try:
                exe_path = process.exe()
            except Exception:
                exe_path = None

            # Verify the audio session belongs to this PID.
            control2 = session._ctl.QueryInterface(
                IAudioSessionControl2
            )

            session_pid = control2.GetProcessId()

            if session_pid != pid:
                return None

            return pid, name, exe_path

        except Exception:
            return None

    def remove_row(self, pid):

        row = self.rows.pop(pid, None)

        if row is not None:

            self.list_layout.removeWidget(row)
            row.deleteLater()

    def refresh_sessions(self):

        try:

            sessions = AudioUtilities.GetAllSessions()

            # Group all active audio sessions by PID.
            grouped = defaultdict(list)
            app_info = {}

            for session in sessions:

                info = self.get_session_info(session)

                if info is None:
                    continue

                pid, name, exe_path = info

                grouped[pid].append(session)

                app_info[pid] = (
                    name,
                    exe_path
                )

            # Remove applications with no active sessions.
            for pid in list(self.rows.keys()):

                if pid not in grouped:
                    self.remove_row(pid)

            # Create or update one row per PID.
            for pid, app_sessions in grouped.items():

                name, exe_path = app_info[pid]

                if pid in self.rows:

                    row = self.rows[pid]

                    row.update_sessions(app_sessions)

                else:

                    row = AudioRow(
                        app_sessions,
                        name,
                        pid,
                        exe_path
                    )

                    self.rows[pid] = row

                    self.list_layout.insertWidget(
                        self.list_layout.count() - 1,
                        row
                    )

            count = len(self.rows)

            if count == 0:

                self.status.setText(
                    "Waiting for active audio applications..."
                )

            else:

                self.status.setText(
                    f"{count} applications with active audio"
                )

        except Exception as error:

            self.status.setText(
                f"Audio detection error: {error}"
            )


if __name__ == "__main__":

    if sys.platform != "win32":
        raise SystemExit("Magnus requires Windows.")

    CoInitialize()

    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(resource_path("Magnus.ico")))
    app.setApplicationName("Magnus")

    window = Magnus()
    window.show()

    exit_code = app.exec()

    CoUninitialize()

    sys.exit(exit_code)


# pyinstaller --noconfirm --clean --onefile --windowed --name Magnus --icon=Magnus.ico --add-data "Magnus.ico;." --add-data "mute_white.svg;." --collect-all pycaw --collect-all comtypes --collect-all PySide6 main.py