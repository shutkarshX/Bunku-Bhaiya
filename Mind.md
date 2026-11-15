# TEIN — Project Master Reference

> This is the single source of truth for TEIN's architecture, product decisions, calculation rules, UI meaning, performance decisions, and things we deliberately do not do.
>
> Before changing backend, calculations, data flow, or a shared UI component, read this file first. If a proposed change conflicts with a rule here, stop and verify the reason before coding.

---

## 1. What TEIN is

TEIN is an attendance-planning web app for NIET students.

TEIN retrieves real attendance from the college portal and lets the user plan today's attendance, sessional checkpoints, date ranges, target recovery, and safe leaves.

Core promise:

> Use real portal data as the starting truth, then calculate future possibilities without inventing data.

TEIN is not a timetable system. It must not pretend to know future subject periods unless the portal or academic calendar actually provides that information.

## 2. Architecture and ownership

| File | Responsibility |
|---|---|
| portal.py | NIET automation, portal data capture, portal/session caches, subject details, today's recorded classes |
| app.py | Flask routes, login/session state, assembling data for templates |
| scenario_engine.py | Shared attendance state and What-If calculations |
| bunk_calculator.py | Core/legacy attendance calculation helpers and compatibility logic |
| academic_calendar.py | Teaching dates, classes/day, attendance target, checkpoints |
| templates/dashboard.html | Presentation and lightweight browser interactions |
| templates/what_if.html | Unified What-If entry flow |
| static/style.css | Visual styling/layout |
| Mind.md | This architectural/product memory |

Single-responsibility rule: one responsibility -> one place.

Do not create a second calculator for the same concept just because a new screen needs it. Do not put calculation rules into JavaScript when the backend already owns them.

## 3. Attendance model

Attendance normalization and the portal-reported remaining-today value live in `attendance_state.py`. Scenario and checkpoint code must consume those helpers instead of reimplementing the same extraction.


Attendance state:

- P = portal-present
- A = portal-absent
- U = unmarked/frozen classes already held but not posted

TOTAL = P + A + U

Portal attendance = P / (P + A)

Site attendance = P / TOTAL

Effective attendance = (P + U) / TOTAL

What-If planning starts from Effective Attendance.

Future classes are excluded from current/site/effective attendance.

## 4. Attendance target

The target is 75%.

Safe means attendance >= 75%. Exactly 75% is safe. Do not silently change this to > 75%.

## 5. Academic calendar

academic_calendar.py owns:

- TEACHING_CLASSES_PER_DAY = 8
- ATTENDANCE_TARGET = 75
- First Sessional = 2026-08-29
- Second Sessional = 2026-10-10
- Third Sessional = 2026-11-16

TEACHING_DAYS is the source of truth for attendance-bearing dates.

Do not count arbitrary calendar days. Do not assume Saturdays are teaching days. Do not invent Sunday classes. Use TEACHING_DAYS.

## 6. Checkpoint semantics

Checkpoints can be passed, current/active, or upcoming.

If a checkpoint has passed and the user did not make a TEIN plan before it, do not invent historical attendance.

Correct:

First Sessional -> Completed
Current portal attendance -> starting point for Second Sessional

Incorrect:

First Sessional -> current portal percentage as if it were historical.

If a valid plan existed before a checkpoint, its projected result may be carried forward:

First projected attendance -> Second starting attendance -> Third starting attendance.

Never reapply an old plan to today's portal data after that checkpoint has passed.

## 7. Event planning

An event is a shared planning context, not a separate scenario.

Flow:

portal remaining today -> event adjustment -> effective remaining today -> scenario calculation

Planning object:

- date: YYYY-MM-DD
- classes: N
- attended: true/false

If an event is attended, event classes increase both attended and total. If not attended, they increase total only.

Ordinary remaining classes today are reduced by event-covered classes.

Never mutate actual portal/site/effective attendance because an event exists.

Single source of truth: _get_pending_event_adjustment().

## 8. Unified What-If planner

User-facing flow:

WHAT-IF PLANNER

Attend / Skip / Reach a target

For Attend / Skip:
- Today
- Sessional
- Choose a date

Reach a target routes directly to target planning.

Underlying engines remain separate because their calculations are genuinely different:

1. Today
2. Sessional Checkpoints
3. Plan Between Dates
4. Reach a Target
5. Safe Leaves

Why the UI was unified: the five old entry points were repetitive. We unified the user decision flow, not the calculation engines.

Every scenario screen has: <- Change plan

Do not recreate five separate entry cards unless there is a real product reason.

## 9. Scenario 2 — Sessional Checkpoints

Passed checkpoint: show Completed only; do not invent a historical percentage.

Current checkpoint: project forward from the current real/effective state, including today's remaining classes where appropriate.

Upcoming checkpoint: project using future teaching dates.

Planner target is selected once per planning session and is 75%. Fresh portal retrieval resets planner/session state.

The sessional tracker is also the final plan view. We deliberately did not create a duplicate Your Attendance Plan component. The existing tracker expands on the final step.

Preserve this architecture.

## 10. Scenario 3 — Plan Between Dates

The calendar uses actual teaching dates.

Each week has a selector on the far left:

- circle = nothing selected
- minus = partially selected
- check = entire selectable teaching week selected

Week selection applies the current Attend or Skip mode. Non-teaching days are never selected.

Day clicking and drag/pointer painting remain available.

Each selected date can also split its available classes between Attend and Skip. The two numeric controls are complementary: changing one recalculates the other so their sum remains that date's available class count. A day with both values above zero is displayed as Mixed. Today's selectable capacity uses the portal's remaining-today count; later teaching days use the academic-calendar classes/day value.

Why: users naturally plan by both specific days and whole weeks, so the week control belongs directly to each week row. The per-day split supports partial-day planning without introducing a second calculation model.

## 11. Scenario 4 — Reach a Target

Target capacity is based on effective starting state plus future teaching classes until semester end.

The target input is bounded by the calculated maximum possible attendance.

Do not validate on every keystroke. A user typing 758 must be able to finish typing. Validate on blur, change, and submit.

Recovery display should prefer meaningful time units:

- weeks
- date ranges
- partial days
- exact dates

Do not replace real teaching dates with arbitrary weekday assumptions.

Full week means the relevant teaching days of a Monday-Sunday calendar week are all covered. Actual teaching dates remain the source of truth.

## 12. Safe leave / recovery / impossible

If attendance is already >= 75%: safe.

If below 75%, solve:

(attended + x) / (total + x) >= 0.75

Use ceil() because classes are whole units.

Then check whether attending every remaining future class can reach 75%. If not: impossible. Otherwise: recovery.

Maximum safe leave is the largest missed-class count that still produces attendance >= 75%.

User-selected leave is a choice, not automatically maximum safe leave.

## 13. Today's Journey and Attendance History

The dashboard's **Today's Journey** is an on-demand view opened with **Check Today's Classes**. It calls `GET /today-attendance` and combines portal timetable data with subject-wise attendance records.

Data rules:
- The timetable endpoint is `stu_getTodaysScheduleForStudentLoggedIn.json`, requested for the selected date.
- Match timetable subjects to attendance subjects by normalized subject ID first; use timetable-provided labels only as a fallback.
- Sort classes by actual start time, converting AM/PM strings to numeric minutes.
- A class can be Present, Absent, Unknown, or Upcoming depending on portal records and schedule time/state.
- Show the timetable's real scheduled classes and remaining count; never fabricate a subject or time to fill a visual gap.
- A previous teaching-day view is available via `GET /today-attendance?date=previous`. It is a historical display only and must not alter today's planner state.
- If timetable retrieval fails, attendance history may still be shown. If neither source provides classes (e.g. Sundays, weekends, holidays, semester break, or empty schedule), do not raise an error or declare the session expired: return a clean `{no_classes: True, schedule: [], classes: []}` payload with HTTP 200, display the dedicated "No classes scheduled today" card, and keep the session badge active (Green).
- Only genuine ERP login rejections (`PortalLoginError`) indicate an expired session. Direct HTTP reuses the authenticated session to maintain connection persistence.

The route response is derived/cached in `portal.py`; browser UI code renders it and must not calculate a second version of attendance.

### Attendance by Date

The Subject Attendance page has a separate **Attendance by Date** tool:
- UI sends `GET /attendance-by-date?date=YYYY-MM-DD`.
- The selected date must be a valid date no later than today.
- The result summarizes present, absent, and unmarked records for that date and lists subjects.
- A subject with no matching record is labelled **No record**; do not treat missing data as Absent.
- This historical lookup is display-only and must not change planner/What-If state.
- The endpoint returns a client error for invalid/future dates and a portal error when retrieval fails.

## 14. Portal architecture

Reliable baseline:

new Playwright -> new Chromium -> new page -> login -> attendance -> capture API -> close browser

A persistent/shared synchronous Playwright browser was tested and caused:

cannot switch to a different thread (which happens to have exited)

Therefore do not reintroduce a shared persistent browser unless the architecture is redesigned for thread safety.

Do not sacrifice reliability for a small startup-time optimization.

## 15. Portal selectors

Current known selectors:

- username: #j_username
- password: #password-1
- login: button[type='submit']
- Academic Functions: a[pid="20009"]
- Courses: a[pid="24732"]
- Attendance: button[data-tab="attendanceTab"]
- successful login: **/home.htm

NIET host: https://nietcloud.niet.co.in

Do not casually change selectors. Inspect the real portal first if it changes.

## 16. Portal error model

PortalUnavailableError means the portal/browser/session cannot be reached or used.

PortalLoginError means NIET is reachable but login itself failed.

Keep these distinctions when they improve the UI and debugging experience.

## 17. Deferred subject-wise loading

Initial login stays lightweight.

Expensive subject-wise records are loaded only when needed:

login -> basic attendance -> user opens Subject Attendance / What-If / Today's Attendance -> load subject details

The optimization is when expensive data is fetched, not pretending NIET has a useful one-subject endpoint.

## 18. Caching rule

Subject-wise records are cached per login/session token using the subject-detail cache.

Repeated access to Subject Attendance, What-If, and Today's Attendance must reuse retrieved subject details.

Today's derived attendance is also cached. First request derives it from cached subject records; later requests return the derived result without rescanning the records.

When a login session is cleared, clear all related caches:

- subject details cache
- portal session cache
- profile photo cache
- today's attendance cache

New login must never reuse old user's portal-derived state.

## 19. Profile photo architecture and client storage

The authenticated profile photo uses a direct REST API and client-side storage:

1. **Direct API Discovery:**
   - NIET Cloud ERP exposes the student's profile photo at:
     `https://nietcloud.niet.co.in/restApi/getStudentProfileImageById.png?ddd=<JSESSIONID>`
   - On direct HTTP login, this endpoint is parsed from `<div id="header-picture">` in `home.htm` or constructed directly with the authenticated `JSESSIONID` cookie.
   - No heavy browser or brittle HTML DOM scraping is needed.

2. **MIME Sniffing & Validation:**
   - Some NIET ERP endpoints mislabel binary JPEG/PNG bytes with `Content-Type: application/json`.
   - Magic byte inspection inspects payload headers (`\xff\xd8\xff` -> `image/jpeg`, `\x89PNG` -> `image/png`).
   - Responses with length < 50 bytes or HTML redirect text are rejected as empty/invalid.

3. **Fallback For Students Without a Photo:**
   - If a student has no uploaded photo on the portal, `/profile-photo` serves `DEFAULT_AVATAR_SVG` with `image/svg+xml`.
   - The frontend renders the clean `👤` fallback avatar without displaying broken image boxes.

4. **Client-Side Storage (`TeinLibrary` in `localStorage`):**
   - Matching the attendance architecture, the profile photo (as a base64 Data URL) or no-photo state (`null`) is stored in `TeinLibrary` (`localStorage` scoped to `tein_library_<username>`).
   - Initial page loads display the photo in 0.0ms with 0 server requests.
   - If `photo === null`, the fallback avatar displays immediately without querying `/profile-photo`.
   - When the user logs out, `TeinLibrary.clearAll()` purges the photo and all portal state.
   - Server-side profile-photo cache remains scoped to the login token and is cleared on logout/session reset.
   - The `/profile-photo` endpoint serves with `Cache-Control: private, max-age=86400` and `Vary: Cookie`.

## 20. Login UX

User enters only:

- College ERP
- Password

ERP is typed as a prefix and visually becomes:

erp@niet.co.in

The domain is inline in the same field.

Do not bring back admission year, branch, student number, or generated-email setup fields.

The old generated-email approach was removed because it was confusing and could generate incorrect values.

## 21. Logout

Logout must clear portal state, all portal caches for that login, and Flask session state.

Do not rely only on clearing the browser UI.

## 22. Branding

Visible product name: TEIN.

TEIN = NIET reversed.

Visible terminology uses Skip instead of Bunk.

Internal legacy names may still contain bunk/BunkMaster identifiers for compatibility.

Do not rename internal identifiers merely for cosmetic consistency. Refactoring internal names without need can break routes, templates, calculations, or stored state.

## 23. Refresh behavior

Manual attendance refresh was removed because it often became unavailable/unreliable.

Do not casually re-add a refresh button. If fresh attendance is needed, use the login/retrieval flow unless a reliable refresh architecture is designed and tested.

## 24. Service worker / offline

There is currently no intentional service-worker implementation.

If /sw.js returns 404, do not invent a fake service worker just to remove a console message.

Offline mode is a separate future feature. The intended direction is a PWA / Offline Planner where the user manually enters attendance and TEIN performs calculations without NIET access.

Offline mode must not pretend to retrieve live portal attendance without internet.

## 25. UI architecture rules

TEIN is Android-first and should feel calm, clean, compact, and polished.

Prefer transforming existing components over creating duplicates.

If an existing component already represents the information: expand it, change its state, or reuse it.

Example: the checkpoint tracker expands into the final attendance plan instead of adding a second plan card.

UI problems should be fixed in the UI. Do not change attendance math to fix wording, spacing, or visual hierarchy.

Backend owns attendance state, dates, future classes, targets, safe leave, events, and checkpoint carry-forward.

Templates display/format that data.

## 26. Performance philosophy

Optimize in this order:

1. Avoid unnecessary portal requests.
2. Avoid repeated subject-detail retrieval.
3. Reuse derived cached data.
4. Only then optimize cheap local calculations.

Do not add complex caching for tiny arithmetic merely because a function is called twice.

If local calculation work ever becomes a measurable bottleneck, prefer a shared planner context rather than unrelated caches everywhere.

## 27. One source of truth for planning

Keep this conceptual flow:

portal data -> effective starting state -> event adjustment -> scenario engine -> projection

Do not create separate slightly-different versions of starting attendance, remaining today, future classes, target capacity, or event adjustment.

If two screens need the same value, reuse the same backend calculation.

## 28. Important deliberate non-features

These are deliberate decisions, not missing features:

- No timetable upload: no reliable timetable source.
- No generated-email setup fields: direct ERP input is simpler and safer.
- No duplicate final plan card: existing tracker already represents the plan.
- No persistent Playwright: thread-safety failure.
- No manual refresh: unreliable in current architecture.
- No fake historical checkpoint percentages: current portal data cannot reconstruct the past.
- No arbitrary calendar-day counting: attendance exists on teaching dates.
- No repeated portal fetch on every click: subject details are cached.
- No repeated Today derivation: derived data is cached.
- No future subject/timing invention: no timetable source.
- No per-keystroke target validation: it interferes with normal number entry.

## 29. Current route/entry map

Main dashboard/login: /

Portal login + attendance retrieval: /get-attendance

Logout + cleanup: /logout

Authenticated profile photo: /profile-photo

Today's journey JSON: /today-attendance (supports date=previous for previous teaching day)

Date-specific attendance JSON: /attendance-by-date?date=YYYY-MM-DD

Club directory: /clubs

Club profile: /clubs/<slug>

Published event feed: /events

Event submission form: /events/submit (new submissions remain pending review)

Official club/event media: /media/event/<club_slug>/<event_index>

Unified What-If: /what-if

Underlying scenario routes:
- /what-if?scenario=today
- /what-if?scenario=sessional
- /what-if?scenario=until-date
- /what-if?scenario=target
- /what-if?scenario=safe-leaves

Subject Attendance is part of the dashboard flow.

## 30. Git / branch safety

Development branch: version-D

Main should remain untouched unless explicitly asked to merge.

Normal pull:

cd "C:\Users\Roger\Desktop\Bunk Clean\Bunku-Bhaiya"
git switch version-D
git pull origin version-D

Run:

python app.py

Check:

git status
git log -1 --oneline

Important known-good unified What-If commits:

- 0651627 — Unify What-If planner into one planning flow
- 690d391 — Style unified What-If planner

Do not casually undo or overwrite this architecture.

Important later architecture commits include the expanded checkpoint tracker, calendar week selection, target date-range display, TEIN branding, profile-photo isolation, and Today attendance caching.

## 31. Verification before committing

Backend syntax checks:

python -m py_compile app.py
python -m py_compile portal.py
python -m py_compile scenario_engine.py
python -m py_compile bunk_calculator.py
python -m py_compile academic_calendar.py

Then run:

python app.py

UI changes should be checked through:

login -> dashboard -> Subject Attendance -> Today's Attendance -> What-If -> logout -> login again

Portal/cache changes must verify that repeated clicks do not trigger unnecessary portal requests.

## 32. Safe development workflow

Before changing something:

1. Identify ownership: portal, session, calculation, calendar, scenario, template, or CSS.
2. Search before adding: check whether the helper/component already exists.
3. Preserve data semantics: P/A/U, 75%, teaching dates, checkpoint history, event behavior.
4. Test the affected flow, not only syntax.
5. Commit one logical change at a time.
6. Update this file when a meaningful architectural/product decision is made.

## 33. UI-first development guardrails

The project is ready for UI-focused work.

When changing UI:

- Keep backend data contracts intact.
- Reuse data already supplied to the template.
- Prefer changing presentation over adding duplicate data flows.
- Do not introduce a second attendance calculation in JavaScript.
- Do not add a portal request just to make a UI component easier.
- Do not invent data for visual completeness.
- Keep mobile/Android-first behavior in mind.
- Test loading, empty, normal, recovery, impossible, and completed states where applicable.
- Preserve clear action hierarchy and accessible controls.
- If a UI improvement requires backend work, make the smallest clean backend change and document why.

## 34. Anti-regression checklist

Before accepting a change:

- [ ] Did I create a second source of truth?
- [ ] Did I create a duplicate component instead of reusing one?
- [ ] Did I add a portal request that could use cached data?
- [ ] Did I use calendar days instead of TEACHING_DAYS?
- [ ] Did I invent future timetable information?
- [ ] Did I change 75% semantics?
- [ ] Did I treat current attendance as historical checkpoint attendance?
- [ ] Did I reapply a passed checkpoint's old plan?
- [ ] Did I mutate real attendance because of a What-If event?
- [ ] Did I move calculation logic into the UI?
- [ ] Did I rename internal legacy identifiers unnecessarily?
- [ ] Did I affect login/logout isolation?
- [ ] Did I reintroduce persistent Playwright?
- [ ] Did I test the actual user flow?
- [ ] Did I record the important decision here?

## 35. Change log

Append meaningful architectural/product decisions here. Do not delete previous entries.

Format:

DATE:
CHANGE:
FILES:
WHY:
WHAT WE DELIBERATELY DID NOT DO:
TEST:
RESULT:

The goal of this file is not to document every line of code. It exists to preserve why the system works the way it does, so future UI/backend work does not accidentally undo a deliberate decision.

DATE: 2026-10-15
CHANGE: Added an on-demand Today’s Journey using NIET’s timetable endpoint, a previous-teaching-day historical view, and an Attendance by Date lookup on Subject Attendance.
FILES: portal.py, app.py, templates/dashboard.html, static/style.css.
WHY: Let the student inspect actual scheduled classes and date-specific attendance without polluting the current planner with historical data.
WHAT WE DELIBERATELY DID NOT DO: Do not invent timetable subjects/times; do not classify a missing subject record as absent; do not let historical date lookup mutate What-If/planner state; do not duplicate attendance calculations in JavaScript.
TEST: Changes were pushed to version-D, but runtime/browser verification has not yet been confirmed.
RESULT AT THAT POINT: Feature code was present. A 30-second abort/recovery path was temporarily tried, then deliberately reverted after the user asked to restore the original behavior. See the 2026-10-15 follow-up entry for the final loading-state fix.

DATE: 2026-10-15
CHANGE: Audited the current version-D implementation and recorded the mixed Attend/Skip date planner, club profile data/overrides, event source registry, pending event submission store, and official-PDF media extraction.
FILES: templates/scenario_extra.html, scenario_engine.py, app.py, clubs.py, events.py, event_sources.py, event_submissions.py, event_media.py, templates/clubs.html, templates/club_detail.html, templates/events.html, templates/event_submit.html, static/style.css.
WHY: These implementation details were present in the branch but were not sufficiently represented in the project memory/change log. The distinction between curated/published information and unverified submissions is a core product rule.
WHAT WE DELIBERATELY DID NOT DO: Do not invent campus events; do not automatically claim access to private messaging channels; do not publish pending submissions; do not allow arbitrary external URLs into the PDF image extractor.
TEST: Source files and route implementations were reviewed through the version-D branch; the changed browser loader passed a JavaScript syntax parse. No local Flask/browser test was run in this environment.
RESULT AT THAT POINT: Project memory reflected the branch inventory. The temporary 30-second client timeout and 10-second browser-startup limits were subsequently reverted; do not treat those timeout settings as current behavior. See the latest Today's Journey entry below.


## 36. Engineering decision layer

This file is the project's memory, not a duplicate README and not a copy of the source code.

### When adding a feature

1. Define the user-visible behavior in one sentence.
2. Identify the existing source of truth that already owns the data.
3. Reuse that owner before creating a new helper, route, cache, or state field.
4. Keep simulation separate from real portal state.
5. Prefer one clean data flow over several convenient shortcuts.
6. Test the edge cases before polishing the UI.

### When fixing a bug

Trace the value backwards:

UI symptom → template value → route/session value → scenario calculation → normalized state → portal source.

Fix the earliest incorrect layer, not the last layer where the bug becomes visible.

### When performance feels slow

Do not optimize by instinct. First identify whether the delay is caused by:

- portal/network work
- Playwright startup
- subject-detail retrieval
- repeated derived-data work
- rendering/UI behavior

Portal work is expensive. Local arithmetic usually is not.

### When a new UI needs data

First ask whether the dashboard already receives the required value. If yes, reuse it. If not, add the value at its actual owner rather than calculating it in the template.

### When a rule changes

Update the owner first, then every consumer should follow it. Do not patch individual screens until they happen to display the new result.

---

## 37. Data-flow invariants

These relationships should remain true unless the product model is deliberately changed:

P/A/U normalization:

    portal P + portal A = portal-posted total
    site total = P + A + U
    effective present = P + U

Planning:

    planning starts from effective state
    future classes are not current attendance
    events affect projections only

Calendar:

    attendance-bearing dates come from TEACHING_DAYS
    classes/day comes from the academic calendar

Checkpoints:

    passed without a saved plan = completed, not reconstructed
    saved projection = eligible to carry forward
    fresh portal retrieval = fresh planning state

These are invariants, not implementation suggestions.

---

## 38. Current project shape

The important dependency direction is:

    portal.py
        ↓
    attendance_state.py
        ↓
    scenario_engine.py / bunk_calculator.py
        ↓
    app.py
        ↓
    templates + static UI

The dependency should not become circular just because a screen needs a value.

In particular:

- templates should not become calculation engines
- JavaScript should not become an alternate attendance backend
- portal.py should not know how a page is rendered
- academic_calendar.py should not know about Flask sessions
- scenario_engine.py should not depend on browser UI state

---

## 39. Documentation rule

There should be one internal project brain: this file.

Do not create Mind2.md, architecture-final.md, notes-final-final.md, or another internal memory file to hold decisions that belong here.

README.md has a different job: it is the public project introduction. It should stay short and user-facing.

If an architectural decision is important enough that a future developer must know it, record it here instead of creating another MD file.

---

## 40. Definition of a safe change

A change is architecturally safe when:

- the correct owner still owns the rule
- there is no second source of truth
- real portal state is not polluted by simulation
- teaching dates remain calendar-driven
- checkpoint history is not fabricated
- login/session data cannot leak across users
- existing reusable UI is preferred over duplication
- the affected flow has been tested
- the reason for any new architecture is recorded here

If a change cannot satisfy these conditions, it needs a deliberate architecture decision rather than a quick patch.

## 29. Test guardrails

Calculation/state changes should be protected by focused tests. Scenario tests use a fixed logical “today” so they do not expire merely because the real calendar moves forward. Attendance-state tests cover subject-record authority, legacy-total fallback, unmarked classes, and remaining-today normalization.

Do not make production date logic depend on test dates; tests control the clock explicitly.


## 41. Clubs, Events, and Event Collection

Clubs are TEIN's first campus module beyond attendance.

### Club directory and profiles

- `clubs.py` owns the baseline club directory, stable slugs, profile lookup, source metadata, aliases, links, activities, images, achievements, historical notes, recruitment metadata, and curation status.
- Routes: `/clubs` and `/clubs/<slug>`.
- `data/clubs/<slug>/profile.json` can add profile-backed club records or override curated profile details without changing the templates.
- The directory/profile UI supports search, category filters, individual club profiles, official/social links, media, and sourced information.
- Keep club information curated. Do not invent names, events, contacts, recruitment status, achievements, or social links. A source is evidence for curation, not automatic proof that every detail is current.

### Events and submissions

- `events.py` owns the published event feed. `EVENTS` is intentionally empty until there are verified/published records; never add invented sample events just to fill the UI.
- `event_sources.py` lists collection channels: Instagram, WhatsApp, Telegram, posters/PDFs, word of mouth, and club/student/department submissions. This is a source registry, not a claim of automatic access to private chats.
- Routes: `/events` for the published feed and `/events/submit` for the submission form.
- `event_submissions.py` stores reports in SQLite (`data/tein_events.db` by default; `EVENT_DB_PATH` can override it). New reports default to `pending`; they must not appear in the public feed until reviewed and published.
- Preserve the distinction between collecting a report and verifying/publishing an event. Store source type and source/proof references where provided.

### Media extraction

- `event_media.py` lazily extracts candidate photos from official NIET PDF sources using PyMuPDF and caches extracted media under `static/assets/events`.
- Only HTTPS PDF URLs on the explicit NIET host allowlist are accepted. Keep source validation and image-quality filtering; do not turn this into unrestricted URL fetching.
- `/media/event/<club_slug>/<event_index>` is the app's media-serving route.

Longer term, the club/event content should be movable behind a database-backed content layer without forcing a rewrite of the presentation layer. Keep verified event records, raw submissions, and club profiles as separate concepts.

DATE: 2026-10-15
CHANGE: Polished the Today's Journey presentation, then fixed the stuck Loading... label with a guaranteed client-side cleanup path. The final fix adds a `finally` block to `loadAttendanceJourney()` so both action buttons are re-enabled and any leftover Loading... label is restored even if response rendering throws. The CSS-only UI polish improves timetable spacing, class-status badges, summary counts, error styling, and mobile layout.
FILES: templates/dashboard.html, static/style.css.
WHY: The endpoint was returning valid JSON and the timetable/result could render, but the button could remain in a transient loading state. The cleanup belongs in the browser interaction lifecycle; the UI polish belongs in CSS.
WHAT WE DELIBERATELY DID NOT DO: Do not add AbortController or a new client timeout; do not add browser-startup timeouts in portal.py; do not change attendance calculations, endpoint payloads, portal fetching, caching, or the timetable matching logic. The earlier timeout experiment was explicitly reverted. Do not edit main; development remains on version-D.
TEST: User pulled the final dashboard change and confirmed that the Loading... issue now works. GitHub source was re-fetched after commits to confirm the final dashboard includes the `finally` cleanup and that the timeout experiment is absent. UI styling was committed separately in static/style.css. No independent local browser automation was run by the assistant.
RESULT: Final fix commit `5dff52e`; UI-only styling commit `a3d34c3`. User confirmed the button now works. If the issue recurs, inspect browser console/runtime errors and cached page state before adding timeouts or changing backend behavior.
