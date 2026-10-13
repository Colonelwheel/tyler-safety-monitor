"""Full dashboard workspace regressions with frozen synthetic clocks and fake I/O."""
import os
from pathlib import Path
from types import SimpleNamespace
import threading

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest
from PySide6.QtCore import QObject, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QToolButton

from tyler_safety_monitor import dashboard as ui, hotkeys, hotkey_ui, warning_ui
from tyler_safety_monitor.caregiver_status import CaregiverStatus
from tyler_safety_monitor.settings import AppSettings
from tyler_safety_monitor.camera import FramePacket
from tyler_safety_monitor.scene import Rect, SceneConfig


class FakeHotkeys(QObject):
    activated = Signal(str)
    changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bindings = {action: None for action in hotkeys.ACTIONS}
        self.status = "Synthetic mappings only"
        self.closed = False

    def close(self):
        self.closed = True


class FakeSound:
    def __init__(self):
        self.sink = None
        self.played = []
        self.stopped = 0

    def play(self, volume):
        self.played.append(volume)

    def stop(self):
        self.stopped += 1


class FakeAudio:
    status = "Synthetic speech output only"

    def __init__(self):
        self.updates = []
        self.stopped = 0

    def update(self, *args):
        self.updates.append(args)

    def stop(self):
        self.stopped += 1


class FakeTray:
    ActivationReason = QSystemTrayIcon.ActivationReason

    @staticmethod
    def isSystemTrayAvailable():
        return False

    def __init__(self, *args):
        self.activated = SimpleNamespace(connect=lambda callback: None)

    def setToolTip(self, *args):
        pass

    def setContextMenu(self, *args):
        pass

    def hide(self):
        pass


@pytest.fixture
def window(monkeypatch):
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    font_path = Path(r"C:\Windows\Fonts\segoeui.ttf")
    if font_path.is_file():
        QFontDatabase.addApplicationFont(str(font_path))
    monkeypatch.setattr(ui, "TestSound", FakeSound)
    monkeypatch.setattr(ui, "QSystemTrayIcon", FakeTray)
    monkeypatch.setattr(ui, "load_settings", lambda: (AppSettings(), "Synthetic defaults"))
    monkeypatch.setattr(ui, "save_settings", lambda *args: pytest.fail("No settings writes"))
    monkeypatch.setattr(ui, "CameraCapture", lambda *args: pytest.fail("No hardware"))
    monkeypatch.setattr(hotkeys, "GlobalHotkeys", FakeHotkeys)
    monkeypatch.setattr(hotkey_ui, "load_bindings", lambda *args, **kwargs: (
        {action: None for action in hotkeys.ACTIONS}, "Synthetic mappings only"))
    monkeypatch.setattr(warning_ui, "request_windows_foreground", lambda *args: False)
    view = ui.Dashboard(Path("unused-synthetic-model.task"), enable_camera=False)
    view.timer.stop()
    view.simulation.timer.stop()
    view.warning_test.timer.stop()
    view.warning_test.audio_factory = FakeAudio
    yield view
    view.shutdown()
    assert view.hotkeys.closed
    view.deleteLater()
    app.processEvents()


def settle(window):
    window.centralWidget().layout().activate()
    for _ in range(4):
        QApplication.instance().processEvents()


def widget_rect(widget, ancestor):
    return QRect(widget.mapTo(ancestor, QPoint(0, 0)), widget.size())


def assert_visible_control(control, owner):
    assert control.isVisible()
    assert control.minimumHeight() >= 60
    assert control.height() >= 60
    assert owner.rect().contains(widget_rect(control, owner))


def assert_global_controls(window):
    for control in (window.capture_stop, *window.volume_controls):
        assert_visible_control(control, window.centralWidget())
    assert window.caregiver_status.isVisible()


def assert_tabs_fit(window):
    bar = window.tabs.tabBar()
    assert window.tabs.count() == 5
    assert [bar.tabText(index) for index in range(5)] == [
        "Camera", "Calibration", "Simulation", "Test Alerts", "Hotkeys"]
    assert [window.tabs.tabToolTip(index) for index in range(5)] == [
        "Camera / Masks", "Calibration / Replay", "Simulation", "Test Alerts", "Hotkeys"]
    assert bar.height() >= 38
    for index in range(5):
        assert bar.rect().contains(bar.tabRect(index)), (
            index, bar.tabRect(index), bar.rect())
    assert not any(control.isVisible() for control in bar.findChildren(QToolButton))


@pytest.mark.parametrize("tab_index", range(5))
def test_short_dashboard_exposes_all_tabs_and_global_controls(window, tab_index):
    window.resize(1262, 641)
    window.tabs.setCurrentIndex(tab_index)
    window.show()
    settle(window)
    assert window.width() <= 1262 and window.height() <= 641
    assert_tabs_fit(window)
    assert_global_controls(window)
    active = window.tabs.widget(tab_index)
    scroll = active if tab_index < 2 else (
        window.simulation.scroll if tab_index == 2 else
        window.warning_test.scroll if tab_index == 3 else window.hotkey_panel.scroll)
    assert scroll.horizontalScrollBar().maximum() == 0


@pytest.mark.parametrize("tab_index", [2, 3])
def test_testing_workspace_has_readable_details_and_reachable_primary_actions(window, tab_index):
    window.resize(1262, 641)
    window.tabs.setCurrentIndex(tab_index)
    window.show()
    settle(window)
    assert window.tabs.width() > window.preview.width()
    assert_tabs_fit(window)
    assert_global_controls(window)
    if tab_index == 3:
        panel = window.warning_test
        assert panel.scroll.viewport().height() >= 180
        controls = (
            panel.enable_button, panel.cancel_button, panel.start_button,
            panel.night_button, panel.fall_button, panel.choking_button,
            panel.pause_button, panel.stop_audio_button,
        )
    else:
        panel = window.simulation
        assert panel.scroll.viewport().height() >= 180
        controls = (panel.cancel_button, panel.play_button)
    for control in controls:
        assert_visible_control(control, panel)
        assert control.width() >= control.minimumSizeHint().width()
    assert panel.scroll.horizontalScrollBar().maximum() == 0


@pytest.mark.parametrize("tab_index", [2, 3])
def test_enlarged_text_and_resize_keep_testing_actions_visible_without_horizontal_scroll(window, tab_index):
    window.setStyleSheet(window.styleSheet() + "\nQWidget {font-size:18px;}")
    window.tabs.setCurrentIndex(tab_index)
    window.resize(1100, 700)
    window.show()
    settle(window)
    assert window.width() <= 1100 and window.height() <= 700
    assert_tabs_fit(window)
    assert_global_controls(window)
    panel = window.simulation if tab_index == 2 else window.warning_test
    controls = (panel.cancel_button, panel.play_button) if tab_index == 2 else (
        panel.enable_button, panel.cancel_button, panel.choking_button,
        panel.pause_button, panel.stop_audio_button,
    )
    for control in controls:
        assert_visible_control(control, panel)
        assert control.width() >= control.minimumSizeHint().width()
    assert panel.scroll.viewport().height() >= 80
    assert panel.scroll.horizontalScrollBar().maximum() == 0
    window.resize(1262, 641)
    settle(window)
    assert_global_controls(window)
    for control in controls:
        assert_visible_control(control, panel)


def test_switching_workspace_preserves_clocks_sessions_audio_settings_and_candidate_isolation(window):
    clock = SimpleNamespace(value=max(window.warning_test.clock(), window.simulation.clock()) + 1.)
    window.warning_test.clock = lambda: clock.value
    window.simulation.clock = lambda: clock.value
    window.simulation.runner.play(clock.value)
    window.warning_test.enable_session()
    window.warning_test.toggle_audio()
    clock.value += 1.
    window.warning_test.command("choking")
    window.warning_test.warning.hide()  # Native visibility is outside this geometry check.
    sentinel = object()
    window.tools.samples.append(sentinel)
    window.caregiver_counter._snapshot = CaregiverStatus(
        "confirmed", 2., 7, "Synthetic diagnostic only", 0)
    window.render_caregiver_status()

    settings = window.settings
    bindings = dict(window.hotkeys.bindings)
    test_engine = window.warning_test.engine
    test_snapshot = window.warning_test.snapshot
    test_messages = window.warning_test.messaging.records
    test_session = window.warning_test.messaging.session_id
    audio = window.warning_test.audio
    audio_state = (list(audio.updates), audio.stopped)
    test_clock = (window.warning_test.position, window.warning_test._anchor,
                  window.warning_test.playing)
    runner = window.simulation.runner
    quiet_snapshot = runner.snapshot
    quiet_clock = (runner.position(clock.value), runner._anchor, runner.playing)
    quiet_session = runner.messaging.session_id

    window.resize(1262, 641)
    window.show()
    for tab_index in (3, 2, 4, 0, 1, 3, 2):
        window.tabs.setCurrentIndex(tab_index)
        settle(window)
        assert_global_controls(window)
        assert window.settings is settings
        assert window.hotkeys.bindings == bindings
        assert window.tools.samples == [sentinel]
        assert window.warning_test.engine is test_engine
        assert window.warning_test.snapshot == test_snapshot
        assert window.warning_test.messaging.records == test_messages
        assert window.warning_test.messaging.session_id == test_session
        assert window.warning_test.enabled and window.warning_test.audio_enabled
        assert window.warning_test.audio is audio
        assert (audio.updates, audio.stopped) == audio_state
        assert (window.warning_test.position, window.warning_test._anchor,
                window.warning_test.playing) == test_clock
        assert window.simulation.runner is runner
        assert runner.snapshot == quiet_snapshot
        assert (runner.position(clock.value), runner._anchor, runner.playing) == quiet_clock
        assert runner.messaging.session_id == quiet_session
        assert not window.warning_test.snapshot.caregiver
        assert not window.warning_test.snapshot.choking_silent
        assert "diagnostic" in window.caregiver_status.text().lower()
        assert window.capture is None and window.pose is None


class WorkspaceFacePublisher:
    """Detached generated frames only; no shared memory or consumer connection."""
    def __init__(self, name=None):
        self.frames = []
        self.ready = threading.Event()
        self.invalidated = 0
        self.closed = False

    def publish(self, *args):
        self.frames.append(args)
        self.ready.set()

    def invalidate(self):
        self.invalidated += 1

    def close(self):
        self.closed = True


class WorkspaceFaceCamera:
    def __init__(self):
        self.stopped = False
        self.set_packet(1, 90)

    def set_packet(self, number, value):
        image = np.full((100, 200, 3), value, np.uint8)
        image.flags.writeable = False
        self.packet = FramePacket(image, (1 << 48) + number, 10.)

    def latest_frame(self):
        return self.packet

    def snapshot(self):
        return SimpleNamespace(state="LIVE")

    def stop(self):
        self.stopped = True


def prepare_workspace_face_source(window):
    scene = SceneConfig(Rect(.1, .15, .6, .7), (Rect(.3, .4, .08, .08),))
    window.set_scene(scene)
    window.capture = WorkspaceFaceCamera()
    window.preview.set_frame(window.capture.packet.image)
    # Real exporter reducer/worker with a fixed fresh clock and fake publisher.
    window.facial_export.clock = lambda: 10.1
    publishers = []

    def publisher_factory(name=None):
        publisher = WorkspaceFacePublisher(name)
        publishers.append(publisher)
        return publisher

    window.facial_export.publisher_factory = publisher_factory
    return scene, publishers


def tap_face_corner(window, x, y):
    """Tap according to the current letterboxed geometry, never old widget bounds."""
    preview = window.preview
    area = preview.image_rect()
    point = QPoint(round(area.x() + x * area.width()),
                   round(area.y() + y * area.height()))
    expected = ((point.x() - area.x()) / area.width(),
                (point.y() - area.y()) / area.height())
    QTest.mouseClick(preview, Qt.MouseButton.LeftButton, pos=point)
    return expected


@pytest.mark.parametrize("first_size, second_size", [
    ((1262, 641), (1100, 700)), ((1100, 700), (1262, 641)),
])
def test_pending_face_corner_survives_workspace_resize_and_uses_current_image_mapping(
        window, first_size, second_size):
    scene, publishers = prepare_workspace_face_source(window)
    settings = window.settings
    window.resize(*first_size)
    window.tabs.setCurrentIndex(0)
    window.show()
    settle(window)
    window.begin_face_region()
    first_corner = tap_face_corner(window, .2, .3)
    assert window.preview.pending_corner == first_corner
    assert window.edit_mode == "face_crop"
    assert window.facial_export.crop is None and not window.facial_export.enabled

    window.tabs.setCurrentIndex(3)
    window.resize(*second_size)
    settle(window)
    assert window.preview.pending_corner == first_corner
    assert window.edit_mode == "face_crop"
    second_corner = tap_face_corner(window, .5, .6)
    expected = Rect.from_corners(*first_corner, *second_corner)
    assert window.facial_export.crop == expected
    assert window.preview.face_crop == expected
    assert (expected.x, expected.y, expected.width, expected.height) == pytest.approx(
        (.2, .3, .3, .3), abs=.008)
    assert window.preview.pending_corner is None and window.edit_mode is None
    assert window.settings is settings and window.settings.scene == scene
    assert window.preview.scene == scene
    assert not window.facial_export.enabled and not publishers
    assert window.facial_export._thread is None


def test_active_face_export_retains_worker_source_crop_and_masks_across_workspace_changes(window):
    scene, publishers = prepare_workspace_face_source(window)
    settings = window.settings
    camera = window.capture
    exporter = window.facial_export
    window.resize(1262, 641)
    window.show()
    settle(window)
    window.begin_face_region()
    tap_face_corner(window, .2, .3)
    tap_face_corner(window, .5, .6)
    crop = exporter.crop
    assert not exporter.enabled and not publishers
    window.enable_face_sharing()  # Selection/layout never enables it implicitly.
    assert exporter.enabled and len(publishers) == 1
    publisher = publishers[0]
    assert publisher.ready.wait(.5), exporter.status
    worker = exporter._thread
    context = (exporter._source, exporter._capture_generation, exporter._scene_generation)

    for tab_index, size in ((3, (1100, 700)), (2, (1262, 641)),
                            (4, (1100, 700)), (1, (1262, 641)), (0, (1100, 700))):
        window.tabs.setCurrentIndex(tab_index)
        window.resize(*size)
        settle(window)
        assert window.facial_export is exporter and exporter.enabled
        assert exporter._thread is worker and worker.is_alive()
        assert exporter._publisher is publisher and not publisher.closed
        assert (exporter._source, exporter._capture_generation, exporter._scene_generation) == context
        assert exporter.crop is crop and window.preview.face_crop is crop
        assert window.capture is camera and not camera.stopped
        assert window.settings is settings and window.settings.scene == scene
        assert window.preview.scene == scene
        assert len(publishers) == 1 and publisher.invalidated == 0
        assert len(publisher.frames) == 1  # Geometry cannot republish duplicate sequence.

    publisher.ready.clear()
    camera.set_packet(2, 130)
    assert publisher.ready.wait(.5), exporter.status
    image, captured, sequence, generation, scene_generation = publisher.frames[-1]
    x, y, width, height = crop.to_pixels(200, 100)
    assert image.shape == (height, width, 3)  # No upscaling.
    assert captured == camera.packet.captured_at and sequence == camera.packet.sequence
    assert generation == exporter._camera_generation
    assert scene_generation == context[2]
    mask_x = int(.34 * 200) - x
    mask_y = int(.44 * 100) - y
    assert np.all(image[mask_y, mask_x] == 0)
    assert np.all(image[0, 0] == 130)
    assert np.all(camera.packet.image == 130) and not camera.packet.image.flags.writeable
    assert len(publisher.frames) == 2

    window.disable_face_sharing()
    worker.join(timeout=.5)
    assert not exporter.enabled and not worker.is_alive()
    assert publisher.closed and publisher.invalidated >= 1
    assert exporter.crop is crop and window.capture is camera
    assert window.settings is settings and not camera.stopped
    window.tabs.setCurrentIndex(3)
    window.resize(1262, 641)
    settle(window)
    assert not exporter.enabled and len(publishers) == 1


def test_unselected_face_sharing_stays_off_during_workspace_layout_changes(window):
    scene, publishers = prepare_workspace_face_source(window)
    settings = window.settings
    exporter = window.facial_export
    window.show()
    for tab_index, size in ((0, (1262, 641)), (3, (1100, 700)), (2, (1262, 641)),
                            (4, (1100, 700)), (1, (1262, 641))):
        window.tabs.setCurrentIndex(tab_index)
        window.resize(*size)
        settle(window)
        assert not exporter.enabled and exporter.crop is None
        assert exporter._thread is None and exporter._publisher is None
        assert window.preview.face_crop is None and not publishers
        assert window.settings is settings and window.settings.scene == scene
