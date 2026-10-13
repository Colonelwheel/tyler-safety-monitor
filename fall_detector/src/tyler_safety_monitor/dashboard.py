"""One-pointer observation dashboard. No emergency or messaging adapter exists."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import time
import threading

import cv2
from PySide6.QtCore import QEvent, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QGridLayout, QHBoxLayout, QLabel, QMainWindow,
    QMenu, QMessageBox, QPushButton, QScrollArea, QSpinBox, QSystemTrayIcon, QTabWidget, QVBoxLayout, QWidget,
)

from .audio import TestSound
from .camera import CameraCapture, CameraSettings
from .scene import Rect, SceneConfig
from .settings import AppSettings, load_settings, save_settings
from .tracking import PersonTracker
from .caregiver_status import CaregiverStatusCounter
from .scrolling import PanelWheelGuard
from .facial_export import FacialFrameExport


class Preview(QWidget):
    point_selected = Signal(float, float)

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumSize(480, 180)
        self.image = None
        self.scene = SceneConfig()
        self.tracks = []
        self.pending_corner = None
        self.caption = "Waiting for camera"
        self.geometry_available = False
        self.frame_ratio = 16 / 9
        self.trajectory_segments = {}
        self.comparison_heads = ()
        self.subject_track_id = None
        self.face_crop = None
        self.zones = {}
        self.reviewed_zones = set()

    def image_rect(self) -> QRectF:
        ratio = self.image.width() / self.image.height() if self.image is not None else self.frame_ratio
        width = min(self.width(), self.height() * ratio)
        height = width / ratio
        return QRectF((self.width() - width) / 2, (self.height() - height) / 2, width, height)

    def set_frame(self, frame) -> None:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width = rgb.shape[:2]
        self.image = QImage(rgb.data, width, height, rgb.strides[0], QImage.Format.Format_RGB888).copy()
        self.geometry_available = True
        self.frame_ratio = width / height
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#101724"))
        area = self.image_rect()
        if self.image is not None:
            painter.drawImage(area, self.image)
        else:
            painter.setPen(QColor("#dce5f1"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.caption)
        def box(rect):
            return QRectF(area.x() + rect.x * area.width(), area.y() + rect.y * area.height(),
                          rect.width * area.width(), rect.height * area.height())
        painter.setPen(QPen(QColor("#58dfb1"), 3))
        painter.drawRect(box(self.scene.roi))
        for index, exclusion in enumerate(self.scene.exclusions, 1):
            painter.fillRect(box(exclusion), QColor(5, 5, 5, 200))
            painter.setPen(QPen(QColor("#ffbd66"), 3))
            painter.drawRect(box(exclusion))
            region = box(exclusion)
            painter.drawText(int(region.x() + 6), int(region.y() + 20), f"Mask {index}")
        for name, rect in self.zones.items():
            reviewed = name in self.reviewed_zones
            color = QColor("#8bdd98" if reviewed else "#df8cff")
            pen = QPen(color, 2)
            if not reviewed:
                pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            region = box(rect)
            painter.drawRect(region)
            painter.drawText(int(region.x() + 4), int(region.y() + 18),
                             name.replace("_", " ") + (" • reviewed" if reviewed else " • proposed"))
        painter.setPen(QPen(QColor("#66dbff"), 2))
        for segments in self.trajectory_segments.values():
            for segment in segments:
                for a, b in zip(segment, segment[1:]):
                    painter.drawLine(int(area.x() + a[0] * area.width()), int(area.y() + a[1] * area.height()),
                                     int(area.x() + b[0] * area.width()), int(area.y() + b[1] * area.height()))
        for track in self.tracks:
            x = area.x() + track.head[0] * area.width()
            y = area.y() + track.head[1] * area.height()
            # A current head remains visibly detected even when ID association
            # is uncertain. Never carry a missing head forward to hide a gap.
            painter.setPen(QPen(QColor("#66dbff"), 3))
            painter.drawEllipse(QRectF(x - 9, y - 9, 18, 18))
            painter.setPen(QPen(QColor("#ffd66e" if track.identity_uncertain else "#66dbff"), 3))
            identity = " ID uncertain" if track.identity_uncertain else ""
            name = f"Tyler / P{track.id}" if track.id == self.subject_track_id else f"P{track.id}"
            painter.drawText(int(x + 14), int(y), f"{name}{identity}  {track.confidence:.0%}")
            for point, scores in zip(track.landmarks, getattr(track, "landmark_scores", ())):
                confidence = min(scores)
                # Never render invisible inferred limbs as confirmed landmarks.
                if confidence < 0.5 or not self.scene.accepts_point(point[0], point[1]):
                    continue
                painter.setPen(QPen(QColor("#8bdd98" if confidence >= 0.8 else "#ffd66e"), 3))
                painter.drawPoint(int(area.x() + point[0] * area.width()), int(area.y() + point[1] * area.height()))
            if track.shoulders:
                sx = area.x() + track.shoulders[0] * area.width()
                sy = area.y() + track.shoulders[1] * area.height()
                painter.drawLine(int(x), int(y), int(sx), int(sy))
        for hx, hy, score in self.comparison_heads:
            x, y = area.x() + hx * area.width(), area.y() + hy * area.height()
            painter.setPen(QPen(QColor("#ef96ff"), 3))
            painter.drawRect(QRectF(x - 8, y - 8, 16, 16))
            painter.drawText(int(x + 12), int(y + 18), f"Face test {score:.0%}")
        if self.face_crop is not None:
            painter.setPen(QPen(QColor("#ffffff"), 3))
            painter.drawRect(box(self.face_crop))
        if self.pending_corner:
            x = area.x() + self.pending_corner[0] * area.width()
            y = area.y() + self.pending_corner[1] * area.height()
            painter.setPen(QPen(QColor("#ffffff"), 3))
            painter.drawEllipse(QRectF(x - 8, y - 8, 16, 16))

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton or not self.geometry_available:
            return
        area = self.image_rect()
        if area.contains(event.position()):
            self.point_selected.emit((event.position().x() - area.x()) / area.width(),
                                     (event.position().y() - area.y()) / area.height())


def button(label: str, callback) -> QPushButton:
    control = QPushButton(label)
    control.setMinimumHeight(60)
    control.setAccessibleName(label)
    control.clicked.connect(callback)
    return control


class Dashboard(QMainWindow):
    head_model_prepared = Signal(object, object)
    cleanup_finished = Signal(object, object, bool, bool)

    def __init__(self, model_path: Path, enable_camera: bool = True) -> None:
        super().__init__()
        self.setWindowTitle("Tyler Safety Monitor — Calibration and Replay")
        self.resize(1400, 900)
        self.settings, settings_status = load_settings()
        self.model_path = model_path
        self.capture = None
        self.pose = None
        self.head_comparison = None
        self._head_enabled = False
        self._head_preparing = False
        self._head_prepare_thread = None
        self._head_cleanup_thread = None
        self._head_request = 0
        self.head_model_prepared.connect(self.finish_head_preparation)
        self.sound = TestSound()
        self.tracker = PersonTracker()
        self.caregiver_counter = CaregiverStatusCounter()
        self._caregiver_subject_epoch = None
        self.last_sequence = -1
        self.last_pose_timestamp = -1
        self.last_pose_seen_at = 0.0
        self.last_tray_state = None
        self.edit_mode = None
        self.shut_down = False
        self._retiring = None
        self._cleanup_thread = None
        self._restart_requested = False
        self._blocked_pose = None
        self._cleanup_failed = False
        self._failed_workers = None
        self._pose_inputs = {}
        self._model_timestamp = -1
        self._capture_generation = 0
        self.facial_export = FacialFrameExport()
        self.cleanup_finished.connect(self.finish_cleanup)
        self.preview = Preview()
        self.preview.scene = self.settings.scene
        self.preview.point_selected.connect(self.select_corner)

        central = QWidget()
        layout = QHBoxLayout(central)
        self.workspace_layout = layout
        main = QVBoxLayout()
        banner = QLabel("OBSERVATION ONLY • Caregiver messaging and emergency actions disabled")
        banner.setWordWrap(True)
        banner.setStyleSheet("background:#5b3d11;color:#ffe4ac;padding:14px;font-weight:700")
        main.addWidget(banner)
        capture_row = QHBoxLayout()
        self.capture_banner = QLabel("Calibration idle • no personal data collected")
        self.capture_banner.setWordWrap(True)
        capture_row.addWidget(self.capture_banner, 1)
        self.capture_stop = button("Stop / Review Capture", lambda: self.tools.stop_capture())
        capture_row.addWidget(self.capture_stop)
        main.addLayout(capture_row)
        main.addWidget(self.preview, 1)
        self.camera_summary = QLabel("Camera stopped")
        self.camera_summary.setWordWrap(True)
        main.addWidget(self.camera_summary)
        # Keep the essential volume controls visible without scrolling the
        # setup panel, even on Windows displays with large text scaling.
        self.volume_row = QGridLayout()
        self.volume_label = QLabel()
        main.addWidget(self.volume_label)
        self.volume_controls = (
            button("Decrease", lambda: self.change_volume(-0.1)),
            button("Increase", lambda: self.change_volume(0.1)),
            button("Test Sound", self.test_sound),
            button("Stop Test Sound", self.stop_all_sounds),
        )
        self._volume_columns = 2
        for index, control in enumerate(self.volume_controls):
            self.volume_row.addWidget(control, index // 2, index % 2)
        main.addLayout(self.volume_row)
        self.health = QLabel("Camera stopped")
        self.health.setWordWrap(True)
        self.pose_status = QLabel("Pose model not started")
        self.pose_status.setWordWrap(True)
        main.addWidget(self.pose_status)
        self.caregiver_status = QLabel()
        self.caregiver_status.setWordWrap(True)
        self.caregiver_status.setAccessibleName("Live second-person diagnostic")
        self.render_caregiver_status()
        candidates_note = QLabel("Tracks are person candidates. No fall classification or caregiver confirmation.")
        candidates_note.setWordWrap(True)
        legend = QLabel("Landmark scores: green ≥80%, amber 50–80%, hidden below 50%. Visibility/presence scores are not safety accuracy.")
        legend.setWordWrap(True)
        layout.addLayout(main, 3)

        panel = QWidget()
        controls = QVBoxLayout(panel)
        controls.addWidget(QLabel("Camera"))
        # Detailed diagnostics must not compete with the live picture for
        # height. They remain available in the one-pointer setup scroll panel.
        controls.addWidget(self.health)
        controls.addWidget(candidates_note)
        controls.addWidget(legend)
        controls.addWidget(QLabel("Camera number • 0 = first camera"))
        self.camera_index = QSpinBox()
        self.camera_index.setRange(0, 20)
        self.camera_index.setValue(self.settings.camera_index)
        self.camera_index.setMinimumHeight(50)
        self.camera_index.setAccessibleName("Camera number")
        controls.addWidget(self.camera_index)
        self.backend = QComboBox()
        self.backend.addItem("DirectShow", "dshow")
        self.backend.addItem("Media Foundation", "msmf")
        self.backend.setCurrentIndex(0 if self.settings.backend == "dshow" else 1)
        self.backend.setMinimumHeight(50)
        self.backend.setAccessibleName("Camera backend")
        controls.addWidget(self.backend)
        self.fps = QComboBox()
        self.fps.addItem("1080p • 30 FPS", 30)
        self.fps.addItem("1080p • 15 FPS", 15)
        self.fps.setCurrentIndex(0 if self.settings.fps == 30 else 1)
        self.fps.setMinimumHeight(50)
        self.fps.setAccessibleName("Requested camera frame rate")
        controls.addWidget(self.fps)
        controls.addWidget(button("Start / Retry Camera", self.start_camera))
        controls.addWidget(button("Pause Camera", self.pause_camera))

        region_note = QLabel("Inference region • two separate taps")
        region_note.setWordWrap(True)
        controls.addWidget(region_note)
        controls.addWidget(button("Set ROI", lambda: self.begin_edit("roi")))
        controls.addWidget(button("Add Exclusion Mask", lambda: self.begin_edit("mask")))
        controls.addWidget(button("Cancel Region Edit", self.cancel_edit))
        controls.addWidget(button("Full Frame ROI", self.full_roi))
        controls.addWidget(button("Undo Last Mask", self.undo_mask))
        controls.addWidget(button("Remove Selected Mask", lambda: self.begin_edit("remove_mask")))
        self.edit_status = QLabel("Review the picture reflection and caregiver-entry area before use.")
        self.edit_status.setWordWrap(True)
        controls.addWidget(self.edit_status)

        face_note = QLabel("Optional facial gaming input • off each launch. Shares only a face crop locally in memory; existing exclusion masks still apply. No recording. Face crop is independent of safety ROI.")
        face_note.setWordWrap(True)
        controls.addWidget(face_note)
        controls.addWidget(button("Select Face Region", self.begin_face_region))
        controls.addWidget(button("Enable Face Sharing", self.enable_face_sharing))
        controls.addWidget(button("Disable Face Sharing", self.disable_face_sharing))
        self.face_share_status = QLabel(self.facial_export.status)
        self.face_share_status.setWordWrap(True)
        controls.addWidget(self.face_share_status)

        controls.addWidget(button("Save Settings", self.save))
        self.settings_status = QLabel(settings_status)
        self.settings_status.setWordWrap(True)
        controls.addWidget(self.settings_status)
        self.tracking_status = QLabel("Tracking diagnostics: no live results")
        self.tracking_status.setWordWrap(True)
        controls.addWidget(self.tracking_status)
        self.head_status = QLabel("Experimental face comparison is off. Start downloads a verified Google model (~1.1 MB) if missing, into the local models folder. Magenta squares are current face estimates only; no identity or safety decisions. Calibration capture is disabled during comparison. No imagery is saved.")
        self.head_status.setWordWrap(True)
        controls.addWidget(self.head_status)
        controls.addWidget(QLabel("Experimental face score cutoff • not match accuracy"))
        self.face_score = QComboBox()
        for label, value in (("50% (comparison baseline)", .5), ("80%", .8), ("90%", .9)):
            self.face_score.addItem(label, value)
        self.face_score.setMinimumHeight(50)
        self.face_score.setAccessibleName("Experimental face score cutoff")
        self.face_score.currentIndexChanged.connect(self.change_face_score)
        controls.addWidget(self.face_score)
        controls.addWidget(button("Start Experimental Head Comparison", self.start_head_comparison))
        controls.addWidget(button("Stop Head Comparison", self.stop_head_comparison))
        self.minimize_button = button("Minimize to Tray", self.minimize_dashboard)
        controls.addWidget(self.minimize_button)
        controls.addWidget(button("Exit Application", QApplication.instance().quit))
        controls.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(panel)
        scroll.setMinimumWidth(350)
        self.camera_wheel_guard = PanelWheelGuard(scroll)
        from .calibration_ui import MilestoneTools
        self.tools = MilestoneTools(self)
        tools_scroll = QScrollArea()
        tools_scroll.setWidgetResizable(True)
        tools_scroll.setWidget(self.tools)
        self.calibration_wheel_guard = PanelWheelGuard(tools_scroll)
        self.tabs = QTabWidget()
        self.tabs.setMinimumWidth(440)
        self.tabs.addTab(scroll, "Camera")
        self.tabs.addTab(tools_scroll, "Calibration")
        from .simulation_ui import SimulationPanel
        self.simulation = SimulationPanel()
        self.tabs.addTab(self.simulation, "Simulation")
        from .test_ui import TestPanel
        from .hotkeys import GlobalHotkeys
        from .hotkey_ui import HotkeyPanel
        self.warning_test = TestPanel(
            volume=lambda: self.settings.alert_volume,
            enable_guard=self.allow_warning_test,
        )
        self.warning_test.silence_changed.connect(self.warning_test_silence)
        self.warning_test.audio_enabled_changed.connect(self.warning_audio_enabled)
        self.warning_test.dismissal_requested.connect(self.sound.stop)
        self.tabs.addTab(self.warning_test, "Test Alerts")
        self.hotkeys = GlobalHotkeys(parent=self)
        self.hotkeys.activated.connect(self.warning_test.command)
        self.hotkey_panel = HotkeyPanel(self.hotkeys)
        self.tabs.addTab(self.hotkey_panel, "Hotkeys")
        for index, caption in enumerate(("Camera / Masks", "Calibration / Replay",
                                         "Simulation", "Test Alerts", "Hotkeys")):
            self.tabs.setTabToolTip(index, caption)
        self.tabs.tabBar().setExpanding(True)
        self.tabs.setAccessibleName("Camera, calibration, simulation, test alerts and hotkeys")
        self.tabs.currentChanged.connect(self.update_workspace_layout)
        # Keep the live continuity counter visible on every tab without
        # shrinking or covering the camera picture with its wrapped text.
        side = QVBoxLayout()
        side.addWidget(self.caregiver_status)
        side.addWidget(self.tabs, 1)
        layout.addLayout(side, 1)
        self.setCentralWidget(central)
        self.preview.installEventFilter(self)
        self.setStyleSheet("""
            QWidget {background:#182235;color:#e4ecf7;font-size:16px;}
            QPushButton {background:#2b405c;border:1px solid #607d9e;border-radius:8px;padding:8px;}
            QPushButton:hover {background:#385475;}
            QPushButton:focus {border:3px solid #78d8ff;}
            QComboBox,QSpinBox {background:#263950;padding:8px;}
            QTabBar::tab {padding:6px;min-height:38px;}
            QScrollBar:vertical {width:26px;}
            QScrollBar::handle:vertical {background:#607d9e;min-height:65px;}
        """)
        self.update_volume_label()

        # Leave room for window decorations and the taskbar on scaled displays.
        available = self.screen().availableGeometry()
        self.resize(min(1400, available.width() - 20), min(900, available.height() - 60))

        self.tray_available = QSystemTrayIcon.isSystemTrayAvailable()
        if not self.tray_available:
            self.minimize_button.setText("Minimize to Taskbar")
            self.minimize_button.setAccessibleName("Minimize to Taskbar")
        self.tray = QSystemTrayIcon(self.status_icon("#e9bb64"), self)
        self.tray.setToolTip("Tyler Safety Monitor • observation only")
        menu = QMenu()
        for text, callback in (("Open Dashboard", self.open_dashboard),
                               ("Retry Camera", self.start_camera),
                               ("Pause Camera", self.pause_camera),
                               ("Open Test Controls", self.open_test_controls),
                               ("Stop All / Dismiss — TEST", lambda: self.warning_test.command("cancel")),
                               ("Exit", QApplication.instance().quit)):
            action = QAction(text, self)
            action.triggered.connect(callback)
            menu.addAction(action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.tray_activated)
        if self.tray_available:
            self.tray.show()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(50)
        if enable_camera:
            self.start_camera()

    @staticmethod
    def status_icon(color: str) -> QIcon:
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setBrush(QColor(color))
        painter.setPen(QPen(QColor("#ffffff"), 3))
        painter.drawRoundedRect(6, 6, 52, 52, 12, 12)
        painter.setPen(QPen(QColor("#122034"), 6))
        painter.drawLine(17, 32, 28, 43)
        painter.drawLine(28, 43, 48, 21)
        painter.end()
        return QIcon(pixmap)

    def tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open_dashboard()

    def update_workspace_layout(self, index) -> None:
        # Geometry only: keep the same widgets, clocks, capture and audio owners.
        testing = index >= 2
        self.workspace_layout.setStretch(0, 1 if testing else 3)
        self.workspace_layout.setStretch(1, 3 if testing else 1)

    def eventFilter(self, watched, event) -> bool:
        if watched is self.preview and event.type() == QEvent.Type.Resize:
            # Start compact so minimum-size negotiation never pushes a scaled
            # window offscreen. Use one row only when all captions actually fit.
            required = sum(control.minimumSizeHint().width() for control in self.volume_controls)
            required += 3 * self.volume_row.horizontalSpacing()
            columns = 4 if self.preview.width() >= required else 2
            if columns != self._volume_columns:
                self._volume_columns = columns
                for control in self.volume_controls:
                    self.volume_row.removeWidget(control)
                for column in range(4):
                    self.volume_row.setColumnStretch(column, 1 if column < columns else 0)
                for index, control in enumerate(self.volume_controls):
                    self.volume_row.addWidget(control, index // columns, index % columns)
        return super().eventFilter(watched, event)

    def open_dashboard(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def minimize_dashboard(self) -> None:
        self.tools.stop_capture("Dashboard minimized; capture ended so controls remain visible during collection.")
        if self.tray_available:
            self.hide()
        else:
            self.showMinimized()

    def closeEvent(self, event) -> None:
        self.tools.stop_capture("Dashboard closed; capture ended and features retained for review.")
        if self.tray_available and not self.shut_down:
            event.ignore()
            self.hide()
        else:
            event.accept()
            QApplication.instance().quit()

    def changeEvent(self, event) -> None:
        if event.type() == QEvent.Type.WindowStateChange and self.isMinimized() and hasattr(self, "tools"):
            self.tools.stop_capture("Window minimized; feature collection stopped and data retained.")
        super().changeEvent(event)

    def hideEvent(self, event) -> None:
        if hasattr(self, "tools"):
            self.tools.stop_capture("Dashboard hidden; feature collection stopped and data retained.")
        super().hideEvent(event)

    def read_controls(self) -> AppSettings:
        return replace(self.settings, camera_index=self.camera_index.value(),
                       backend=self.backend.currentData(), fps=self.fps.currentData())

    def start_camera(self) -> None:
        if self._cleanup_failed and self._blocked_pose is None:
            self.pose_status.setText("Worker cleanup fault. Exit and restart the application before retrying.")
            return
        if self._blocked_pose is not None:
            if getattr(self._blocked_pose, "is_alive", False):
                self.pose_status.setText("Pose worker did not stop. Exit and restart the application before retrying.")
                return
            self._blocked_pose = None
            self._cleanup_failed = False
        if self._retiring is not None:
            self._restart_requested = True
            self.health.setText("Stopping previous camera; restart will begin when cleanup completes.")
            return
        if self.capture is not None or self.pose is not None:
            self.pause_camera()
            self._restart_requested = True
            self.health.setText("Stopping previous camera; restart will begin when cleanup completes.")
            return
        self._start_camera()

    def _start_camera(self) -> None:
        self.camera_summary.setText("Camera starting")
        self.caregiver_counter.reset("Camera session restarted.")
        self.render_caregiver_status()
        if self.tools.player is not None:
            self.tools.leave_replay()
        self.tools.trajectory.clear()
        self.preview.trajectory_segments = {}
        self.preview.zones = {}
        self.preview.reviewed_zones = set()
        self._pose_inputs.clear()
        self._model_timestamp = -1
        self._capture_generation += 1
        self.tools.reset_candidate_choices()
        self.settings = self.read_controls()
        self.capture = CameraCapture(CameraSettings(index=self.settings.camera_index,
                                      backend=self.settings.backend, fps=self.settings.fps))
        self.capture.start()
        self.facial_export.set_source(self.capture, self.settings.scene, self._capture_generation)
        self.last_sequence = -1
        self.tracker = PersonTracker()
        self.last_pose_timestamp = -1
        self.pose = None
        if self.model_path.is_file():
            try:
                from .pose import PoseWorker
                self.pose = PoseWorker(self.model_path, self.settings.scene, num_poses=2)
                self.pose.start()
                self.pose_status.setText("Pose model starting • two-person capacity • observation only")
            except Exception as error:
                self.pose_status.setText(f"Pose initialization fault: {error}")
        else:
            self.pose_status.setText("Pose model missing. Download it explicitly using the documented model command.")

    def pause_camera(self) -> None:
        self.facial_export.invalidate_geometry("Camera paused.")
        if self.edit_mode == "face_crop":
            self.cancel_edit()
        self.preview.face_crop = None
        self.face_share_status.setText(self.facial_export.status)
        self.camera_summary.setText("Camera paused")
        self.caregiver_counter.reset("Camera paused; current people unavailable.")
        self.render_caregiver_status()
        self.stop_head_comparison()
        self.tools.stop_capture("Camera paused; previously collected features remain in memory.")
        self.tools.last_live_tracks = []
        self.tools.reset_candidate_choices()
        self.tools.trajectory.clear()
        self.preview.trajectory_segments = {}
        self.preview.zones = {}
        self.preview.reviewed_zones = set()
        self._pose_inputs.clear()
        self._restart_requested = False
        self.sound.stop()
        capture, pose = self.capture, self.pose
        self.capture = self.pose = None
        if (capture is not None or pose is not None) and self._retiring is None:
            self._retiring = (capture, pose)
            def cleanup():
                cleanup_exception = False
                try:
                    if capture is not None:
                        capture.stop()
                    if pose is not None:
                        pose.close()
                    stopped = not getattr(pose, "is_alive", False)
                except Exception:
                    stopped = False
                    cleanup_exception = True
                self.cleanup_finished.emit(capture, pose, stopped, cleanup_exception)
            self._cleanup_thread = threading.Thread(target=cleanup, name="dashboard-cleanup", daemon=True)
            self._cleanup_thread.start()
        self.preview.tracks = []
        self.preview.caption = "Camera paused"
        self.preview.image = None
        self.preview.geometry_available = False
        self.preview.update()
        self.health.setText("Camera paused • no automatic monitoring or messaging")
        self.pose_status.setText("Pose processing paused")
        self.tracking_status.setText("Tracking diagnostics paused; no current head detection")

    def finish_cleanup(self, capture, pose, stopped: bool, cleanup_exception: bool = False) -> None:
        self._retiring = None
        if not stopped:
            self._failed_workers = (capture, pose)
            # Unverified camera cleanup must never become retryable just because
            # an accompanying pose thread happened to exit.
            self._blocked_pose = None if cleanup_exception else pose
            self._cleanup_failed = True
            self._restart_requested = False
            self.pose_status.setText("Worker cleanup fault. Exit and restart the application before retrying.")
        elif self._restart_requested and not self.shut_down:
            self._restart_requested = False
            self._start_camera()

    def begin_face_region(self) -> None:
        if (self.capture is None or self.capture.snapshot().state != "LIVE"
                or self.tools.player is not None or self.tools.state in {"delay", "capturing"}):
            self.face_share_status.setText("Use the live camera view with calibration idle before selecting a face region.")
            return
        self.disable_face_sharing()
        self.begin_edit("face_crop")
        self.face_share_status.setText("Tap the first face-region corner, then its opposite corner. Safety ROI and masks stay intact.")

    def enable_face_sharing(self) -> None:
        if self.tools.player is not None or self.tools.state in {"delay", "capturing"}:
            self.face_share_status.setText("Return to live view with calibration idle before enabling face sharing.")
            return
        self.facial_export.set_source(self.capture, self.settings.scene, self._capture_generation)
        self.facial_export.start()
        self.face_share_status.setText(self.facial_export.status)

    def disable_face_sharing(self) -> None:
        self.facial_export.stop()
        self.face_share_status.setText(self.facial_export.status)

    def begin_edit(self, mode: str) -> None:
        if self.tools.state in {"delay", "capturing"}:
            self.edit_status.setText("Stop / Review calibration before editing the scene.")
            return
        if self.tools.player is not None and not mode.startswith("zone:"):
            self.edit_status.setText("Return to live view before changing camera ROI or masks.")
            return
        self.edit_mode = mode
        self.preview.pending_corner = None
        if mode == "remove_mask":
            if not self.settings.scene.exclusions:
                self.edit_mode = None
                self.edit_status.setText("No exclusion masks to remove.")
            else:
                self.edit_status.setText("Tap inside the numbered mask to remove, then confirm. Other masks stay intact.")
        else:
            self.edit_status.setText("Tap the first corner in the preview, then the opposite corner.")
        self.preview.update()

    def cancel_edit(self) -> None:
        self.edit_mode = None
        self.preview.pending_corner = None
        self.edit_status.setText("Region edit canceled.")
        self.preview.update()

    def select_corner(self, x: float, y: float) -> None:
        if self.edit_mode is None:
            return
        if self.edit_mode == "remove_mask":
            self.remove_mask_at(x, y)
            return
        if self.preview.pending_corner is None:
            self.preview.pending_corner = (x, y)
            self.edit_status.setText("First corner selected. Tap the opposite corner.")
        else:
            try:
                rect = Rect.from_corners(*self.preview.pending_corner, x, y)
                if self.edit_mode == "face_crop":
                    if self.capture is None or self.capture.snapshot().state != "LIVE" or self.tools.player is not None:
                        self.cancel_edit()
                        self.face_share_status.setText("Camera changed during selection; no face region applied.")
                        return
                    self.facial_export.select_crop(rect)
                    self.preview.face_crop = rect
                    self.face_share_status.setText(self.facial_export.status)
                    self.edit_status.setText("Face region selected in memory for this launch. Safety ROI and masks unchanged.")
                    self.edit_mode = None
                    self.preview.pending_corner = None
                    self.preview.update()
                    return
                if self.edit_mode.startswith("zone:"):
                    self.tools.set_zone(self.edit_mode.split(":", 1)[1], rect)
                    self.edit_status.setText("Zone proposed. Review it in Calibration / Replay before saving.")
                    self.edit_mode = None
                    self.preview.pending_corner = None
                    self.preview.update()
                    return
                elif self.edit_mode == "roi":
                    scene = replace(self.settings.scene, roi=rect)
                else:
                    scene = replace(self.settings.scene, exclusions=self.settings.scene.exclusions + (rect,))
                self.set_scene(scene)
                self.edit_status.setText("Region applied. Save Settings to retain it locally.")
                self.edit_mode = None
                self.preview.pending_corner = None
            except ValueError as error:
                self.edit_status.setText(f"Choose a nonempty region: {error}")
        self.preview.update()

    def confirm_mask_removal(self, index: int) -> bool:
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Remove selected exclusion mask?")
        dialog.setText(f"Remove Mask {index + 1} from the current scene?\n"
                       "All other masks remain. Saved settings revisions are unchanged.\n"
                       "Use Save Settings separately to retain this change.")
        dialog.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        for control in dialog.buttons():
            control.setMinimumHeight(60)
        return dialog.exec() == QMessageBox.StandardButton.Yes

    def remove_mask_at(self, x: float, y: float) -> None:
        scene = self.settings.scene
        matches = [index for index, mask in enumerate(scene.exclusions) if mask.contains(x, y)]
        if not matches:
            self.edit_status.setText("No mask at that point. Tap inside the mask you want to remove.")
            return
        if len(matches) > 1:
            self.edit_status.setText("Masks overlap here. Tap a part belonging to only the mask you want; none removed.")
            return
        index = matches[0]
        confirmed = self.confirm_mask_removal(index)
        valid = (self.edit_mode == "remove_mask" and self.settings.scene == scene
                 and self.tools.player is None and self.tools.state not in {"delay", "capturing"})
        self.cancel_edit()
        if not confirmed:
            self.edit_status.setText("Removal canceled; existing masks retained.")
        elif not valid:
            self.edit_status.setText("Scene or capture changed during confirmation; no mask removed.")
        else:
            self.set_scene(replace(scene, exclusions=scene.exclusions[:index] + scene.exclusions[index + 1:]))
            self.edit_status.setText(f"Mask {index + 1} removed; other masks retained. Save Settings separately to keep this change.")

    def set_scene(self, scene: SceneConfig) -> None:
        if self.tools.player is not None:
            self.edit_status.setText("Return to live view before changing camera ROI or masks.")
            return
        self.caregiver_counter.reset("Scene changed; previous person evidence discarded.")
        self.render_caregiver_status()
        self.facial_export.invalidate_geometry("Safety scene changed.")
        if self.edit_mode == "face_crop":
            self.cancel_edit()
        self.preview.face_crop = None
        self.face_share_status.setText(self.facial_export.status)
        self.settings = replace(self.settings, scene=scene)
        self.preview.scene = scene
        self.preview.tracks = []
        self.tracker = PersonTracker()
        self.last_pose_timestamp = -1
        self._pose_inputs.clear()
        if self.pose is not None:
            self.pose.set_scene(scene)
        self.preview.comparison_heads = ()
        if self.head_comparison is not None:
            self.head_comparison.set_scene(scene)
        self.tools.scene_changed()
        self.preview.update()

    def full_roi(self) -> None:
        if self.tools.player is not None:
            self.edit_status.setText("Return to live view before changing camera ROI or masks.")
            return
        self.cancel_edit()
        self.set_scene(replace(self.settings.scene, roi=Rect(0, 0, 1, 1)))
        self.edit_status.setText("Full frame ROI applied; existing exclusions retained.")

    def undo_mask(self) -> None:
        if self.tools.player is not None:
            self.edit_status.setText("Return to live view before changing camera ROI or masks.")
            return
        self.cancel_edit()
        self.set_scene(replace(self.settings.scene, exclusions=self.settings.scene.exclusions[:-1]))
        self.edit_status.setText("Last exclusion removed. Review the preview.")

    def allow_warning_test(self) -> bool:
        if self.tools.state in {"delay", "capturing"}:
            self.settings_status.setText(
                "Stop / Review Capture before enabling a warning test. Existing features are retained."
            )
            return False
        return True

    def open_test_controls(self) -> None:
        self.tabs.setCurrentWidget(self.warning_test)
        self.open_dashboard()

    def warning_test_silence(self, silent: bool) -> None:
        # Only the explicitly enabled synthetic test session controls this.
        # The live candidate counter remains completely disconnected.
        if silent:
            self.sound.stop()

    def warning_audio_enabled(self, enabled: bool) -> None:
        if enabled:
            self.sound.stop()

    def stop_all_sounds(self) -> None:
        self.sound.stop()
        if hasattr(self, "warning_test"):
            self.warning_test.stop_audio()

    def update_volume_label(self) -> None:
        self.volume_label.setText(f"Alert Volume: {self.settings.alert_volume:.0%}")

    def change_volume(self, delta: float) -> None:
        volume = round(max(0.0, min(1.0, self.settings.alert_volume + delta)), 2)
        self.settings = replace(self.settings, alert_volume=volume)
        self.update_volume_label()
        if self.sound.sink is not None:
            self.sound.sink.setVolume(volume)
        self.warning_test.volume_changed()

    def test_sound(self) -> None:
        if self.warning_test.enabled and self.warning_test.caregiver_silent:
            self.sound.stop()
            self.settings_status.setText(
                "Simulated caregiver silence blocks monitor Test Sound. Windows audio is unchanged."
            )
            return
        # Explicit Test Sound takes audio ownership without resolving an alert.
        self.warning_test.stop_audio()
        try:
            self.sound.play(self.settings.alert_volume)
            self.settings_status.setText("Test Sound uses the selected app volume. Windows volume is unchanged.")
        except Exception as error:
            self.settings_status.setText(f"Test Sound fault: {error}")

    def save(self) -> None:
        try:
            self.settings = self.read_controls()
            save_settings(self.settings)
            self.settings_status.setText("Saved a new local settings revision. Previous revisions retained.")
        except (OSError, ValueError, RuntimeError) as error:
            self.settings_status.setText(f"Settings were not saved: {error}")

    @property
    def comparison_active(self):
        return (self._head_preparing or self._head_enabled
                or getattr(self.head_comparison, "is_alive", False)
                or (self._head_prepare_thread is not None and self._head_prepare_thread.is_alive()))

    def start_head_comparison(self):
        if self.comparison_active or (self._head_cleanup_thread is not None and self._head_cleanup_thread.is_alive()):
            self.head_status.setText("Comparison is running or still stopping. Stop it first; an unfinished worker cannot be replaced.")
            return
        if self.tools.state in {"delay", "capturing"}:
            self.head_status.setText("Stop / Review calibration before a comparison. Existing features remain unchanged.")
            return
        if self.capture is None or self.tools.player is not None or self.capture.snapshot().state != "LIVE":
            self.head_status.setText("Start the live camera before a head comparison.")
            return
        self._head_request += 1
        request = self._head_request
        self._head_preparing = True
        self.head_status.setText("Preparing the explicit experimental model download if missing; existing files are never replaced. Calibration capture is disabled.")
        def prepare():
            try:
                from .head_model import prepare_head_model
                result = prepare_head_model()
            except Exception as error:
                result = type(error).__name__
            self.head_model_prepared.emit(request, result)
        self._head_prepare_thread = threading.Thread(target=prepare, name="head-model-preparation", daemon=True)
        self._head_prepare_thread.start()

    def finish_head_preparation(self, request, result):
        if request != self._head_request or not self._head_preparing or self.shut_down:
            return
        self._head_preparing = False
        if not isinstance(result, Path):
            self.head_status.setText(f"Experimental model preparation failed ({result}); existing files were preserved. Comparison did not start.")
            return
        if self.capture is None or self.tools.player is not None:
            return
        from .head_comparison import HeadComparator
        self.head_comparison = HeadComparator(result, self.settings.scene, min_score=self.face_score.currentData())
        self._head_enabled = True
        self.head_comparison.start()
        self.head_status.setText("Experimental face comparison initializing; Full pose tracks stay separate. Calibration capture is disabled.")

    def change_face_score(self):
        self.preview.comparison_heads = ()
        if self.head_comparison is not None:
            self.head_comparison.set_min_score(self.face_score.currentData())
        self.head_status.setText("Experimental score cutoff changed; waiting for fresh estimates. Full pose tracks and saved calibration are unchanged.")
        self.preview.update()

    def stop_head_comparison(self):
        self._head_request += 1
        self._head_preparing = False
        self._head_enabled = False
        self.preview.comparison_heads = ()
        worker = self.head_comparison
        if worker is not None and (self._head_cleanup_thread is None or not self._head_cleanup_thread.is_alive()):
            self._head_cleanup_thread = threading.Thread(target=worker.close, name="head-comparison-cleanup", daemon=True)
            self._head_cleanup_thread.start()
        if hasattr(self, "head_status"):
            self.head_status.setText("Head comparison stopping/off. Full pose observations remain separate; no experimental features were saved.")
        self.preview.update()

    def refresh_head_comparison(self, camera_live):
        worker = self.head_comparison
        if not self._head_enabled or worker is None:
            return
        error = worker.error
        result = worker.latest_result
        if (not camera_live or error or result is None
                or not 0 <= time.monotonic() - result.timestamp_ms / 1000 <= 1):
            self.preview.comparison_heads = ()
        else:
            self.preview.comparison_heads = result.heads
        stats = worker.stats
        detail = error or ("running" if worker.ready else "initializing")
        self.head_status.setText(
            f"Experimental face comparison {detail}, score cutoff {self.face_score.currentData():.0%}: "
            f"last 10s ({stats.diagnostic_frames} samples), no qualifying face {stats.no_face_frames} "
            f"(score-rejected only {getattr(stats, 'low_score_frames', 0)}); completed {stats.completed}, queue replacements {stats.dropped}. "
            "Magenta squares are current face estimates; Full pose IDs/counters stay separate. "
            "Samples are capped at 2 FPS and are not an accuracy score. Calibration capture is disabled; no imagery is saved.")

    def render_caregiver_status(self) -> None:
        snapshot = self.caregiver_counter.snapshot
        candidate = "none" if snapshot.candidate_id is None else f"P{snapshot.candidate_id}"
        state = ("Caregiver candidate confirmed — diagnostic only"
                 if snapshot.status == "confirmed" else snapshot.status)
        if snapshot.status in {"unselected", "unavailable"}:
            selected = hasattr(self, "tools") and self.tools.subject.state.selected
            state = ("Tyler unavailable; counter reset" if selected
                     else "Select Tyler in Calibration / Replay")
        reset_reason = (snapshot.reset_reason or "none").rstrip(".")
        self.caregiver_status.setText(
            f"LIVE SECOND-PERSON DIAGNOSTIC • {state} • candidate {candidate} • "
            f"{snapshot.elapsed:.1f} / 2.0 seconds\n"
            f"Resets: {snapshot.resets} • Last reset: {reset_reason}. "
            "No alert suppression or audio muting."
        )

    def observe_caregiver_status(self, tracks, captured_at, observation_time=None) -> None:
        # Use only source-mapped pose results after persistent Tyler selection is
        # updated. This is an observational counter, never a safety-mode input.
        subject_time = captured_at if observation_time is None else max(captured_at, observation_time)
        subject = self.tools.subject.eligible(tracks, subject_time)
        self.caregiver_counter.update(tracks, None if subject is None else subject.id, captured_at)
        self.caregiver_counter.tick(time.monotonic())
        self.render_caregiver_status()

    def refresh(self) -> None:
        self.face_share_status.setText(self.facial_export.status)
        if self.facial_export.crop is None:
            self.preview.face_crop = None
        epoch = self.tools.subject.state.selection_epoch
        if epoch != self._caregiver_subject_epoch:
            self.caregiver_counter.reset("Tyler designation changed; previous confirmation cleared.")
            self._caregiver_subject_epoch = epoch
        self.caregiver_counter.tick(time.monotonic())
        self.render_caregiver_status()
        self.tools.tick()
        if self.tools.render_replay():
            return
        if self.capture is None:
            return
        metrics = self.capture.snapshot()
        self.camera_summary.setText(f"Camera: {metrics.state} • observation only")
        self.tools.show_zones()
        age = "no frames" if metrics.frame_age is None else f"{metrics.frame_age:.2f}s old"
        self.health.setText(
            f"Camera: {metrics.state} • {metrics.detail}\n"
            f"{metrics.actual_width} × {metrics.actual_height} • {metrics.actual_fourcc} • "
            f"captured {metrics.delivered_fps:.1f} FPS / received {metrics.received_fps:.1f} FPS • {age}\n"
            f"Brightness {metrics.brightness or 0:.1f} • blur metric {metrics.blur or 0:.1f} • "
            f"read failures {metrics.read_failures} • reconnects {metrics.reconnect_events}"
        )
        if metrics.state != self.last_tray_state:
            self.last_tray_state = metrics.state
            self.tray.setIcon(self.status_icon("#58dfb1" if metrics.state == "LIVE" else "#e9bb64"))
            self.tray.setToolTip(f"Tyler Safety Monitor • {metrics.state} • alerts disabled")
            if metrics.state == "FAULT" and self.tray_available:
                self.tray.showMessage("Camera unavailable", "Open dashboard to retry. Emergency alerts are disabled.",
                                      QSystemTrayIcon.MessageIcon.Warning)
        packet = self.capture.latest_frame()
        if packet is not None and packet.sequence != self.last_sequence and metrics.state == "LIVE":
            self.last_sequence = packet.sequence
            self.preview.set_frame(packet.image)
            if self._head_enabled and self.head_comparison is not None:
                self.head_comparison.submit(packet.image, int(packet.captured_at * 1000))
            if self.pose is not None:
                self._model_timestamp = max(int(packet.captured_at * 1000), self._model_timestamp + 1)
                if self.pose.submit(packet.image, self._model_timestamp):
                    self._pose_inputs[self._model_timestamp] = (packet.sequence, packet.captured_at)
                    while len(self._pose_inputs) > 256:
                        self._pose_inputs.pop(next(iter(self._pose_inputs)))
        if self.pose is not None:
            result = self.pose.latest_result
            stats = self.pose.stats
            if result is not None and result.timestamp_ms > self.last_pose_timestamp:
                self.last_pose_timestamp = result.timestamp_ms
                self.last_pose_seen_at = result.timestamp_ms / 1000
                if not 0 <= time.monotonic() - self.last_pose_seen_at <= 1.0:
                    self.preview.tracks = []
                    self.caregiver_counter.reset("Stale pose result; current people unavailable.")
                    self.render_caregiver_status()
                else:
                    try:
                        self.preview.tracks = self.tracker.update(result.observations, self.last_pose_seen_at)
                        source = self._pose_inputs.get(result.timestamp_ms)
                        # Unmatched native results may display, but must never be
                        # recorded with an invented frame index or source time.
                        if source is not None:
                            self.tools.observe(result, self.preview.tracks, *source)
                            self.observe_caregiver_status(self.preview.tracks, source[1], self.last_pose_seen_at)
                        else:
                            self.caregiver_counter.reset("Pose result has no mapped source frame.")
                            self.render_caregiver_status()
                    except ValueError:
                        self.preview.tracks = []
                        self.caregiver_counter.reset("Invalid pose/track observation.")
                        self.render_caregiver_status()
            error = self.pose.error
            pose_state = error or ("two-person capacity; candidates only" if getattr(self.pose, "ready", True)
                                   else "initializing local model")
            self.pose_status.setText(f"Pose: {pose_state} • "
                                     f"submitted {stats.submitted} / completed {stats.completed} / skipped {stats.dropped}")
            self.tracking_status.setText(
                "Head rings show current detections; amber ID text means uncertain identity. "
                + f"Model: raw poses {getattr(stats, 'raw_poses', 0)}, accepted heads {getattr(stats, 'accepted_heads', 0)}. "
                + f"Model last 10s ({getattr(stats, 'diagnostic_frames', 0)} results): "
                + f"no native pose {getattr(stats, 'no_pose_frames', 0)}, "
                + f"pose present but head rejected {getattr(stats, 'rejected_head_frames', 0)}. "
                + self.tracker.diagnostics.summary())
        self.refresh_head_comparison(metrics.state == "LIVE")
        if metrics.state != "LIVE" or time.monotonic() - self.last_pose_seen_at > 1.0:
            if metrics.state != "LIVE":
                self.caregiver_counter.reset("Camera not live; current people unavailable.")
                self.render_caregiver_status()
            self.tracking_status.setText("Tracking unavailable: no current pose result. Previous positions are not held.")
            self.preview.tracks = []
            self.tools.last_live_tracks = []
            self.tools.refresh_subject_status()
            self.tools.trajectory.clear()
            self.preview.trajectory_segments = {}
            if self.tools.state in {"delay", "capturing"}:
                self.tools.stop_capture("Camera or pose observations unavailable; uncertainty remains visible.")
        self.preview.update()

    def shutdown(self) -> None:
        if self.shut_down:
            return
        self.shut_down = True
        self.timer.stop()
        self.simulation.shutdown()
        self.warning_test.close_resources()
        self.hotkeys.close()
        self.pause_camera()
        self.facial_export.close()
        if self._cleanup_thread is not None:
            # Exiting may wait for bounded cleanup; ordinary controls never do.
            self._cleanup_thread.join(timeout=3.5)
        if self._head_cleanup_thread is not None:
            self._head_cleanup_thread.join(timeout=1.5)
        self.tray.hide()
