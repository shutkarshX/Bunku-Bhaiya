# TEIN — Complete Workflow & Architecture Reference (`WORK.md`)

> **Permanent Single Source of Truth** for the end-to-end data lifecycle, caching rules, tab sharing, Today's Journey status mapping, What-If planning flow, and live syncing in TEIN.

---

## 1. System Architecture: The Client-Side Granular "Library" (`localStorage`)

Instead of monolithic full-semester dumps or keeping heavy user data in server RAM, TEIN operates on a **Client-Side Granular Library** stored directly in the student's browser `localStorage`:

```
                                [NIET College ERP]
                                        │
                         [TEIN Server: Lean Gateway]
                                        │
           ┌────────────────────────────┴────────────────────────────┐
           ▼                                                         ▼
   [Summary Layer]                                      [Granular Subject Library]
• Portal Present (P)                                    localStorage: tein_library_{username} = {
• Portal Absent (A)                                       subjects: {
• Freeze / Unmarked (U)                                     [subject_id]: { name, records: [...], updated_at }
• Overall % & Subject %                                   },
(Saved in session cookie & localStorage)                  journey: {
                                                            [date_iso]: { journey_data, updated_at }
                                                          },
                                                          meta: { last_sync }
                                                        }
```

### Core Invariants
1. **Lightweight Login:** Login retrieves only the summary table. Never fetch heavy subject lecture logs on initial login.
2. **Client-Owned Library (`localStorage`):** The student's device holds their granular Library in `localStorage`. The server remains a lean, stateless gateway and does not store per-user lecture history in Python memory.
3. **Instant 0.0ms Reads:** If a subject or journey date is already present in `localStorage`, the UI reads and renders it instantly with **0 server requests**.
4. **Granular On-Demand Deposits:** When a subject or date is missing (cache miss), the client requests only that specific item from the server. The server fetches it from NIET ERP, returns JSON, and the client deposits it into `localStorage`.
5. **Sync Live Updates:** On clicking Sync Live, fresh data from ERP replaces the old records in `localStorage` one-by-one. No hidden timers or background polling.
6. **Never Calculate in Today's Journey:** Today's Journey is a real-time status viewer only. It never calculates What-If projections or bunk math.
7. **Never Invent Data:** Timetable slots and subject periods are never fabricated. Missing attendance records are never classified as Absent.
8. **Historical Isolation:** Historical lookups (Previous Day, Date Search) are strictly display-only and must never alter today's planning state.
9. **Data vs. Viewpoint Isolation:** The underlying data in the Library is shared seamlessly across the entire app, but each page's **UI viewpoint** opens clean and fresh (no sticky open drawers, half-scrolled cards, or dirty UI state carried over between pages).

---

## 2. Page-by-Page & API-by-API Flow (Part 1: Login to Home)

---

### Step 1: Student Login (`POST /get-attendance`)

#### User Action
Student types their ERP username and password on `/login` (or on `/`) and clicks **Get Attendance**.

#### Backend Working (`routes/auth.py` $\rightarrow$ `portal/auth.py` $\rightarrow$ `portal/client.py`)
1. **Direct HTTP Authentication (~300ms):**
   - Posts credentials directly to NIET ERP login endpoint (`/j_spring_security_check` or direct HTTP session).
   - If transient network reset occurs, retries once immediately before any browser fallback.
2. **Lightweight Summary Retrieval:**
   - Calls NIET summary endpoint: `stu_getStudentBatchCourseAttendanceList.json`.
   - Parses the summary table:
     - $P = \text{portal present}$
     - $A = \text{portal absent}$
     - $U = \text{unmarked / unfreezed}$
     - Overall percentages ($\text{Portal} = P/(P+A)$, $\text{Site} = P/\text{Total}$, $\text{Effective} = (P+U)/\text{Total}$).
     - Subject summary list: Name, Code, Attended, Absent, Total, Percentage.
3. **Profile Photo Extraction:**
   - Obtains the direct REST API endpoint: `https://nietcloud.niet.co.in/restApi/getStudentProfileImageById.png?ddd=<JSESSIONID>`.
   - Fetches and caches image bytes once in `_PROFILE_PHOTO_CACHE[token]` with MIME sniffing (`\xff\xd8\xff` -> `image/jpeg`, `\x89PNG` -> `image/png`).
   - If empty or student has no uploaded photo, records `photo: null` and falls back cleanly to `DEFAULT_AVATAR_SVG`.
4. **Session Cookie Storage:**
   - Saves summary table in Flask cookie: `session["attendance_data"]`.
   - Saves username in `session["portal_username"]`.
   - Encrypts password using Fernet symmetric encryption and saves in `session["portal_auth_enc"]`.
   - Sets `session.permanent = True` (30 days).
   - Initializes `planner_loaded = False`, `planner_event_checked = False`.
5. **Redirect:**
   - Redirects student to Home Dashboard (`/`).
   - **Zero detailed subject lecture logs are fetched during login.**

---

### Step 2: Home Page Load (`GET /`)

#### User Action
Student lands on `/` immediately after login, or by clicking **Home** in the navigation bar.

#### Backend Working (`routes/dashboard.py:dashboard` $\rightarrow$ `helpers.py:render_dashboard`)
1. **0 Network Calls to NIET:**
   - Reads `session["attendance_data"]` directly from the session cookie.
   - Calculates starting Effective Attendance and Safe Margins from the summary table in < 0.1ms local math.
2. **Renders `templates/dashboard.html` with `page="home"`:**
   - **Campus Sunset Hero Banner:** Mascot and welcome greeting.
   - **Top Action Bar:**
     - `Sync Live` button (`#attendance-sync-btn`).
     - Session status badge (`#attendance-session-badge`): shows `Session Active` (green dot) or `Session Expired · Reconnect` (warning dot).
   - **The 3 Overall Stat Cards:**
     1. *College Site Attendance:* Percentage and ratio ($P / \text{Total}$).
     2. *Freeze / Unmarked Classes:* Total $U$ classes already held but not yet posted.
     3. *Effective Attendance:* Percentage ($(P+U) / \text{Total}$), Safe $\ge 75\%$ indicator, and Safe Margin pill (*"X can skip"* or *"Need +Y"*).
   - **The Daily Journey Card (`#today-attendance-card`):**
     - Sits in an idle state.
     - Header: *Daily Journey*.
     - Date badge: *Select a day*.
     - Two segmented tabs: `[Today]` and `[Previous Day]`.
     - Results container is hidden (`hidden=true`).
     - **No automatic network calls are triggered on page load.**
3. **Profile Photo (Client Storage & `GET /profile-photo`):**
   - Frontend checks `TeinLibrary.getPhoto()` (`localStorage`) first: renders instantly in 0.0ms with 0 network calls.
   - If not cached yet, requests `/profile-photo`, converts to base64 Data URL, and saves to `TeinLibrary`.
   - If user has no photo, stores `null` in `TeinLibrary` to immediately show the fallback `👤` avatar on subsequent visits without requesting `/profile-photo`.
   - Route `profile_photo()` serves bytes directly from `_PROFILE_PHOTO_CACHE[token]` in 0.1ms.
   - Never makes network calls to NIET ERP.

---

### Step 3: Daily Journey — Clicking `[Today]` (`GET /today-attendance`)

#### User Action
Student clicks the `[Today]` tab on the Daily Journey card to see their classes today.

#### Frontend Working (`static/js/dashboard.js:loadTodayAttendance`)
1. **Client-Side Library Check (`localStorage`):**
   - Checks `localStorage` for `tein_library_{user}.journey["today"]`.
   - **Hit (Same Calendar Day):** If today's journey was already cached for today's calendar date (`YYYY-MM-DD`), renders the timeline and stats **instantly in 0.0ms with 0 server requests**!
2. **On Cache Miss or New Day (Across Midnight):**
   - Switches tab highlight to `[Today]`.
   - Sets date badge to *Loading...*.
   - Sends `GET /today-attendance` with `signal: journeyAbortController.signal`.
   - On response: deposits result into `localStorage` (`journey["today"]`) and renders.

#### Backend Working (`routes/dashboard.py:today_attendance` $\rightarrow$ `portal/schedule.py:get_today_attendance_details`)
1. **Cache Check:**
   - Checks server-side memory cache if warm. If present $\rightarrow$ returns immediately in **0ms**!
2. **Step 3.1 — Fetch Timetable First (~40ms):**
   - Calls NIET timetable endpoint:
     `GET /stu_getTodaysScheduleForStudentLoggedIn.json?date=Nov 14,2026`
   - Returns today's scheduled slots (period start time, end time, subject ID, lecture type).
   - Extracts the **distinct subject IDs** scheduled for today (typically 2 to 4 subjects out of 8–10 total).
3. **Step 3.2 — Targeted Subject Fetch (~100ms):**
   - For each distinct subject ID scheduled today:
     - Is it already in the Library?
       - **YES:** Reuse cached records in 0ms.
       - **NO:** Fetch lecture records for that subject via direct HTTP worker (`/stu_getSubjectWiseStudentAttendance.json`).
       - Deposit into Library.
4. **Step 3.3 — Slot Status Classification:**
   For each scheduled period in today's timetable:
   - Check if a lecture record exists for this subject on today's date matching the time slot:
     - **Present:** Record exists and status is "Present" $\rightarrow$ `status: "present"`, label: `✓ Present` (green mascot sticker).
     - **Absent:** Record exists and status is "Absent" $\rightarrow$ `status: "absent"`, label: `✕ Absent` (red mascot sticker).
   - If **NO record exists** (or unposted):
     - Compare slot end time with current clock time:
       - **Unmarked:** Slot end time has **already passed** $\rightarrow$ `status: "unknown"`, label: `Unmarked` (held but attendance not posted yet / free period / frozen).
       - **Upcoming:** Slot start/end time is **in the future** $\rightarrow$ `status: "unknown"`, label: `Upcoming` (`⏳ Upcoming`).
5. **Step 3.4 — Store and Return:**
   - Returns JSON: `{ date, is_today: true, date_display, present, absent, logged, remaining, classes, schedule, no_classes }`.
   - **No Classes Scheduled Handling (Sundays/Holidays):** When timetable returns no periods and no classes were logged for today, sets `no_classes: true`, returns HTTP 200, and does not declare the session expired.
   - **Crucial Rule:** No What-If bunk math or scenario projections are forced here. Pure live schedule & status.

#### Frontend Presentation
- Date badge updates to: `Today · 14 November 2026`.
- Stats row displays: `X Present · Y Absent · Z Remaining`.
- Toggle button: `[View journey details]` expands the mascot timeline showing every period, subject name, time, and status badge.
- When `no_classes: true`: renders the dedicated "No classes scheduled today" card, hides the details toggle, and preserves the active Green session badge.

#### Inactive Session & Error Handling
- **Never Stuck on Loading:** If the fetch fails, the date badge is immediately restored to `Today` (or `Previous Day`), eliminating any permanent "Loading..." display.
- **Accurate Expiry Only:** Only genuine authentication rejections (`PortalLoginError`) trigger the expired state (HTTP 401). Routine empty schedules or non-auth network hiccups return HTTP 200 so active sessions never falsely turn Red.
- **Fast-Fail Direct HTTP (< 50ms):** Direct HTTP immediately detects HTTP 302 login redirects from NIET ERP and fails fast with `PortalLoginError`. It never launches a heavy headless Chromium browser when a session cookie is simply expired, ensuring the Reconnect card appears in under 0.2s.
- **Prioritizing Reconnect Over Blind Retry:** When the college ERP session is expired or unavailable, the card renders the **`[⚡ Reconnect Portal]`** card with a secondary `[↻ Retry]` option.
- **Automatic Re-Trigger:** Tapping Reconnect Portal opens the Quick Re-login modal. Once reconnected, it **automatically re-triggers the journey fetch** and populates today's timetable immediately with 0 extra clicks.

---

### Step 4: Daily Journey — Clicking `[Previous Day]` (`GET /today-attendance?date=previous`)

#### User Action
Student clicks the `[Previous Day]` tab to see what happened on the previous teaching day.

#### Frontend Working (`static/js/dashboard.js:loadPreviousTeachingDay`)
1. **Client-Side Library Check (`localStorage`):**
   - Checks `localStorage` for `tein_library_{user}.journey["previous"]`.
   - **Hit:** If already present in `localStorage`, renders the timeline and stats **instantly in 0.0ms with 0 server requests**!
2. **On Cache Miss:**
   - Switches tab highlight to `[Previous Day]`.
   - Sends `GET /today-attendance?date=previous`.
   - On response: deposits result into `localStorage` (`journey["previous"]`) and renders.

#### Backend Working (`routes/dashboard.py:today_attendance` $\rightarrow$ `portal/schedule.py:get_previous_teaching_day`)
1. **Cache Check:**
   - Checks server memory cache. If present $\rightarrow$ returns in **0ms**.
2. **Finding the Previous Teaching Day:**
   - Needs to find the latest teaching date before today with recorded attendance: $\text{target\_date} = \max(\text{recorded\_dates} < \text{today})$.
   - Checks the Library for all subjects:
     - Any subjects missing? Fetch only the missing subjects.
     - **Massive Win:** The Library now contains **100% of all subjects**!
3. **Retrieving the Past Journey:**
   - Calls `load_today_schedule(token, target_date)` for that past date.
   - Correlates timetable slots with records for that past date.
   - Classifies each slot as Present, Absent, or Unmarked.
4. **Historical Isolation Invariant (`Mind.md` Section 13):**
   - The Previous Day view is **DISPLAY-ONLY HISTORY**.
   - It **never mutates today's planner state**, today's remaining classes, or What-If calculations.
5. **Returns JSON to client.**

#### Frontend Presentation
- Date badge updates to past date (e.g. `Friday, 13 November 2026`).
- Stats row and timeline show the historical breakdown for that past date.

---

### Step 5: Returning to Home from Another Page (`GET /`)

#### User Action
Student was on another page (e.g. Subjects, What-If, Clubs) and clicks **Home** (`/`) or hits browser Back.

#### Behavior & State Preservation
1. **Instant Render (0ms):**
   - `render_dashboard()` reads `session["attendance_data"]`.
   - Summary cards (Site %, Unmarked, Effective %, Margin pill) render instantly without network calls.
   - Profile photo served from memory cache in 0.1ms.
2. **Daily Journey Card Reset:**
   - Daily Journey sits idle at *Select a day*.
   - **If the student taps `[Today]`:**
     - If tapped earlier in this session $\rightarrow$ **0ms from `_TODAY_ATTENDANCE_CACHE`**!
     - If not tapped earlier, but other pages deposited subjects into the Library $\rightarrow$ only makes the ~40ms timetable call, reuses subjects from the Library, and renders in ~40ms.
   - **If the student taps `[Previous Day]`:**
     - If tapped earlier $\rightarrow$ **0ms from cache**!
     - If not tapped earlier $\rightarrow$ reuses Library, fetches only missing subjects, and renders.
3. **What-If State Preservation:**
   - What-If planning state (`session["pending_event"]`, targets, leave selections) is **never touched or wiped** by visiting Home.
   - Student can return to What-If anytime and their plan is 100% intact.

---

## 3. Data & Cache Lifecycle (Login to Home)

| Item | Storage Location | When It Is Created / Populated | When It Is Cleared / Reset | Reused By |
|---|---|---|---|---|
| **Summary Table ($P, A, U, \%$)** | `session["attendance_data"]` (Flask cookie) & `localStorage` | On Login (`POST /get-attendance`) | On Logout (`/logout`) or updated on Sync Live | Home cards, Subjects table, What-If baseline |
| **Profile Photo** | `TeinLibrary` (`localStorage`) / `_PROFILE_PHOTO_CACHE[token]` | On Login / Initial Load | On Logout / Session Reset | Home avatar, Top nav menu (0.0ms instant load) |
| **Subject Library** | Browser `localStorage` (`tein_library_{user}.subjects`) | Granularly when a subject is viewed (Today, Previous, or Drawer) | Replaced on Sync Live or cleared on Logout | Shared by Today, Previous Day, Subject Drawers, Date Search, What-If |
| **Today Journey Cache** | Browser `localStorage` (`tein_library_{user}.journey`) | First time `[Today]` or `[Previous Day]` is clicked | Replaced on Sync Live or cleared on Logout | Instant 0ms re-render (Today valid for calendar day) |

---

---

## 4. Page-by-Page & API-by-API Flow (Part 2: What-If Planner)

---

### Step 6: What-If Planner Entry (`GET /what-if`) — 0 Network Calls

#### User Action
Student clicks **What-If** in the top navigation bar.

#### Behavior
1. **Zero Requests to NIET:** Reads summary baseline from `session["attendance_data"]`.
2. **Unified Planner Menu (If no `?scenario=` in URL):**
   - **Step 1: What are you planning?**
     - `Attend` (Simulate attending classes $\rightarrow$ Gain)
     - `Skip` (Simulate missed / bunked classes $\rightarrow$ Impact)
     - `Reach a target` (Goal: classes needed to hit 75% or 80%)
     - `Safe leaves` (Margin: maximum classes you can safely skip)
   - **Step 2: Choose your time horizon:**
     - `Today` (Immediate $\rightarrow$ routes to `?scenario=today`)
     - `Sessional` (Checkpoint $\rightarrow$ routes to `?scenario=sessional`)
     - `Choose a date` (Calendar $\rightarrow$ routes to `?scenario=until-date`)
     *(Selecting "Reach a target" routes directly to `?scenario=target`, "Safe leaves" routes directly to `?scenario=safe-leaves`)*.
3. **Scenario Switcher Bar:**
   Inside any scenario, a top pill bar enables instant switching:
   - `⚡ Today` | `🎯 Target %` | `🛡️ Safe Leaves` | `🏁 Sessional` | `📆 Calendar` | `← Menu`
   - Switching between scenario tabs makes **0 network calls**.

---

### Step 7: The 3-Gate Screen Lifecycle (Common to Every Scenario)

Every scenario view runs through a standard 3-gate check:

#### Gate 1: Check Today's Classes (`if not planner_loaded`)
- TEIN needs today's timetable context to know how many classes took place today.
- **If student already clicked "Today" on Home:** `planner_loaded` is ALREADY True $\rightarrow$ Gate 1 passes in **0ms**!
- **If not loaded yet:** Displays:
  > *"TEIN needs today's attendance before planning can begin: [Load attendance]"*
  - Clicking `[Load attendance]` submits `POST /load-planner`.
  - Fetches **only today's timetable and today's 2–4 scheduled subjects** (deposits into Library).
  - Sets `session["planner_loaded"] = True` and reloads the scenario view.

#### Gate 2: Today's Event Prompt (Asked ONCE) (`elif not planner_event_checked`)
- If today has remaining classes ($\text{remaining\_today} > 0$) and student has not answered:
  Shows `_today_context.html`:
  > *"One quick question about today: Did you attend an event today? Used across your planning scenarios, so you only answer this once."*
  - **Option A (No event today):** Submits `POST /event` with `event_action=none` $\rightarrow$ saves `pending_event = None`, sets `planner_event_checked = True`.
  - **Option B (Yes, there was an event):** Student enters classes covered ($k \le \text{remaining\_today}$) and whether attended (Yes/No) $\rightarrow$ saves `session["pending_event"] = event`, sets `planner_event_checked = True`.
- **Calculates Effective Starting State:**
  $$\text{actual\_remaining} = \text{remaining\_today} - \text{event\_classes}$$
  $$\text{Effective Attended} = \text{Portal Present} + \text{Unmarked} + \text{Event Attended}$$
  $$\text{Effective Total} = \text{Portal Total} + \text{Unmarked} + \text{Event Classes}$$
- Once answered, Gate 2 is **passed for ALL 5 scenarios**. It is never asked again during tab switching.

#### Gate 3: The Scenario Calculator View
The scenario view renders and is ready for simulation.

---

### Step 8: The 5 Scenarios & Calculation Engines

#### Scenario 1: Today's Lectures (`?scenario=today`)
- Shows available remaining classes pool ($\text{remaining\_today} - \text{event\_classes}$).
- Dual numeric steppers: `Attend: X` and `Skip: Y` (sum $\le \text{remaining}$).
- Clicking `Calculate` submits `POST /scenario/today`.
- **Local Math (< 5ms, 0 network calls):**
  $$\text{Projected \%} = \frac{\text{effective\_attended} + X}{\text{effective\_total} + X + Y} \times 100$$
- Displays projected percentage, before/after comparison pill, and difference indicator.

#### Scenario 2: Sessional Checkpoints (`?scenario=sessional`) — Dynamic Chained Roadmapping
- First-time prompt: *Set your attendance requirement: [ 75 ] %* (`POST /planner-target`).
- **Dynamic Active Checkpoint Detection:**
  - Evaluates `date.today()` against `CHECKPOINTS` (Sessional 1, Sessional 2, Sessional 3).
  - Any checkpoint whose date has already passed is marked **Completed** (historical; no fake past percentages).
  - Planning starts dynamically at the **first non-completed checkpoint** (e.g. Sessional 1 at semester start, or Sessional 2 mid-semester).
- **The Chaining Mechanism:**
  1. For the active checkpoint:
     - Calculates teaching classes remaining between today and that sessional date.
     - Tells the user: *"To stay above your target (e.g. 75%), you can safely skip up to Y classes."*
     - Asks the user: *"How many leaves do you want to take?"* (days/classes).
     - Submits `POST /sessional-X` $\rightarrow$ calculates projected attendance percentage at that checkpoint.
  2. **Carried Forward to the Next Checkpoint:**
     - That projected attended & total count becomes the **starting baseline for the next upcoming checkpoint**!
     - Student inputs leaves for the next checkpoint $\rightarrow$ projected $\rightarrow$ carries forward to Sessional 3.
  3. Creates an end-to-end semester roadmap on the Sessional Tracker.

#### Scenario 3: Reach a Target (`?scenario=target`)
- Student enters goal percentage (e.g. `75%` or `80%`).
- Input bounded by maximum theoretical capacity (attending 100% of future classes until semester end).
- Submits `POST /scenario/target`.
- **Formula:**
  $$x = \left\lceil \frac{\text{target} \times \text{effective\_total} - \text{effective\_attended}}{1 - \text{target}} \right\rceil$$
- Returns: Classes needed ($x$), days needed, date range, and grouped day-by-day plan.

#### Scenario 4: Safe Leaves (`?scenario=safe-leaves`)
- Student enters target threshold (default 75%).
- Submits `POST /scenario/safe-leaves`.
- **Formula:**
  $$y = \left\lfloor \frac{\text{effective\_attended} - \text{target} \times \text{effective\_total}}{\text{target}} \right\rfloor$$
- Returns: Maximum classes student can safely bunk while staying $\ge 75\%$.

#### Scenario 5: Plan Between Dates (`?scenario=until-date`)
- Interactive calendar built strictly on `TEACHING_DAYS` (non-teaching days blocked).
- Week selectors on left row (select whole weeks).
- Day clicking / drag-painting + per-day Attend/Skip split.
- Submits `POST /scenario/until-date`.
- Returns: Projected percentage and day-by-day breakdown.

---

### Step 9: Resetting a Scenario (`/scenario/reset?scenario=...`)

#### User Action
Student clicks the `[↺ Reset]` button in the scenario header.

#### Behavior
1. **Clears Projected Calculation Data Only:**
   - Resets the calculation results, chosen leaves, sliders, or projected numbers for that scenario.
2. **Preserves Today's Event Decision:**
   - **Crucial Rule:** `session["planner_event_checked"]` and `session["pending_event"]` are **STRICTLY PRESERVED**!
   - It does **NOT** re-prompt the event question on reset.
   - The student can immediately play with different inputs and numbers without being interrupted.
3. **Preserves the Library in Memory:**
   - Cached subject records remain untouched.

---

---

## 5. Page-by-Page & API-by-API Flow (Part 3: Subjects Page)

---

### Step 10: Subjects Page Load (`GET /subjects`) — 0 Network Calls

#### User Action
Student clicks **Subjects** in the top navigation bar.

#### Behavior
1. **Zero Requests to NIET:** Reads `session["attendance_data"]`.
2. **Instant Render (0ms):**
   - **Subject Health Summary Pills:**
     - `[X subjects]` (All)
     - `[Y safe (≥75%)]` (Filters table on click)
     - `[Z need recovery (<75%)]` (Filters table on click)
   - **Live Search Bar (`#subject-search-input`):**
     - Client-side live search filtering by subject name or code.
   - **Subject Overview Table:**
     - Columns: Subject Name, Code, Present ($P$), Absent ($A$), Total, Percentage (with progress meter), Status / Margin Badge (*"X can skip"* or *"Need +Y"*), Faculty.
     - Every row is clickable to view lecture history.

---

### Step 11: Clicking a Subject Row $\rightarrow$ Lecture Drawer (`/subject-details/<index>`)

#### User Action
Student clicks on any subject row (e.g. *Operating Systems*).

#### Behavior
1. **Client-Side Library Check (`localStorage`):**
   - **Was this subject already fetched?** (e.g. exists in `localStorage` under `tein_library_{user}.subjects[subject_id]`):
     - **YES:** The drawer expands **instantly in 0.0ms from localStorage**! Zero network calls.
     - **NO:** Calls `GET /subject-details/<index>` to fetch **only that single subject's lecture history** (~80ms).
     - Deposits that subject into `localStorage` (`tein_library_{user}.subjects[subject_id]`) so it is stored directly on the student's device.
2. **Inside the Lecture Log Drawer:**
   - Header: *LECTURE LOGS · [Subject Name]*, `[✕ Close log]` button.
   - Filter Buttons: `[All (count)]`, `[Present (count)]`, `[Absent (count)]`.
   - Lecture History Table: Sr. No., Date, Lecture Time (`stime - etime`), Session No, Status Badge (`Present`, `Absent`, or `Unmarked`).
3. **Closing Drawer:**
   - Clicking `[✕ Close log]` or clicking another subject collapses the drawer smoothly.

---

### Step 12: Daily Archive — "Attendance by Date" Tool (`GET /attendance-by-date?date=YYYY-MM-DD`)

#### User Action
Located at the bottom of the Subjects page. Student picks a past date and clicks `[Load date]`.

#### Behavior
1. **Backend Working (`routes/dashboard.py:attendance_by_date`):**
   - Validates that the date is a valid teaching date $\le \text{today}$.
   - Checks the Library for all subjects:
     - Reuses all subjects already in the Library.
     - Only fetches whichever subjects are missing.
     - (If "Previous Day" was clicked earlier on Home, all subjects are already in the Library $\rightarrow$ **0ms**!).
   - Summarizes records for that specific date.
2. **Output Display:**
   - Date heading (e.g. *Tuesday, 20 October 2026*).
   - Summary stat cards: Present count, Absent count, Unmarked count.
   - Subject-by-Subject Table for that date:
     - Columns: Subject, Code, Status, Present, Absent, Unmarked, Classes.
     - If no lecture on that date $\rightarrow$ labelled **"No record"** (never assumed Absent).
3. **Historical Isolation:** Strictly display-only; never mutates What-If planning state.

---

## 6. Page-by-Page & API-by-API Flow (Part 4: Sync Live & Session Reconnect)

---

### Step 13: Sync Live (`POST /sync-attendance`)

#### User Action
Student clicks the **Sync Live** button (available on Home, Subjects, and What-If headers).

#### Behavior
1. **Step 13.1 — Session Health & Auto-Reauth Check:**
   - Checks if the college ERP session is alive in memory.
   - **If Session Expired or Server Restarted:**
     - **Path A (User checked "Remember Me" / Keep me signed in on login):**
       - TEIN has the encrypted credential in `session["portal_auth_enc"]`.
       - TEIN **silently re-authenticates in the background** on the student's behalf (~300ms)!
       - Gets a brand-new live portal token seamlessly without interrupting the student.
     - **Path B (User did NOT check Remember Me):**
       - Returns `{"success": false, "error": "expired"}` (status 401).
       - Frontend immediately opens the **Quick Re-login Modal** so the student enters their password to reconnect.
2. **Step 13.2 — Live Refresh & localStorage Update:**
   - Once session is confirmed/renewed:
   - Fetches the **live summary attendance table** from NIET ERP.
   - Updates `session["attendance_data"]` ($P, A, U, \%$, Margin pill).
   - Replaces/updates the cached records in `localStorage` one by one, keeping the student's device in sync with the live portal state.
3. **Step 13.3 — Active Viewpoint Refresh & Other Pages Fresh Reset:**
   - **Active Viewpoint Maintained:** Sync Live only refreshes the visual state of the *current active screen* (e.g. if the user is on Home with Today's Journey open, it re-fetches up to that active viewpoint).
   - **Other Pages Open Fresh (Viewpoint Isolation):** Other pages do **not** carry over dirty scroll positions, half-opened drawers, or previous expanded states:
     - For example, if the student previously opened the *Operating Systems* drawer on the Subjects page, then navigated back to Home and clicked Sync Live:
       - The Home page updates live up to its open Today's Journey.
       - But when the student later clicks into the Subjects page, the Subjects page starts with a **clean, fresh viewpoint** (drawers collapsed, table at top, clean default state).
     - **Data vs. Viewpoint Principle:** The underlying **data** (newly synced OS records) is deposited into the Library (`localStorage`) and shared across all pages, but the **visual viewpoint** for any other page always opens clean and fresh!
4. **Data Sharing:**
   - Fresh data retrieved during sync is deposited into the Library (`localStorage`) / Session, and shared across all pages just like in a brand-new session.

---

### Step 14: Quick Re-login Modal Flow (`POST /quick-relogin`)

#### Trigger
Appears if the college ERP session expired and the student did not use "Remember Me".

#### Behavior
1. Modal pops up directly over the active page without leaving or refreshing.
2. Displays:
   - Student's ERP username pre-filled (readonly).
   - Password field (focused).
   - "Remember Me" toggle checkbox.
   - `[Reconnect]` button.
3. On submit (`POST /quick-relogin`):
   - Fast direct HTTP auth to NIET ERP (~300ms).
   - If Remember Me is checked, saves `session["portal_auth_enc"]`.
   - Updates session token in memory.
   - Flips top session badge to `Session Active` (green dot).
   - Silently closes modal and **automatically re-triggers the active action** (syncs live or re-loads the active Today/Previous journey) with zero lost context!

---

## 7. Master Data Lifecycle Table (All Features)

| Feature | Data Needed From ERP | If Already in Library / Session | If Missing in Library | Alter What-If State? |
|---|---|---|---|---|
| **Login** | Summary Table ($P, A, U, \%$) + Photo URL | N/A (creates session) | Fetches summary only (~300ms) | Initializes fresh state |
| **Home: Overview** | None (uses session) | 0ms instant render | N/A | No |
| **Home: Today** | Today's timetable + today's 2–4 subjects | 0ms from `localStorage` (valid for day) | Fetches today's timetable (~40ms) + missing subjects (~100ms) | No (viewer only) |
| **Home: Previous** | Past timetable + all subjects | 0ms from `localStorage` | Fetches missing subjects (fills Library to 100%) + past timetable | **Strictly No** |
| **Subjects: Overview** | None (uses session summary) | 0ms instant render | N/A | No |
| **Subjects: Drawer** | That 1 subject's lecture history | 0ms instant drawer from `localStorage` | Fetches **only that 1 subject** (~80ms) | No |
| **Subjects: Date Search**| All subjects for that past date | 0ms if Library complete | Fetches only missing subjects | **Strictly No** |
| **What-If: Entry** | None (uses session summary) | 0ms instant menu | N/A | Baseline for planning |
| **What-If: Load** | Today's timetable + today's subjects | 0ms if already in Library | Fetches today's timetable + today's subjects | Calculates $\text{remaining\_today}$ |
| **What-If: Event** | User input (No event / attended $k$) | Saved in session | N/A | Computes Effective Attendance |
| **What-If: Scenarios** | Local CPU math (< 5ms) | 0ms instant local math | N/A | Generates scenario projections |
| **What-If: Reset** | None | Clears scenario projections | N/A | **Preserves** event prompt |
| **Sync Live** | Live ERP summary + Live timetable | Replaces old records in `localStorage` | Silently re-auths if Remember Me; Modal if not $\rightarrow$ Live refresh | Updates live baseline |

