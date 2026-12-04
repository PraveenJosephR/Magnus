
import sys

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

from PySide6.QtCore import (
    Qt,
    QTimer,
    QSize,
    QFileInfo,
)

from comtypes import CoInitialize, CoUninitialize
from pycaw.pycaw import AudioUtilities
from pycaw.api.audiopolicy import IAudioSessionControl2


class AudioRow(QFrame):

    def __init__(self, session, name, pid, key, exe_path):
        super().__init__()

        self.session = session
        self.key = key
        self.pid = pid
        self.name = name
        self.exe_path = exe_path

        self.setObjectName("audioRow")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(7)

        # Application header
        header = QHBoxLayout()

        # Actual Windows application icon
        self.app_icon = QToolButton()
        self.app_icon.setFixedSize(38, 38)
        self.app_icon.setIconSize(QSize(28, 28))
        self.app_icon.setCursor(Qt.CursorShape.PointingHandCursor)
        self.app_icon.setToolTip("Click to mute / unmute")

        self.load_app_icon()

        self.app_icon.clicked.connect(self.toggle_mute)

        # Application name
        self.name_label = QLabel(name)
        self.name_label.setObjectName("appName")

        # Mute status
        self.mute_status = QLabel("Unmuted")
        self.mute_status.setObjectName("muteStatus")

        self.pid_label = QLabel(f"PID: {pid}")
        self.pid_label.setObjectName("pidLabel")

        header.addWidget(self.app_icon)
        header.addWidget(self.name_label)
        header.addWidget(self.mute_status)
        header.addStretch()
        header.addWidget(self.pid_label)

        layout.addLayout(header)

        # Volume controls
        controls = QHBoxLayout()

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 100)

        self.volume_label = QLabel("100%")
        self.volume_label.setMinimumWidth(45)

        self.volume_label.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )

        controls.addWidget(self.slider, 1)
        controls.addWidget(self.volume_label)

        layout.addLayout(controls)

        self.slider.valueChanged.connect(self.change_volume)

        self.update_session(session)

    def load_app_icon(self):

        try:
            if self.exe_path:
                provider = QFileIconProvider()
                icon = provider.icon(QFileInfo(self.exe_path))

                if not icon.isNull():
                    self.app_icon.setIcon(icon)
                    return

        except Exception:
            pass

        # Fallback icon
        icon = QApplication.style().standardIcon(
            QStyle.StandardPixmap.SP_FileIcon
        )

        self.app_icon.setIcon(icon)

    def update_session(self, session):

        self.session = session

        try:
            # Update volume without interrupting slider movement
            volume = session.SimpleAudioVolume.GetMasterVolume()
            percentage = round(volume * 100)

            if not self.slider.isSliderDown():

                self.slider.blockSignals(True)
                self.slider.setValue(percentage)
                self.slider.blockSignals(False)

                self.volume_label.setText(f"{percentage}%")

            # Update mute status
            self.update_mute_status()

        except Exception:
            pass

    def update_mute_status(self):

        try:
            muted = bool(
                self.session.SimpleAudioVolume.GetMute()
            )

            if muted:
                self.mute_status.setText("Muted")
                self.mute_status.setStyleSheet(
                    "color: #ff6464; font-weight: bold;"
                )

                self.app_icon.setToolTip(
                    f"{self.name} is muted. Click to unmute."
                )

            else:
                self.mute_status.setText("Unmuted")
                self.mute_status.setStyleSheet(
                    "color: #66d99a;"
                )

                self.app_icon.setToolTip(
                    f"{self.name} is unmuted. Click to mute."
                )

        except Exception:
            pass

    def toggle_mute(self):

        try:
            audio = self.session.SimpleAudioVolume

            current_state = bool(audio.GetMute())

            audio.SetMute(not current_state, None)

            self.update_mute_status()

        except Exception:
            pass

    def change_volume(self, value):

        self.volume_label.setText(f"{value}%")

        try:
            safe_volume = max(
                0.0,
                min(1.0, value / 100.0)
            )

            self.session.SimpleAudioVolume.SetMasterVolume(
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
        self.resize(450, 600)
        self.setMinimumSize(350, 400)

        self.setStyleSheet("""
            QWidget {
                background-color: #17191f;
                color: #eeeeee;
                font-family: Segoe UI;
                font-size: 10pt;
            }

            QLabel#title {
                font-size: 23px;
                font-weight: bold;
                color: white;
            }

            QLabel#subtitle {
                color: #999eaa;
                font-size: 10px;
            }

            QLabel#appName {
                font-size: 12px;
                font-weight: bold;
            }

            QLabel#pidLabel {
                color: #858b98;
                font-size: 9px;
            }

            QLabel#muteStatus {
                font-size: 9px;
            }

            QFrame#audioRow {
                background-color: #232630;
                border: 1px solid #333744;
                border-radius: 9px;
            }

            QToolButton {
                background-color: #303643;
                border: none;
                border-radius: 7px;
            }

            QToolButton:hover {
                background-color: #46516a;
            }

            QSlider::groove:horizontal {
                height: 5px;
                background: #444956;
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
                background-color: #303643;
                border: none;
                border-radius: 6px;
                padding: 9px;
            }

            QPushButton:hover {
                background-color: #424c5e;
            }

            QScrollArea {
                border: none;
            }
        """)

        main_layout = QVBoxLayout(self)

        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Header
        title = QLabel("MAGNUS")
        title.setObjectName("title")

        subtitle = QLabel(
            "Individual application volume control"
        )
        subtitle.setObjectName("subtitle")

        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)

        self.status = QLabel("Scanning audio sessions...")
        self.status.setObjectName("subtitle")

        main_layout.addWidget(self.status)

        # Application list
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)

        self.container = QWidget()

        self.list_layout = QVBoxLayout(self.container)
        self.list_layout.setSpacing(9)
        self.list_layout.setContentsMargins(2, 2, 2, 2)

        self.list_layout.addStretch()

        self.scroll.setWidget(self.container)

        main_layout.addWidget(self.scroll, 1)

        # Refresh button
        refresh_button = QPushButton("Refresh Now")
        refresh_button.clicked.connect(self.refresh_sessions)

        main_layout.addWidget(refresh_button)

        # Automatic detection every 1.5 seconds
        self.timer = QTimer(self)

        self.timer.timeout.connect(self.refresh_sessions)
        self.timer.start(1500)

        self.refresh_sessions()

    def get_session_info(self, session):

        try:
            process = session.Process

            if process is None:
                return None

            pid = process.pid
            name = process.name()

            try:
                exe_path = process.exe()
            except Exception:
                exe_path = None

            control2 = session._ctl.QueryInterface(
                IAudioSessionControl2
            )

            instance_id = (
                control2.GetSessionInstanceIdentifier()
            )

            key = str(instance_id)

            return key, name, pid, exe_path

        except Exception:
            return None

    def remove_row(self, key):

        row = self.rows.pop(key, None)

        if row is not None:

            self.list_layout.removeWidget(row)
            row.deleteLater()

    def refresh_sessions(self):

        try:

            sessions = AudioUtilities.GetAllSessions()

            found = {}

            for session in sessions:

                info = self.get_session_info(session)

                if info is None:
                    continue

                key, name, pid, exe_path = info

                found[key] = (
                    session,
                    name,
                    pid,
                    exe_path
                )

            # Remove closed sessions
            for key in list(self.rows.keys()):

                if key not in found:
                    self.remove_row(key)

            # Add new sessions and update existing ones
            for key, data in found.items():

                session, name, pid, exe_path = data

                if key in self.rows:

                    self.rows[key].update_session(session)

                else:

                    row = AudioRow(
                        session,
                        name,
                        pid,
                        key,
                        exe_path
                    )

                    self.rows[key] = row

                    self.list_layout.insertWidget(
                        self.list_layout.count() - 1,
                        row
                    )

            count = len(self.rows)

            if count == 0:

                self.status.setText(
                    "Waiting for applications to play audio..."
                )

            else:

                self.status.setText(
                    f"{count} active audio session(s)"
                )

        except Exception as error:

            self.status.setText(
                f"Audio detection error: {error}"
            )


if __name__ == "__main__":

    if sys.platform != "win32":
        raise SystemExit("Magnus requires Windows 11.")

    CoInitialize()

    app = QApplication(sys.argv)

    app.setApplicationName("Magnus")

    window = Magnus()
    window.show()

    exit_code = app.exec()

    CoUninitialize()

    sys.exit(exit_code)
