# Milestone 4 - simulated messaging

## October 12: Milestone 4 layout follow-up complete; newer sharing preserved

This supersedes the October 8 pause record below. Tyler resumed the approved
layout work on October 12 and deferred the lighting investigation until later.
Milestone 4 simulated messaging and its dashboard layout follow-up are complete
within the approved scope. Milestone 5 is next for proposal, not approved source.

The current baseline includes October 9 commit f2a2481, which added optional
face-frame sharing for facial gaming input. Its publisher/reader/export source
and existing tests are unchanged by this layout patch. The new face-region,
explicit Enable/Disable controls, off-per-launch default, exclusion masking,
bounded latest-frame feed, separate inference and camera/scene cleanup remain.
The monitor remains the sole webcam owner; no controller or facial-app changes
were made here. Read fall_detector/docs/FACIAL_INPUT_SHARING.md before later implementation.

Final verification: all 670 synthetic tests passed in 16.40 seconds in the existing
isolated .venv with fresh redirected AppData/temp/cache scratch and offscreen Qt;
pip check passed. Four new sharing/layout regressions cover a first crop corner
surviving tab/size changes, the second tap using current letterboxed geometry,
unchanged safety ROI/masks/settings, the same active exporter/source/worker/
publisher/generations through reflow, correctly masked generated-frame export
afterward, and Disable preventing a layout-triggered restart. The original ten
workspace tests also preserve clocks, incidents, messages, audio, hotkeys and
existing samples. No real camera, speech or caregiver validation is implied.

Native Computer Use checked updated Simulation and Hotkeys in a separate fake-
device, isolated-runtime preview. Delivery, delay, reply-case and reply controls
fit together in the enlarged Simulation scroll area while Cancel/Play remain
visible. Hotkeys retains separately tapped modifiers and visible Save. The new
preview was closed and Computer Use reset. The October 8 preview/PID references
below are historical; do not act on those identifiers. The ordinary monitor and
its unsaved state were not restarted or altered. Test Alerts still requires
separate session/audio opt-ins; Audio: OFF means silence is expected.

Independent review found no concrete integration conflict. Final delivery uses
explicit staged source/test/docs, privacy/whitespace checks and a sensible commit
and push to the existing repository. Earlier milestone/status/test totals below
are historical. Use the normal fall_detector/Start Monitor.cmd or Desktop shortcut
for a user-controlled relaunch when unsaved work is preserved; foreground startup
and saved-hotkey restoration remain, with test/audio/sharing off per launch.

Next: inspect and propose Milestone 5 watchdog/startup. Ask before its source,
new runtime/credentials or Windows startup scope. Actual audio/VoiceAttack,
exclusive-fullscreen acceptance, combined camera/gaming load, personal safety
recognition and real caregiver/SMS validation remain deferred. All real texts
including test SMS normally wait for Milestone 6. Lighting may be uneven, dim, or
both; the reported tracking jump remains unverified. Inspect later with Tyler;
no tracking repair, recording or new personal collection is approved. Preserve
fixed timers, manual-only choking resolution, durable repeat acknowledgement and
departure warning-silence priority, visual-only Contact 911 and all existing data.

## Historical continuation records

## PAUSED at Tyler's request - October 8, 2026

Tyler requested a temporary stop because usage is running low. The approved
focused layout patch is implemented but UNCOMMITTED and UNPUSHED. Do not describe
it as published. No live monitor restart or source/settings migration occurred.

Completed: dashboard testing tabs receive more width, all five shortened tab
captions fit with full tooltips/larger targets, Test Alerts uses responsive
2/3/4-column 60-pixel buttons and visible Audio: OFF/opt-in enabled status,
Simulation uses responsive Cancel/Play rows and compact status with full details
retained. Layout callbacks preserve session/clock/engine/message/audio owners.
Independent review prompted fixed-bounds font-change reflow, now implemented.
All 646 synthetic tests passed in 15.18 seconds in existing .venv, fresh redirected
scratch, fake devices/output and offscreen Qt. The new ten full-dashboard tests
verify tab/control bounds, details >=180px at1262x641, enlarged text, no horizontal
scroll and preserved sessions/settings/samples/hotkeys/candidate isolation.

Native Computer Use inspected the updated Test Alerts layout in a separate
SYNTHETIC LAYOUT PREVIEW with fake camera/audio/hotkeys and isolated scratch.
The test workspace is visibly larger, primary buttons use two rows, all tabs
fit, and Audio: OFF plus the separate audio-enable button are clear. The preview
remains open (PID57100 in this session); its timers are stopped and it has no real
camera/audio/hotkeys. Close only that uniquely titled preview when resuming.
The ordinary live monitor and original simulation are preserved. Computer Use
was reset on pause. Actual audible output was never enabled/validated. The earlier
native fullscreen warning was readable; its silent test session was ended.

Remaining when Tyler resumes:
- Inspect updated Simulation/Hotkeys in the isolated preview if still available;
  reset Computer Use before further coding/tests/waiting. Avoid restarting the
  ordinary monitor or discarding unsaved data without explicit permission.
- Finish independent final diff/documentation review; record final646 test result
  in the completed-layout notes. Recheck only if further source changes warrant it.
- Run staged privacy and whitespace checks over the explicit patch files; commit
  with a sensible message and push to the existing repository, then verify clean
  local state and matching remote. No files are staged for this patch yet.
- Explain that silence was expected: Test Alerts speech/sounds require a separate
  opt-in; quiet Simulation never speaks. Do not silently enable audio.

Edited files: AGENTS.md, NEXT_CHAT_HANDOFF.md, fall_detector/README.md,
fall_detector/docs/MILESTONE_4.md, fall_detector/docs/TRACKING_REPAIR_CHECKPOINT.md,
fall_detector/src/tyler_safety_monitor/dashboard.py, simulation_ui.py, test_ui.py,
and new fall_detector/tests/integration/test_dashboard_workspace.py.
Last published commit is17212c2 (Milestone4 simulated messaging). Milestone5,
tracking repair, credentials/new normal runtime, realSMS/caregiver sessions,
recording/system audio/startup/watchdog remain outside this layout approval.
Matching-light tracking inspection remains queued; development stays foreground.


## October 8 UI follow-up - approved workspace layout repair

Native Computer Use inspection after Milestone 4 showed that the 1262 x 641
dashboard left about 100 pixels for Simulation details and 60 for Test Alerts.
Tab overflow partly hid Test Alerts/Hotkeys. The ordinary fullscreen choking test
warning was readable at 1280 x 720, including status/preview and its large essential
controls. This was a silent inspection: local speech/sounds were never enabled;
Tyler was not expected to hear output. The temporary test session was ended and
Computer Use reset. VoiceAttack, actual audio and exclusive fullscreen remain
unverified. The matching-light tracking investigation remains queued.

Tyler approved the focused layout source repair. Testing/Hotkeys tabs now give
more width to the existing sidebar while retaining the camera picture, capture
stop, volume controls and candidate-only counter. Camera/Calibration keep their
observation width priority. Short Camera/Calibration captions retain full tooltips;
all five tabs fit with larger tab targets. Test actions reflow into 2/3/4 columns,
and Simulation's Cancel/Play share a row when their actual text fits. Every action
keeps its 60-pixel minimum height. Compact persistent Simulation status retains
active fault/night/silence flags; full diagnostic details remain in its scroll.
Test Alerts displays Audio: OFF or opt-in enabled without enabling playback.

Tab selection and resizing change geometry only: no engine commands, clock reset,
message/reply reset, source/candidate selection, capture save or audio opt-in.
Tests cover the full dashboard and preserve settings, samples, hotkeys, incident
identity/message history, audio objects and clock anchors across tab switches.
The live monitor was not restarted; its existing settings/session are preserved.
To load the patch in the ordinary monitor, use a user-controlled exit/relaunch
when any unsaved work has been preserved. Milestone 5/source/runtime approval
boundaries and all deferred real SMS/caregiver/recording gates remain unchanged.


## October 8: Milestone 4 simulated implementation complete

Tyler approved Milestone 4 source implementation in this conversation and clarified
that every scheduled attempt, including failed/unknown outcomes, counts toward ten.
Fall-to-choking preserves the immediate intent and begins a new ten-attempt budget;
repeated Choking during that episode does not create another budget.

The pure in-memory messaging session uses synthetic sender/recipient labels,
stable session/episode/effect identities, bounded histories and exactly-once effect
consumption. Engine alone owns fixed deadlines, 60-second repeats and stopping
rules. Fake submission/accepted/sent/delivered/rejected/failed/undelivered/delayed/
unknown outcomes are separate from intent counts. Errors remain visible in the
warning details; opted-in local output uses the existing audio owner and silence
priorities. There is no network adapter, credential input or normal messaging file.

Replies require a fresh unseen ID, matching synthetic sender/recipient/session and
a creation time after the current episode began and no later than its clock.
Valid replies stop repeats without resolving choking or implying caregiver presence.
Arrival stops repeats and sets persistent warning silence. Reliable departure
restores saved simulated audio independently of armed state, while unresolved
choking output remains silent until manual Cancel/Resolve. Delivery never resolves
an incident. Contact 911 remains visual-only with its configurable existing hotkey.

Final verification: 636 synthetic tests passed using the existing isolated .venv,
fresh redirected scratch/AppData/temp/caches, fake devices/output and offscreen Qt.
Dependency check passed. Cases include ten failed/unknown attempts without immediate retries,
new choking budgets, invalid/duplicate/old replies, equal-deadline acknowledgement,
pause-frozen delayed delivery and stale-session callback rejection. A selectable
600-second quiet scenario exercises the cap using one-action minute advances.
Independent source review and synthetic layout inspection checked warning details
at 800 x 600 and a 440 x 630 dashboard, keeping essential controls reachable.
These checks do not establish real camera/audio/VoiceAttack/fullscreen acceptance.

In-memory continuation tests establish only simulation deduplication; there is no
cross-process durable outbox, real provider integration or live alert arming.
Real texts (including test texts) and caregiver participation normally remain
Milestone 6 work, after separately approved credential/runtime and delivery scopes.
No recording, Windows audio switching, startup/watchdog, personal collection,
model/profile/settings migration or microphone listener was added. Saved hotkeys
restore; test session and audio remain separate per-launch opt-ins. Development
startup remains foreground until Tyler approves restoring tray-first behavior.
The OneDrive backup, ordinary Desktop/Codex AppData namespaces, global Python and
public website are preserved. No Computer Use session was opened or running
monitor restarted during this implementation.

The matching-light head-position/trail investigation remains queued with Tyler.
No tracking-repair implementation is approved. Milestone 5 is next for inspection
and proposal; its source changes and new runtime/startup/watchdog scope need approval.

## Historical proposal and baseline review

Historical status before approval on October 8, 2026; superseded by the completion record above.
Synthetic messaging work can proceed independently of the queued matching-light
head-position/trail investigation. Tracking-repair source needs separate approval.

## Proposed scope

Build a camera-independent, bounded in-memory fake messaging transport under
fall_detector/. No Twilio client, network request, credentials, real recipients,
new packages or normal AppData messaging storage is included. Synthetic test files
use fresh scratch only. Test Alerts and quiet Simulation retain separate sessions
and clocks; neither reads live candidate diagnostics as caregiver evidence.

| Part | Proposed behavior |
| --- | --- |
| Message content | Preview the blueprint's possible-fall and choking texts, marked SIMULATION ONLY. URGENT belongs only to choking. Use synthetic sender/recipient labels. |
| Timing | Keep Engine as the only scheduler: existing 30/10/8-second fall paths, immediate choking, 60-second repeats, maximum ten slots, and no overdue catch-up burst. |
| Identities | Give sessions, alert episodes and emitted effects stable identities. Dispatch each new message slot once; do not rescan timestamp/kind history as an outbox. |
| Delivery | Model submission, accepted, sent, delivered, rejected, failed, undelivered, delayed and unknown outcomes. Show intent/attempt/accepted/delivered separately; intent is never delivery proof. |
| Errors | Keep the incident active and show failure visually. With existing test-audio opt-in, use local speech to report simulated messaging unavailable at selected volume, through the same audio owner and caregiver/choking-silence priority. No overlapping outputs or blind immediate resend of an unknown outcome. |
| Replies | Accept only unseen synthetic reply IDs from the configured synthetic caregiver to the configured synthetic monitor, created after the current alert episode began. Any matching reply body acknowledges; invalid/old/duplicate replies do nothing. |
| Cancellation | Stop future dispatch after applicable recovery, qualified caregiver, valid reply or manual cancellation. An already submitted message cannot be retracted. Choking resolves only through manual Cancel/Resolve. |
| UI | Put message preview/status and fake outcome/reply controls inside existing scrollable details; keep Cancel, Choking, Stop Audio and simulated Contact 911 reachable. |
| Reset/pause | Pause freezes fake delivery time with the owning simulation clock. Reset/end rejects old-session callbacks and queued work. Quiet replay never activates Test Alerts or audio. |

Proposed source organization: a pure simulation_messaging.py plus focused engine
identity additions and small Test Alerts/Simulation integrations. Preserve engine
incident policy instead of adding another repeat timer. A simulated checkpoint
roundtrip can verify deduplication with in-memory copies; this does not establish
real process-restart durability. Production outbox persistence and credential
storage require a separate destination, side-effect and approval proposal.

## Confirmed policy choices

Tyler confirmed in this chat that upgrading an active fall alert to choking keeps
the current behavior: send an immediate choking intent and begin a new ten-message
budget. Identify the choking episode separately: replies created before it began
and prior-session callbacks cannot acknowledge it. Any unseen matching caregiver
reply created afterward acknowledges regardless of body or which message prompted
the reply. Delivery results never acknowledge or resolve an incident.

Tyler subsequently confirmed: count every scheduled submission attempt toward
ten, including failed/unknown outcomes. Accepted/delivered totals stay separate;
there are no immediate retries. Repeated Choking in the same unresolved episode
does not restart its budget.

## Feature conflicts and preserved behavior

At the pre-implementation baseline, Engine effects contained timestamp/kind only
and used a bounded history.
That cannot safely serve as an exactly-once dispatch cursor across resets or
history eviction. Stable identities and consumption at each engine transition
must prevent loss/duplicates without replaying old history.

The current message_count counts intents before transport acceptance. UI must keep
that meaning explicit rather than relabeling the count as delivered messages.
Engine remains the single source of deadlines/caps/stopping conditions. Evaluate
valid replies at the current owning clock before an equal-time repeat deadline;
a late reply cannot undo a submission whose deadline already elapsed.

Caregiver arrival stops choking repeats and sets warning silence. A reply stops
repeats without proving caregiver presence or setting that silence latch. Neither
resolves choking or hides its popup. Reliable departure restores saved simulated
computer audio independently of armed state; this unresolved choking warning
stays silent until manual Cancel/Resolve. Delivery/error changes, volume changes,
audio re-enable, Night, tracking gaps and Contact 911 cannot bypass these rules.

Preserve strict two-second caregiver confirmation, affirmative departure,
30-second continuous safe rearm, fixed incident deadlines through uncertainty,
independent live candidate-only counter, all six configurable VoiceAttack hotkeys
and saved-binding restoration. VoiceAttack owns speech INPUT; opted-in local
speech/sounds provide OUTPUT. No microphone listener. Test session/audio remain
disabled per launch, and development startup remains foreground.

## Synthetic verification plan

- Exact initial/repeat deadlines, ten-slot cap, large time jumps without a burst,
  repeated rendering/commands, history eviction, unique session/episode IDs and
  fall-to-choking's new budget.
- Accepted versus delivered state, delayed/duplicate/stale status events, explicit
  rejection/failure/undelivered/unknown outcomes and bounded memory.
- Reply sender/recipient/creation-time/ID filters, equal-deadline ordering,
  rejection of replies created before choking escalation, acceptance of any
  matching reply afterward, and prior-session callbacks after reset.
- Choking arrival/reply retains popup, reliable departure never resumes stopped
  repeats or warning output, manual-only resolution, and visual-only Contact 911.
- Quiet replay, pause/end/restart, disabled commands, selected-volume output,
  persistent essential controls, existing capture guards and candidate isolation.
- Fake-only adapter boundary; no credential/runtime writes or network dispatch.

After approved implementation: independent source review, full isolated synthetic
suite, offscreen layout verification, staged privacy/diff review, updated handoff
and tracking checkpoint, sensible commit and push. Report concrete behaviors,
separating synthetic evidence from hardware/accessibility acceptance.

## Current baseline and deferred gates

Read all twelve project-authored Markdown documents, inspected Git/source/tests,
and obtained an independent read-only integration review. Baseline main at 4cf3ac3
was clean; all 554 synthetic tests passed in 19.77 seconds using the existing
.venv, fresh unique scratch, redirected AppData/temp/caches, offscreen Qt, -B and
pytest without its cache provider. pip check found no broken requirements.

Verified examples include deadlines through missing evidence, strict caregiver
continuity, replies keeping choking active, persistent choking silence after
reliable departure/volume changes, visual-only Contact 911 and separate hotkey
restore versus test/audio opt-in. This is baseline evidence, not Milestone 4 tests.
No source or personal runtime data was changed; no physical device/audio session
was performed. No active Computer Use session was opened.

All real SMS, including test texts, and caregiver participation normally remain
Milestone 6 work. No recording, new personal collection, Windows audio switching,
watchdog/startup, model/profile/settings migration or public website change is
proposed. Retain the OneDrive backup, global Python, dependency pins and separate
ordinary Desktop/Codex AppData namespaces. Matching-light head/trail inspection
remains queued with Tyler. Current code breaks paths across absence/ambiguity,
but bounded historical paths may remain visible during loss. Head circles show
current candidate detections, including uncertain IDs; the Tyler designation needs
fresh subject-accepted evidence. Distinguish these during live inspection. The
reported jump's cause is unverified.
