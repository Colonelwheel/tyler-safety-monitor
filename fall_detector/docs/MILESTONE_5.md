# Milestone 5 - watchdog and startup proposal

Proposed October 12, 2026. WATCHDOG SOURCE, NEW NORMAL RUNTIME AND WINDOWS
REGISTRATION ARE NOT APPROVED. The separate test-mode dismissal follow-up below
was approved and completed. This document records inspection and a concrete approval scope;
it does not implement or complete Milestone 5. The matching-light head/trail
investigation is independent and remains queued with Tyler; its repair needs
separate approval.

## October 12 addition - one-action Stop All / Dismiss

Tyler requested a single action to escape false activation: stop current alert
speech/sounds, future text attempts and warnings, restore saved audio, and return
to Armed. He explicitly confirmed preserving caregiver silence and the existing
safe-rearm, Night, fault and missing-tracking safeguards. He subsequently approved
the small test-mode source/tests/documentation change, now completed. This does not
authorize watchdog deployment, real SMS or Windows audio-switching implementation.

The action manually resolves the current incident, including choking, clears its
warning and repeat schedule, and stops both warning output and the separate manual
Test Sound. Preserve the selected volume and launch audio opt-in so dismissal is
not permanent muting of later eligible alerts. When no test session is enabled,
it may still stop an already playing manual Test Sound without enabling any test.
Retain the saved Cancel/Resolve hotkey action and route dominant warning/dashboard,
tray and existing manual cancellation paths consistently; do not invent a new
predetermined key. Essential one-pointer controls remain available.

Restore the existing saved audio state only as its owner/priority permits:
caregiver presence continues to mute all intended PC/app output until reliable
departure. Current Windows muting/restoration is simulated; no new system switching
is authorized. Choking warning-silence is cleared by this explicit manual
resolution; caregiver presence itself is not cleared or inferred to have departed.
Reliable caregiver departure restores other saved audio independently of arming.

Resume Armed only when eligible under existing mode/evidence/rearm rules; otherwise
show the appropriate waiting/Night/Fault/Caregiver/Away state and explain why.
Do not declare missing or unsafe tracking safe, reset the caregiver confirmation
rules, invent a new timer, reset the whole Engine or clear its evidence/history.
Existing RESOLVED suppression already prevents the same unsafe scenario from
immediately retriggering; preserve it until fresh confirmed safe evidence permits
a new automatic incident. New manual emergency requests remain available.

Already submitted texts cannot be recalled. Preserve submission/delivery history
and attempt counts; stop only future unsent dispatch/repeats. Late provider/audio
callbacks cannot reopen the resolved warning, restart output or repeat the episode.
Quiet replay, camera, optional sharing/crop, calibration/features/settings/models,
hotkey revisions and independent candidate diagnostics are not reset or erased.
A recovered resolved record cannot resurrect an incident after watchdog restart.

Independent read-only review found that existing Cancel/Resolve already resolves
the incident and stops its warning/repeats, but does not stop the separate Test
Sound. Dashboard.stop_all_sounds currently disables test audio opt-in, so it cannot
be reused unchanged for the combined dismissal behavior. Preserve audio_enabled
while explicitly stopping active outputs. Validate duplicate dismissal, disabled/
paused session, exact-deadline and late cancellation, manual tone plus warning,
caregiver arrival/departure, persistent silence, safe-rearm conditions, Night/fault/
missing facts, stale callbacks, unchanged data/sharing/hotkeys and future new alerts.
Final source and independent review passed. All 703 synthetic tests passed in
31.79 seconds, including 33 new dismissal cases; pip check passed. Verification used
fresh redirected scratch/offscreen Qt and fake devices, not native camera/audio or
VoiceAttack. Late unsubmitted intents are consumed without dispatch; fixed elapsed
intent counts and already submitted records remain. No actual monitor restart,
normal runtime, Windows registration or watchdog work occurred. See the latest
checkpoint/handoff for launch, preservation and deferred validation.
## Initial watchdog-proposal baseline (before dismissal follow-up)

Authoritative checkout: C:\Codex Projects\Tyler Safety Monitor, main, 6e822f6.
The local branch and previously fetched origin/main matched and the checkout was
clean before this documentation update. No fresh remote fetch was implied.
All 14 project-authored Markdown documents were read, checkpoint first, and
startup/shutdown, camera/pose, test sessions, messaging, sharing and tests were
inspected. Independent read-only review checked the integration conflicts below.

The unchanged isolated .venv passed all 670 synthetic tests in 25.20 seconds;
pip check found no broken requirements. Fresh unique scratch redirected AppData,
temp and caches; Qt was offscreen; bytecode and pytest caches were disabled.
Examples: failed/unknown attempts consume the ten-slot cap without immediate
retry; a reply retains unresolved choking and its popup; departure/volume changes
cannot revive warning output; layout reflow preserves crop geometry, masks and
sharing ownership. Fake camera children/shared-memory patterns test only owned
synthetic processes. These results do not validate real camera, audio, VoiceAttack,
Windows startup, watchdog recovery, caregiver recognition or messaging.

No Computer Use session was opened. The ordinary monitor was not restarted or
modified, and no personal runtime files, settings, models or imagery were read
for this proposal. At that read-only proposal stage, only public project
documentation changed.

## Source findings that shape the design

| Existing path | Consequence for Milestone 5 |
| --- | --- |
| src/tyler_safety_monitor/__main__.py: main | Each launch constructs a fresh Dashboard. Foreground is the development default; --start-minimized is explicit. No independent supervisor or singleton handshake exists. |
| dashboard.py: closeEvent, minimize_dashboard, shutdown | X/hide/minimize normally preserve background monitoring. Exit Application is a deliberate exit. Shutdown releases owned hotkeys, warning output, exporter and camera workers. |
| camera.py: CameraCapture | Camera capture already supervises an owned child with bounded open/read timeouts and reconnect backoff. Avoid a competing whole-app restart loop for camera unplug or ordinary reconnect. |
| pose.py: PoseWorker | Native inference is threaded. A hung worker is retained and blocks replacement; GUI responsiveness alone does not prove inference is healthy. Ordinary successful no-pose callbacks are progress, not a hang. |
| test_ui.py: TestPanel.enable_session/end_session | Enable creates a new Engine and MessagingSession. Test session and audio start disabled. These actions are not production deliberate-mode controls. |
| simulation_state.py and simulation_messaging.py | State, original deadlines, message budgets, repeat acknowledgement, silence and provider simulation are memory-only. Snapshot is a display projection, not a complete recovery record. |
| settings.py and hotkeys.py | Existing schemas/revisions are independent and preserved. No production Night/incident persistence currently exists. |
| facial_export.py and frame_feed.py | The monitor owns the camera and optional publisher. Sharing/crop are per-launch, opt-in and invalidated on camera/scene changes. A second publisher refuses an existing feed. |

Paths in the table are relative to fall_detector/. Watchdog work must not turn
live candidate diagnostics into operational recognition or make existing profiles
operational under new measurements.

## Recommended sequence and approval boundaries

### 5A - implement and verify supervision without normal deployment

Ask Tyler to approve this bounded source/test/documentation scope first:

- Add a .NET supervisor core beneath fall_detector/watchdog/ with explicit launch,
  ownership, heartbeat, deliberate-stop, bounded restart and command policies.
- Add small, opt-in Python lifecycle/health hooks. Ordinary launch remains the
  existing foreground workflow. Neither the existing shortcut nor launcher is
  replaced as part of this phase.
- Define local authenticated IPC with explicit version, instance, sequence and
  command IDs. Use account/session-scoped single-instance ownership, restrictive
  Windows named-pipe permissions and launch authentication; reject remote peers,
  wrong sessions, stale generations, replayed commands and oversized messages.
  Account-only permissions alone are not authentication against arbitrary programs
  running as that same user. Keep launch secrets out of arguments/logs/files.
- Test notifications, startup registration and durable-state adapters as fakes.
  Exercise real local IPC only between owned synthetic children incapable of
  importing the ordinary camera/dashboard/audio paths.
- Build a validated, versioned recovery contract using synthetic state and fresh
  scratch. Include deliberate mode, episode/effect/message identities, attempt
  count, pending/unknown outcomes, consumed cursor, seen reply IDs, original
  deadlines, repeat-stopped reason, caregiver latch and choking-warning silence.
  No production outbox, credential store or normal AppData journal is created.
- Verify malformed/torn state fails visibly without falling back to a state that
  can arm, send, resolve choking or erase silence. Avoid pickle and serialization
  of private object internals; explicitly validate the complete recovery schema.
- Use a new private, pinned supported .NET SDK and isolated restore/build/test
  outputs only after approval of those new toolchain files. The existing dotnet
  command lists runtimes but no SDK; a .NET build has not been performed.
  Prefer .NET 10 LTS, confirming exact patch/download integrity before acquisition.
  Keep DOTNET_CLI_HOME, NuGet packages/HTTP cache and MSBuild intermediate/output
  files in fresh dedicated scratch. No global install, PATH change, Python package
  change or overwrite of existing SDK files. Add narrowly scoped generated-output
  exclusions before any approved repository build; current ignore is beneath
  fall_detector/, not at the repository root.
- Update verification/handoff/checkpoint, review explicitly staged source/tests/docs
  for privacy and whitespace, then commit/push with a sensible message.

This phase establishes supervision tooling, not completion of Windows startup or
operational restart recovery. No supervisor controls, kills, adopts or restarts
Tyler's ordinary monitor. No Windows notification Register call occurs, even
inside a purported notification smoke test. No caregiver/SMS, microphone, recording,
Windows volume switching or new personal collection is included.

### 5B - approve deployment and durable recovery separately

Before touching normal runtime or Windows configuration, present exact new paths,
files/keys and commands with their side effects. Proposed destinations are a new
private watchdog subdirectory under the ordinary user runtime and a new uniquely
named per-user sign-in entry. Do not migrate/merge Codex and Desktop AppData or
reuse old settings/profile/hotkey files for watchdog state. Verify physical paths
from the ordinary user launch before creation. Bounded durable storage needs an
explicit replacement/retention policy; append-only storage without a bound is
not an acceptable hidden substitute.

Propose native actionable notifications (Open Status, Retry Camera, Restart;
Start/Night only where supported by an approved control mode) separately. Windows
App SDK unpackaged Register sets up COM registration, so enabling it changes
Windows state. Prefer app-local self-contained deployment where supported;
verify the selected API/package deployment requirements rather than assuming
that self-contained implies no registration or that local notifications require
the push-notification Singleton package. Do not install global runtimes silently.
Notification failure must remain visible through another one-action status path.

Sign-in registration is per-user, disabled until approved and never elevated or
installed as a service. Choose one inspected registration mechanism and create
only a new owned entry, refusing collisions. A new Startup-folder shortcut is a
candidate; reliability testing must account for Windows user-disabled startup.
Preserve the existing Desktop shortcut and foreground default. Actual launch,
failure/restart, sign-in and notification-action checks require separately approved
user-controlled sessions that preserve unsaved work. Milestone 6 remains the
normal point for caregiver and every real SMS, including test texts.

## Supervision policy to verify

Draft defaults for approval/measurement: GUI heartbeat every 1 second, suspected
GUI hang after 10 seconds without progress, startup grace 45 seconds, and at most
three automatic restart attempts in a rolling ten minutes with bounded increasing
delays. These are engineering proposals, not safety-detection timers. After the
budget, keep a visible local fault with one-action Retry/Open Status instead of
an endless loop. Repeated manual actions must not create duplicate owners.

Generate GUI progress on the Qt event thread with a monotonic receipt-age check,
instance UUID and increasing sequence. A background pipe thread answering pings
cannot establish that Qt is responsive. Never tie health to the test/replay clock:
pausing a simulation must remain healthy. Include separate camera requested/
paused/reconnecting state, current worker generation and inference progress/fault.
Count a valid empty native result as completed inference. Missing/ambiguous heads,
missing models, replay, deliberate no-camera/pause, slow initialization and optional
face-sharing/comparison failures are visible component states, not blanket causes
for whole-process restart. Preserve camera-owned retry logic and hung-pose guards.

Track the exact child handle/launch identity and owned descendant processes.
Before a replacement, establish that the old camera owner has exited; never kill
by python.exe/process name or historical PID. A crashed parent can leave its
camera child alive. Explicit owned-tree cleanup is necessary, but Windows job
kill-on-close would also kill a healthy monitor when its helper crashes/exits.
That tradeoff must be decided and tested; do not silently enable it.

A deliberate Exit stops supervision until a new explicit launch (with sign-in
policy settled separately). Closing/minimizing to tray is not Exit. Old notification
clicks cannot resurrect a deliberately stopped session or invoke a command in a
new generation. Commands are allowlisted, idempotent and marshaled to Qt; no shell
command, arbitrary executable path, automatic test enable or emergency-service
contact is accepted from IPC/notification payloads.

## Recovery conflicts and decisions still requiring Tyler

1. Automatic termination can lose unsaved features, settings edits and session
   work. While Qt is responsive, require a preservation-aware manual restart;
   do not auto-save personal features. Before allowing unattended termination of
   the real app, agree whether protecting monitoring or preserving unsaved work
   takes priority during an unresponsive process. 5A tests only disposable children.
2. Per-launch test/audio/sharing opt-ins conflict with automatically restoring an
   enabled test. Recommended later behavior: show an unresolved recovered record
   visually with test execution/audio/sharing still disabled; explicit Resume is
   distinct from New Test and Cancel/Resolve. Never label restart itself a choking
   resolution. This interface/persistence behavior still needs approval.
3. Recovery must preserve fixed original deadlines and ten-attempt budgets, not
   start another countdown or send another initial message. Agree how elapsed
   outage time is handled before wiring durable recovery to a running session.
   Reboot-invalid monotonic anchors and paused test clocks need explicit policies;
   wall-clock changes must not extend a warning or produce a catch-up burst.
4. Keep Night-Test and quiet Simulation separate from a future real deliberate
   mode. Persist no inferred ARMED, caregiver confirmation, safe departure or
   current identity as newly observed evidence. Require fresh evidence afterward.
5. A recovered choking record retains its episode, message budget, repeat-stop
   acknowledgement and warning-silence latch. Arrival/reply never resolves it.
   Reliable departure restores saved simulated audio independently of arming while
   that choking warning remains silent until manual Cancel/Resolve. An unavailable
   record is a recovery fault, never evidence of recovery/departure/resolution.

## Verification and completion criteria

Use deterministic clocks/fake state for crash, hang, stale/out-of-order heartbeat,
startup timeout, bounded backoff and retry exhaustion. Check clean Exit versus
tray hide, two launch attempts, owned-child cleanup, helper failure, denied IPC,
duplicate/stale commands, and paused/no-camera/replay/empty-pose healthy cases.

Synthetic recovery tests must cover reply and arrival before crash, persistent
silence after departure, manual-only resolution, fall-to-choking new budget,
failed/unknown outcomes consuming slots, no duplicate initial intent, no eleventh
attempt, no overdue burst, corrupt/unsupported state, wall-clock changes and
process generation changes. Saved hotkeys restore read-only while test/audio/
sharing remain off; candidate counters do not control incidents/audio. Face crop
and private masks are never serialized into watchdog state. Sharing/crop never
auto-enable; existing saved safety masks still load read-only through settings.

Independent review, full isolated synthetic suite, explicit staged privacy and
whitespace review, updated handoff/checkpoint and sensible commit/push are required
for approved delivery. Native hardware/startup/notification/restart acceptance,
combined gaming load and all live-alert gates stay explicitly deferred until
actually validated. Do not mark all of Milestone 5 complete after 5A alone.

## Primary references checked for this proposal

- [Microsoft .NET support policy](https://dotnet.microsoft.com/en-us/platform/support/policy)
- [Windows .NET app notifications and registration](https://learn.microsoft.com/en-us/windows/apps/develop/notifications/app-notifications/app-notifications-dotnet)
- [Self-contained Windows App SDK deployment](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/self-contained-deploy/deploy-self-contained-apps)
- [Named-pipe options and user/elevation checks](https://learn.microsoft.com/en-us/dotnet/api/system.io.pipes.pipeoptions)
- [Windows job objects and owned-process lifetime](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects)
