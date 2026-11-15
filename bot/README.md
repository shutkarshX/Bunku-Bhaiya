# TEIN WhatsApp Bot Architecture & Guide

This directory contains the modular architecture for the TEIN WhatsApp Bot powered by Meta's Official WhatsApp Cloud API (Graph API v21.0).

---

## 1. Directory & File Structure

```
tein/
├── bot/
│   ├── __init__.py          # Package exports (handle_incoming_message, send_text_message)
│   ├── context.py           # Phone number ↔ Student session mapping & conversation state
│   ├── formatter.py         # WhatsApp markdown formatting, emojis, schedule & attendance layouts
│   ├── meta_client.py       # Outbound Meta Graph API client (messages, buttons, read receipts)
│   ├── engine.py            # Central router, command parsing, and NIET portal integration
│   └── README.md            # This documentation file
├── routes/
│   └── bot.py               # Flask Blueprint (`bot_bp`) handling GET/POST `/webhook`
├── data/
│   └── bot_sessions.json    # Local persistent storage mapping phone numbers to credentials
└── test_bot.py              # Unit tests covering webhook verification, parsing, and commands
```

---

## 2. Component Responsibilities

### `bot/context.py` (Session & State Management)
- **Maps** WhatsApp phone numbers (e.g. `919876543210`) to saved NIET ERP credentials (`username`, `password`, `student_name`).
- **Persists** active sessions to `data/bot_sessions.json`.
- **Manages multi-turn conversation states** (e.g. waiting for target percentage or credentials) so users can interact naturally across multiple messages.
- Helper functions: `get_linked_student()`, `link_student()`, `unlink_student()`, `set_user_state()`, `get_user_state()`, `clear_user_state()`.

### `bot/formatter.py` (WhatsApp Visual Presentation)
- Formats dynamic ERP data into WhatsApp-tailored markdown with bolding (`*text*`), italics (`_text_`), and visual emoji indicators:
  - `format_welcome()`: First-time onboarding & available command list.
  - `format_attendance_summary()`: Overall percentage, present/absent classes, and per-subject breakdown.
  - `format_today_schedule()`: Daily timeline of lectures, timings, and attendance status.
  - `format_safe_leaves()`: Number of classes the student can safely bunk while staying above 75%.
  - `format_target_calculation()`: Required consecutive classes needed to achieve a target percentage.
  - `format_help()`: Command reference manual.

### `bot/meta_client.py` (Meta Cloud API Integration)
- Sends outbound messages directly to WhatsApp via the Meta Graph API (`POST https://graph.facebook.com/v21.0/{PHONE_ID}/messages`).
- **Simulates messaging automatically** if `WHATSAPP_TOKEN` or `WHATSAPP_PHONE_ID` are not yet set, so the entire system can be tested offline without failing.
- Supports plain text messages, quick-reply interactive buttons (up to 3 options), and read receipt markers.

### `bot/engine.py` (Command Dispatcher & Core Logic)
- Parses inbound messages and routes them to appropriate handlers:
  - `LOGIN <user> <pass>`: Verifies credentials live against NIET ERP and links the phone number.
  - `ATTENDANCE` / `ATT`: Fetches live attendance and returns summary.
  - `TODAY` / `SCHEDULE`: Retrieves today's lecture schedule and present/absent markings.
  - `BUNK` / `SAFE`: Runs simulation on maximum safe bunks.
  - `TARGET <percentage>`: Calculates classes needed to reach a target.
  - `LOGOUT`: Unlinks credentials from the phone number.
  - Interactive buttons: Tapping "📊 My Attendance", "📅 Today", or "🛡️ Safe Leaves".

### `routes/bot.py` (Flask Webhook Route)
- **`GET /webhook`**: Handles Meta's verification handshake query params (`hub.mode`, `hub.verify_token`, `hub.challenge`). Returns HTTP 200 with `hub.challenge` when tokens match.
- **`POST /webhook`**: Receives incoming webhook payloads from Meta, parses the sender's phone number and message body, and passes them to `bot.engine.handle_incoming_message()`. Returns HTTP 200 `EVENT_RECEIVED` immediately to satisfy Meta's 3-second acknowledgement window.

---

## 3. Meta Developer Portal Setup Guide

Follow these steps to connect your Meta developer account to the TEIN bot:

### Step 1: Create App in Meta for Developers
1. Go to [developers.facebook.com](https://developers.facebook.com) and log in.
2. Click **My Apps** $\to$ **Create App**.
3. Select **Other** $\to$ click **Next**.
4. Select App Type: **Business** $\to$ click **Next**.
5. Enter **App Name** (e.g. `TEIN Assistant`) and your contact email $\to$ click **Create App**.

### Step 2: Add WhatsApp Product
1. In your app dashboard, scroll down to **Add products to your app**.
2. Find **WhatsApp** and click **Set up**.
3. You will be taken to the **API Setup** page.

### Step 3: Get API Credentials
1. On the **API Setup** page, locate:
   - **Temporary Access Token** (or create a permanent System User token in Business Settings).
   - **Phone Number ID** (a 15-digit number associated with the test phone number).
2. Set these in your `.env` or operating system environment variables:
   ```env
   WHATSAPP_TOKEN=your_meta_access_token_here
   WHATSAPP_PHONE_ID=your_phone_number_id_here
   WHATSAPP_VERIFY_TOKEN=tein_whatsapp_webhook_secret_2026
   ```

### Step 4: Configure Webhook
1. Expose your local Flask server (`http://localhost:5000`) using `ngrok` or `cloudflared`:
   ```bash
   ngrok http 5000
   ```
2. In Meta Developer Console, go to **WhatsApp** $\to$ **Configuration** $\to$ **Webhook**.
3. Click **Edit**:
   - **Callback URL**: `https://<your-ngrok-url>/webhook`
   - **Verify Token**: `tein_whatsapp_webhook_secret_2026` (or your custom value from `WHATSAPP_VERIFY_TOKEN`)
4. Click **Verify and Save**. Meta will send a GET request to `/webhook` and confirm the handshake.
5. Under **Webhook fields**, click **Manage** and subscribe to **`messages`**.

---

## 4. Testing & Verification

Run the test suite to verify the bot logic offline:
```bash
python -m unittest test_bot.py
```
This tests:
1. Meta webhook handshake challenge verification.
2. Webhook verification rejection on invalid token.
3. Inbound message handling when account is not linked.
4. Outbound formatted responses and session linking.
5. Attendance command parsing and calculation execution.
