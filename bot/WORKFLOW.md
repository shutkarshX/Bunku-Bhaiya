# TEIN Instagram Bot — Complete System Architecture & Workflow Reference

> **Guiding Principle:** Students **never** send passwords in chat. All attendance cards **strictly** mirror the website dashboard's 3 values without adding unrequested safe bunk calculations.

---

## 1. Core System Invariants & Rules

1. **Privacy First:** Passwords are never accepted, requested, or logged in Instagram DMs. Authentication always happens via the TEIN portal webview.
2. **Attendance Card Purity:** The attendance summary must display **only** the 3 dashboard values computed by `attendance_state.build_attendance_state()`:
   - 🏛️ **Portal Attendance:** $P / (P+A)$ (e.g., `84.5% (42/50)`)
   - ⏳ **Freeze / Unmarked Classes:** $U$ (e.g., `3`)
   - ⚡ **Effective Attendance:** $(P+U) / (P+A+U)$ (e.g., `82.1% (45/53)`)
   *No safe bunks, margins, or extra metrics are to be added to this card.*
3. **Remember Me Respect:**
   - If **Remember Me is ON**: Credentials are AES-256 encrypted (`portal_auth_enc`) using Fernet. Background silent re-auth is allowed.
   - If **Remember Me is OFF**: No credentials are saved in storage. When the session expires, the bot returns the last recorded snapshot with a reconnect button.

---

## 2. Storage & Session Architecture

### A. Bot Sessions (`data/bot_sessions.json`)
Managed by `bot/context.py`. Keyed by student IGSID (`user_id`):

```json
{
  "1070921145994869": {
    "username": "2101330100123",
    "name": "Utkarsh",
    "remember_me": true,
    "portal_auth_enc": "gAAAAABn...",
    "details_token": "a1b2c3d4e5f6...",
    "last_attendance": {
      "portal_percentage": 84.5,
      "portal_present": 42,
      "portal_total": 50,
      "freeze_classes": 3,
      "effective_percentage": 82.1,
      "effective_present": 45,
      "effective_total": 53
    }
  }
}
```

### B. In-Memory Session Cache (`portal/cache.py`)
- Keyed by `details_token`.
- Stores raw ERP session cookies and subject data.
- Duration: 2 hours (auto-swept).
- Enables sub-150ms instant attendance refreshes via `portal.refresh_portal_attendance()`.

### C. Web Session Handshake (`routes/auth.py`)
- When student opens the login portal from chat (`/login?ig_id={sender_id}`), `session["pending_ig_id"]` holds the IGSID until ERP authentication succeeds.

---

## 3. End-to-End Workflow Scenarios

```mermaid
flowchart TD
    A([Student sends DM to @teinbot]) --> B{Is sender_id in bot_sessions.json?}

    %% Scenario 1 & 2
    B -- No / Unlinked --> C[Scenario 1: Welcome Greeting]
    C --> D[Fetch user's first_name via Meta Graph API]
    D --> E["Send Button: [ 🔐 Connect Portal ]<br>URL: /login?ig_id={sender_id}"]
    E --> F[Scenario 2: Student logs in via In-App Browser]
    F --> G{Remember Me Toggle?}
    G -- ON --> H[Encrypt password via Fernet & store portal_auth_enc]
    G -- OFF --> I[Leave portal_auth_enc empty; save only snapshot]
    H --> J[Link student in bot_sessions.json]
    I --> J
    J --> K[Webview auto-closes via window.close]
    K --> L["Bot sends Proactive Celebration DM with<br>[ 📊 Get Attendance ]"]

    %% Scenario 3
    B -- Yes / Linked --> M[Scenario 3: User requests attendance via 'att' or button]
    M --> N{Is details_token active in memory cache?}
    N -- Active (~150ms) --> O[Call portal.refresh_portal_attendance]
    N -- Expired / Inactive --> P{Is Remember Me ON?}
    P -- ON --> Q[Decrypt portal_auth_enc & call portal.get_attendance]
    P -- OFF --> R[Read last_attendance from bot_sessions.json]
    
    O --> S[Compute state via attendance_state.py]
    Q --> S
    S --> T["Send Live Attendance Card:<br>🏛️ Portal: P% (P/T)<br>⏳ Freeze Classes: U<br>⚡ Effective: E% (E/T')"]
    R --> U["Send Last Snapshot with Expired Notice +<br>[ 🔄 Re-connect TEIN ] Button"]
```

---

## 4. Scenario Specifications

### Scenario 1: New / Unlinked User Sends Any DM
- **Entry Point:** `bot/engine.py:handle_incoming_message()`
- **Logic:**
  1. `get_linked_student(sender_id)` returns `None`.
  2. Call `get_user_profile(sender_id)` to get student's real first name.
  3. Dispatch interactive button template with URL button pointing to:
     `https://tein.onrender.com/login?ig_id={sender_id}`.
- **Copy:**
  ```text
  Hey {first_name}! 👋 Welcome to *TEIN Assistant*.

  To view your live college attendance safely, please link your NIET portal below:

  🔐 _Your password is never shared in chat and stays completely private._

  [ 🔐 Connect Portal ]
  ```

---

### Scenario 2: Webview Login & Auto-Linking Handshake
- **Entry Point:** `routes/auth.py:login_page()` & `get_attendance_page()`
- **Logic:**
  1. `GET /login?ig_id=...` sets `session["pending_ig_id"] = ig_id`.
  2. Student enters portal credentials and submits form.
  3. `portal.get_attendance()` verifies credentials against NIET ERP.
  4. On success:
     - `state = build_attendance_state({"subjects": subjects})`
     - Call `link_student()` with encrypted password (if Remember Me checked) or empty string (if unchecked), memory `details_token`, and initial attendance snapshot.
     - Proactively push confirmation DM with `[ 📊 Get Attendance ]` button.
     - Return HTML with auto-close script:
       ```html
       <script>setTimeout(() => { try { window.close(); } catch(e){} }, 1800);</script>
       ```

---

### Scenario 3: Attendance Check (`att`, `attendance`, or button click)
- **Entry Point:** `bot/engine.py:_handle_attendance_request()`

#### Sub-Case 3A: Live Session Active (~150ms Instant Refresh)
- **Condition:** `details_token` is present and `portal.is_portal_session_active(token)` is `True`.
- **Action:** `portal.refresh_portal_attendance(token)` queries ERP via existing HTTP cookies.
- **Output:** Live attendance card with `[ 🌐 Open Website ]` button.

#### Sub-Case 3B: Session Expired + Remember Me ON
- **Condition:** Inactive in memory, but `remember_me == True` and `portal_auth_enc` exists.
- **Action:** Decrypt password with `crypto_utils.decrypt_credential()` and call `portal.get_attendance()`.
- **Output:** New token generated, session saved, fresh attendance card dispatched.

#### Sub-Case 3C: Session Expired + Remember Me OFF
- **Condition:** Inactive in memory, and `remember_me == False`.
- **Action:** Retrieve `student["last_attendance"]` snapshot from `bot_sessions.json`.
- **Output:**
  ```text
  ⚠️ _Note: Your live session has expired (Remember Me is OFF)._
  _Showing your last recorded attendance:_

  📊 *TEIN Attendance*
  ━━━━━━━━━━━━━━━━━━━━
  🏛️ *Portal:* 84.5% (42/50)
  ⏳ *Freeze Classes:* 3
  ⚡ *Effective:* 82.1% (45/53)

  [ 🔄 Re-connect TEIN ] [ 🌐 Open Website ]
  ```
  *(Tapping `[ 🔄 Re-connect TEIN ]` directly reopens the webview with `ig_id` pre-filled).*

---

## 5. File & Function Reference

| Module | Primary Functions | Role |
| :--- | :--- | :--- |
| `bot/engine.py` | `handle_incoming_message()`, `_handle_attendance_request()`, `_resolve_password()` | Inbound command parsing, routing, sub-case session checks, and outbound dispatch. |
| `bot/context.py` | `link_student()`, `get_linked_student()`, `update_student_attendance()`, `update_student_token()`, `unlink_student()` | Persistent JSON store for linked Instagram users. |
| `bot/formatter.py` | `format_home_attendance()` | Generates strict 3-value attendance layout. |
| `bot/meta_client.py` | `send_button_template()`, `send_text_message()`, `get_user_profile()` | Meta Graph API outbound dispatcher (URL buttons, Quick Replies, User Profile). |
| `routes/auth.py` | `login_page()`, `get_attendance_page()` | In-app browser handshake, ERP auth, credentials encryption, and webview auto-close. |
| `crypto_utils.py` | `encrypt_credential()`, `decrypt_credential()` | AES-256 Fernet encryption with safe fallback outside Flask request context. |
| `attendance_state.py`| `build_attendance_state()` | Single source of truth for Portal %, Freeze count, and Effective %. |
| `portal/client.py` | `refresh_portal_attendance()` | Sub-150ms ERP query using live session cookies. |
| `portal/auth.py` | `get_attendance()` | Full ERP login (HTTP fast-path with Playwright fallback). |
| `portal/cache.py` | `is_portal_session_active()`, `_get_portal_session()` | In-memory session and cookie manager. |
| `routes/bot.py` | `webhook()`, `sync_instagram_conversations()` | Webhook endpoint + 8-second background polling worker for Meta Dev mode. |
