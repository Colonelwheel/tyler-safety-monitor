"""One-action dismissal integration; synthetic clocks/devices/output only."""
import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtTextToSpeech import QTextToSpeech
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from tyler_safety_monitor import dashboard as ui, hotkeys, hotkey_ui, warning_ui
from tyler_safety_monitor.alert_audio import AlertAudio
from tyler_safety_monitor.caregiver_status import CaregiverStatus
from tyler_safety_monitor.scene import Rect
from tyler_safety_monitor.settings import AppSettings
from tyler_safety_monitor.simulation_state import Incident, Mode
from tyler_safety_monitor.test_ui import TestPanel


class FakeAudio:
    status = "Synthetic alert output"

    def __init__(self):
        self.key = None
        self.updates = []
        self.stopped = 0

    def update(self, key, text, repeating, volume):
        if key != self.key:
            self.updates.append((key, text, repeating, volume))
        self.key = key

    def stop(self):
        self.key = None
        self.stopped += 1


class FakeSound:
    def __init__(self):
        self.sink = None
        self.active = False
        self.played = []
        self.stopped = 0

    def play(self, volume):
        self.active = True
        self.played.append(volume)

    def stop(self):
        self.active = False
        self.stopped += 1


class FakeHotkeys(QObject):
    activated = Signal(str)
    changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bindings = {action: None for action in hotkeys.ACTIONS}
        self.status = "Synthetic hotkeys only"
        self.closed = False

    def close(self):
        self.closed = True


class FakeTray:
    ActivationReason = QSystemTrayIcon.ActivationReason

    @staticmethod
    def isSystemTrayAvailable():
        return False

    def __init__(self, *args):
        self.activated = SimpleNamespace(connect=lambda callback: None)
        self.menu = None

    def setToolTip(self, *args):
        pass

    def setContextMenu(self, menu):
        self.menu = menu

    def hide(self):
        pass


@pytest.fixture(scope="module")
def application():
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    font_path = Path(r"C:\Windows\Fonts\segoeui.ttf")
    if font_path.is_file():
        QFontDatabase.addApplicationFont(str(font_path))
    return app


@pytest.fixture
def panel(application, monkeypatch):
    monkeypatch.setattr(warning_ui, "request_windows_foreground", lambda *args: False)
    clock = SimpleNamespace(value=100.)
    widget = TestPanel(clock=lambda: clock.value, audio_factory=FakeAudio)
    widget.timer.stop()
    yield widget, clock
    widget.close_resources()
    widget.deleteLater()
    application.processEvents()


@pytest.fixture
def window(application, monkeypatch):
    monkeypatch.setattr(ui, "TestSound", FakeSound)
    monkeypatch.setattr(ui, "QSystemTrayIcon", FakeTray)
    monkeypatch.setattr(ui, "load_settings", lambda: (AppSettings(), "Synthetic defaults"))
    monkeypatch.setattr(ui, "save_settings", lambda *args: pytest.fail("No settings writes"))
    monkeypatch.setattr(ui, "CameraCapture", lambda *args: pytest.fail("No camera"))
    monkeypatch.setattr(hotkeys, "GlobalHotkeys", FakeHotkeys)
    monkeypatch.setattr(hotkey_ui, "load_bindings", lambda *args, **kwargs: (
        {action: None for action in hotkeys.ACTIONS}, "No saved personal bindings"))
    monkeypatch.setattr(warning_ui, "request_windows_foreground", lambda *args: False)
    view = ui.Dashboard(Path("unused-synthetic-model.task"), enable_camera=False)
    view.timer.stop()
    view.simulation.timer.stop()
    view.warning_test.timer.stop()
    clock = SimpleNamespace(value=100.)
    view.warning_test.clock = lambda: clock.value
    view.warning_test.audio_factory = FakeAudio
    yield view, clock
    view.shutdown()
    assert view.hotkeys.closed
    view.deleteLater()
    application.processEvents()


def advance(widget, clock, seconds):
    clock.value += seconds
    widget.refresh()


def safe(widget, clock):
    widget.set_synthetic_evidence(
        posture="safe", subject_valid=True, calibrated=True, safe_confirmed=True)
    advance(widget, clock, .1)


def caregiver(widget, clock):
    widget.set_synthetic_evidence(
        posture="safe", subject_valid=True,
        caregiver_id="synthetic-helper", caregiver_valid=True)
    for _ in range(21):
        advance(widget, clock, .1)
    assert widget.snapshot.caregiver


@pytest.mark.parametrize("action", ["cancel", "resolve"])
@pytest.mark.parametrize("incident_action", ["fall", "choking"])
def test_dismiss_resolves_stops_current_output_and_preserves_opt_in_for_new_manual_alert(
        panel, action, incident_action):
    widget, clock = panel
    widget.enable_session()
    widget.toggle_audio()
    widget.volume = lambda: .3
    widget.command(incident_action)
    assert widget.audio.key is not None and widget.warning.isVisible()
    engine, messaging, audio = widget.engine, widget.messaging, widget.audio
    history = messaging.records
    before = widget.snapshot
    changes = []
    widget.audio_enabled_changed.connect(changes.append)

    assert widget.command(action)
    assert widget.engine is engine and widget.messaging is messaging and widget.audio is audio
    assert widget.audio_enabled and changes == []
    assert widget.audio.key is None and not widget.warning.isVisible()
    assert widget.snapshot.incident == Incident.RESOLVED and not widget.snapshot.choking
    assert widget.snapshot.remaining is None
    assert widget.snapshot.episode_id == before.episode_id
    assert widget.snapshot.message_count == before.message_count
    assert widget.messaging.records == history
    effects = widget.snapshot.effects
    widget.dismiss()
    assert widget.snapshot.effects == effects  # Duplicate dismiss creates no new episode/effect.
    advance(widget, clock, 600)
    assert widget.snapshot.message_count == before.message_count
    assert widget.messaging.records == history
    assert widget.audio.key is None and not widget.warning.isVisible()

    advance(widget, clock, .1)
    widget.command("choking")
    assert widget.snapshot.episode_id > before.episode_id
    assert widget.snapshot.choking and widget.audio.key is not None
    assert widget.audio.updates[-1][3] == .3


@pytest.mark.parametrize("route", [
    "dashboard_button", "warning_button", "escape", "warning_close", "tray", "saved_cancel"])
def test_every_cancellation_route_stops_both_output_owners_and_preserves_other_features(
        window, route):
    view, clock = window
    widget = view.warning_test
    widget.enable_session()
    widget.toggle_audio()
    widget.command("choking")
    # Owners are independent. Simulate a still-playing manual tone without
    # overriding opt-in through the normal mutually exclusive Test Sound action.
    view.sound.play(view.settings.alert_volume)
    assert view.sound.active and widget.audio.key is not None
    sentinel = object()
    view.tools.samples.append(sentinel)
    crop = Rect(.1, .2, .3, .4)
    view.facial_export.select_crop(crop)
    view.caregiver_counter._snapshot = CaregiverStatus(
        "confirmed", 2., 7, "Synthetic candidate diagnostic only", 3)
    view.hotkeys.bindings["cancel"] = hotkeys.HotkeyBinding("F8", ctrl=True)
    view.hotkeys.bindings["contact_911"] = hotkeys.HotkeyBinding("F9", ctrl=True)
    settings, runner = view.settings, view.simulation.runner
    counter = view.caregiver_counter.snapshot
    bindings = dict(view.hotkeys.bindings)
    frame_source = view.facial_export._source

    if route == "dashboard_button":
        QTest.mouseClick(widget.cancel_button, Qt.MouseButton.LeftButton)
    elif route == "warning_button":
        QTest.mouseClick(widget.warning.cancel_button, Qt.MouseButton.LeftButton)
    elif route == "escape":
        QTest.keyClick(widget.warning, Qt.Key.Key_Escape)
    elif route == "warning_close":
        widget.warning.close()
    elif route == "tray":
        action = next(action for action in view.tray.menu.actions()
                      if "Dismiss" in action.text())
        action.trigger()
    else:
        view.hotkeys.activated.emit("cancel")  # Saved action ID is unchanged.

    assert widget.snapshot.incident == Incident.RESOLVED
    assert not view.sound.active and widget.audio.key is None
    assert widget.audio_enabled and not widget.warning.isVisible()
    assert view.settings is settings and view.simulation.runner is runner
    assert view.tools.samples == [sentinel]
    assert view.hotkeys.bindings == bindings and not view.hotkeys.closed
    assert view.caregiver_counter.snapshot == counter
    assert view.facial_export.crop is crop and view.facial_export._source is frame_source
    assert not view.facial_export.enabled and view.capture is None and view.pose is None


@pytest.mark.parametrize("action", ["cancel", "resolve"])
def test_disabled_dismiss_stops_manual_tone_without_starting_session_or_audio(window, action):
    view, _ = window
    widget = view.warning_test
    before = widget.snapshot
    view.test_sound()
    assert view.sound.active and not widget.enabled and widget.audio is None
    assert not widget.command(action)
    assert not view.sound.active
    assert not widget.enabled and not widget.playing and not widget.audio_enabled
    assert widget.audio is None and widget.snapshot == before
    assert not widget.warning.isVisible()


def test_paused_dismiss_keeps_frozen_clock_and_audio_opt_in(panel):
    widget, clock = panel
    widget.enable_session()
    widget.toggle_audio()
    widget.command("choking")
    widget.toggle_pause()
    position = widget.position
    assert widget.warning.isVisible() and widget.audio.key is None
    widget.dismiss()
    advance(widget, clock, 600)
    assert not widget.playing and widget.position == position
    assert widget.audio_enabled and widget.snapshot.incident == Incident.RESOLVED
    assert widget.snapshot.message_count == 1 and not widget.warning.isVisible()
    widget.toggle_pause()
    advance(widget, clock, 60)
    assert widget.snapshot.message_count == 1 and widget.audio.key is None


@pytest.mark.parametrize("cancel_time, submitted", [(8., 0), (8.001, 1)])
def test_dismiss_at_and_after_deadline_stops_future_attempts_without_erasing_submission(
        panel, cancel_time, submitted):
    widget, clock = panel
    widget.enable_session()
    widget.command("fall")
    clock.value += cancel_time  # Dismiss wins equality; late expiry is preserved.
    widget.dismiss()
    assert widget.snapshot.message_count == submitted
    assert len(widget.messaging.records) == 0  # Unsubmitted elapsed intents are consumed, not sent.
    history = widget.messaging.records
    advance(widget, clock, 600)
    assert widget.messaging.records == history
    assert widget.snapshot.incident == Incident.RESOLVED and not widget.warning.isVisible()


@pytest.mark.parametrize("outcome", ["failed", "unknown"])
def test_dismiss_retains_ten_attempt_cap_and_new_choking_starts_fresh_budget(panel, outcome):
    widget, clock = panel
    widget.enable_session()
    widget.messaging.set_outcome(outcome)
    widget.command("choking")
    for _ in range(9):
        advance(widget, clock, 60)
    assert widget.snapshot.message_count == len(widget.messaging.records) == 10
    history, old_episode = widget.messaging.records, widget.snapshot.episode_id
    widget.dismiss()
    advance(widget, clock, 600)
    assert widget.messaging.records == history and widget.snapshot.message_count == 10
    widget.command("fall")
    advance(widget, clock, 8)
    assert widget.snapshot.message_count == 1
    fall_episode = widget.snapshot.episode_id
    advance(widget, clock, .1)
    widget.command("choking")
    assert widget.snapshot.episode_id > fall_episode > old_episode
    assert widget.snapshot.message_count == 1 and len(widget.messaging.records) == 12
    assert widget.messaging.records[:10] == history


def test_delayed_delivery_and_reply_cannot_reopen_dismissed_warning_or_repeat(panel):
    widget, clock = panel
    widget.enable_session()
    widget.toggle_audio()
    widget.messaging.set_outcome("delayed", 5)
    widget.command("choking")
    advance(widget, clock, .1)
    reply = widget.messaging.make_reply(widget.position)
    old_snapshot = widget.snapshot
    message = widget.messaging.records[0]
    widget.dismiss()
    output_count = len(widget.audio.updates)
    assert not widget.receive_simulated_reply(reply)
    advance(widget, clock, 60)
    assert widget.messaging.records[0].message_id == message.message_id
    assert widget.messaging.records[0].status == "delivered"  # Submitted work remains history.
    assert widget.messaging.sync(old_snapshot, now=widget.position) == ()
    widget.render()
    assert widget.snapshot.message_count == 1 and len(widget.messaging.records) == 1
    assert widget.snapshot.incident == Incident.RESOLVED and not widget.warning.isVisible()
    assert widget.audio.key is None and len(widget.audio.updates) == output_count


@pytest.mark.parametrize("gap, expected", [(.4, Mode.ARMED), (.400001, Mode.READY)])
def test_dismiss_obeys_fresh_safe_boundary_without_creating_safe_evidence(panel, gap, expected):
    widget, clock = panel
    clock.value = 0.  # Stable source subtraction: .5 - .1 equals the configured .4.
    widget.enable_session()
    safe(widget, clock)
    assert widget.snapshot.mode == Mode.ARMED
    widget.command("choking")
    clock.value += gap  # No new observation/tick: command must check freshness itself.
    widget.dismiss()
    assert widget.snapshot.mode == expected
    assert widget.snapshot.incident == Incident.RESOLVED
    if expected == Mode.READY:
        safe(widget, clock)
        assert widget.snapshot.mode == Mode.ARMED


@pytest.mark.parametrize("posture, subject_valid", [
    ("severe", True), ("lean", True), ("unknown", False)])
def test_dismiss_waits_for_safe_confirmation_and_same_unsafe_facts_do_not_retrigger(
        panel, posture, subject_valid):
    widget, clock = panel
    widget.enable_session()
    safe(widget, clock)
    widget.set_synthetic_evidence(posture=posture, subject_valid=subject_valid, calibrated=True)
    advance(widget, clock, .1)
    widget.command("choking")
    widget.dismiss()
    assert widget.snapshot.mode == Mode.READY and widget.snapshot.incident == Incident.RESOLVED
    episode = widget.snapshot.episode_id
    for _ in range(20):
        advance(widget, clock, .1)
    assert widget.snapshot.episode_id == episode
    assert widget.snapshot.message_count == 1 and not widget.warning.isVisible()
    safe(widget, clock)
    assert widget.snapshot.mode == Mode.ARMED and widget.snapshot.incident == Incident.NONE


@pytest.mark.parametrize("protected_mode", [Mode.NIGHT, Mode.FAULT, Mode.AWAY])
def test_dismiss_respects_deliberate_and_fault_modes(panel, protected_mode):
    widget, clock = panel
    widget.enable_session()
    if protected_mode == Mode.NIGHT:
        widget.command("night")
    elif protected_mode == Mode.FAULT:
        widget.set_synthetic_evidence(fault=True)
        advance(widget, clock, .1)
    else:
        caregiver(widget, clock)
        widget.set_synthetic_evidence(paired_exit=True)
        advance(widget, clock, .1)
    widget.command("choking")
    assert widget.snapshot.mode == protected_mode
    widget.dismiss()
    assert widget.snapshot.mode == protected_mode
    assert widget.snapshot.incident == Incident.RESOLVED
    assert not widget.warning.isVisible()


def test_caregiver_dismiss_preserves_silence_departure_restoration_and_existing_rearm(panel):
    widget, clock = panel
    widget.enable_session()
    widget.toggle_audio()
    widget.command("choking")
    caregiver(widget, clock)
    assert widget.snapshot.choking and widget.warning.isVisible()
    assert widget.audio.key is None
    changes = []
    widget.silence_changed.connect(changes.append)
    widget.dismiss()
    assert widget.snapshot.mode == Mode.CAREGIVER_PRESENT
    assert widget.caregiver_silent and widget.snapshot.audio_priority == "caregiver_silent"
    assert widget.audio_enabled and not widget.warning.isVisible()
    assert not widget.snapshot.choking and not widget.snapshot.choking_silent
    assert not any(effect.kind == "would_restore_audio" for effect in widget.snapshot.effects)
    advance(widget, clock, .1)
    widget.set_synthetic_evidence(caregiver_departed=True)
    advance(widget, clock, .1)
    assert not widget.caregiver_silent and widget.snapshot.mode == Mode.READY
    assert changes == [False]
    assert sum(effect.kind == "would_restore_audio" for effect in widget.snapshot.effects) == 1
    safe(widget, clock)
    for _ in range(299):
        advance(widget, clock, .1)
    assert widget.snapshot.mode == Mode.READY  # Safe continuity still needs 30 seconds.
    advance(widget, clock, .1)
    assert widget.snapshot.mode == Mode.ARMED
    assert widget.snapshot.message_count == 1 and widget.audio.key is None


def test_departure_warning_silence_clears_only_on_dismiss_and_new_alert_can_sound(panel):
    widget, clock = panel
    widget.enable_session()
    widget.toggle_audio()
    widget.command("choking")
    caregiver(widget, clock)
    widget.set_synthetic_evidence(caregiver_departed=True)
    advance(widget, clock, .1)
    assert widget.snapshot.choking_silent and widget.warning.isVisible()
    widget.volume = lambda: .2
    widget.volume_changed()
    assert widget.audio.key is None
    widget.dismiss()
    assert not widget.snapshot.choking_silent and widget.audio_enabled
    assert widget.snapshot.mode == Mode.READY and not widget.warning.isVisible()
    advance(widget, clock, .1)
    widget.command("choking")
    assert widget.audio.key is not None and widget.audio.updates[-1][3] == .2


class FakeSpeech(QObject):
    stateChanged = Signal(object)

    def __init__(self):
        super().__init__()
        self.current = QTextToSpeech.State.Ready
        self.spoken = []
        self.stopped = 0

    def state(self):
        return self.current

    def setVolume(self, volume):
        pass

    def say(self, text):
        self.spoken.append(text)
        self.current = QTextToSpeech.State.Speaking

    def stop(self, *args):
        self.stopped += 1
        self.current = QTextToSpeech.State.Ready


def test_stale_speech_ready_and_tone_timeout_cannot_restart_dismissed_output(panel):
    widget, clock = panel
    speech, tone = FakeSpeech(), FakeSound()
    widget.audio_factory = lambda: AlertAudio(
        speech_factory=lambda: speech, tone_factory=lambda: tone)
    widget.enable_session()
    widget.toggle_audio()
    widget.command("choking")
    audio = widget.audio
    assert speech.spoken and audio._pending_tone
    widget.dismiss()
    speech.stateChanged.emit(QTextToSpeech.State.Ready)
    audio._timer.timeout.emit()
    assert speech.stopped > 0 and tone.played == []
    assert not tone.active and audio._key is None and not audio._pending_tone
    assert not audio._timer.isActive()
    advance(widget, clock, 600)
    assert widget.snapshot.incident == Incident.RESOLVED and tone.played == []


@pytest.mark.parametrize("width", [800])
def test_dismiss_warning_label_and_controls_fit_narrow_window_and_enlarged_font(
        panel, application, width):
    widget, _ = panel
    widget.enable_session()
    widget.command("choking")
    warning = widget.warning
    warning.showNormal()
    warning.resize(width, 600)
    font = warning.font()
    font.setPointSizeF(max(10., font.pointSizeF()) * 1.35)
    warning.setFont(font)
    application.processEvents()
    assert warning.width() <= width and warning.height() <= 600
    button = warning.cancel_button
    assert warning.rect().contains(button.geometry())
    assert button.minimumHeight() >= 100 and button.accessibleName()
    assert max(button.fontMetrics().horizontalAdvance(line) for line in button.text().splitlines()) <= button.contentsRect().width()
    assert warning.scroll.horizontalScrollBar().maximum() == 0


@pytest.mark.parametrize("incident_action, overdue, expected_count, submitted", [
    ("fall", 9., 1, 0), ("choking", 61., 2, 1),
])
def test_overdue_unsubmitted_intents_are_consumed_by_dismiss_and_new_episode_can_dispatch(
        panel, incident_action, overdue, expected_count, submitted):
    widget, clock = panel
    widget.enable_session()
    widget.command(incident_action)
    original_records = widget.messaging.records
    clock.value += overdue  # Avoid normal refresh before the user dismissal action.
    widget.dismiss()
    assert widget.snapshot.message_count == expected_count  # Fixed expiry history retained.
    assert len(widget.messaging.records) == submitted
    assert widget.messaging.records == original_records
    assert not widget.messaging.error
    advance(widget, clock, 600)
    widget.render()
    assert widget.messaging.records == original_records
    assert widget.snapshot.incident == Incident.RESOLVED
    widget.command("choking")
    assert widget.snapshot.message_count == 1
    assert len(widget.messaging.records) == submitted + 1
    assert widget.messaging.records[-1].episode_id == widget.snapshot.episode_id


def test_full_message_history_does_not_block_overdue_repeat_suppression(panel):
    from tyler_safety_monitor.simulation_messaging import MessagingSession
    widget, clock = panel
    widget.enable_session()
    widget.messaging = MessagingSession(max_records=1)
    widget.command("choking")
    original_records = widget.messaging.records
    assert len(original_records) == 1
    clock.value += 61.
    widget.dismiss()
    assert widget.snapshot.message_count == 2
    assert widget.messaging.records == original_records and not widget.messaging.error
    advance(widget, clock, 600)
    assert widget.messaging.records == original_records and not widget.messaging.error
    assert widget.snapshot.incident == Incident.RESOLVED
