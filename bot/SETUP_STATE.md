# TEIN Instagram Bot Setup State & Architecture

This document records the exact configuration, account roles, and token mapping for the TEIN Instagram Assistant.

---

## 1. The Two-Account Architecture

To test and run the bot in Meta Developer mode, there are two distinct accounts:

| Role | Account Type | Purpose | Token Needed on Render? |
| :--- | :--- | :--- | :--- |
| **Bot Account** | Dedicated Instagram Professional Account + Linked Facebook Page | The identity that automatically replies to students with attendance & timetables. | **YES (`INSTAGRAM_TOKEN`)** |
| **Tester Account** | Personal Instagram Account (with "Instagram Tester" role accepted) | The student/human testing the bot during Development Mode. | **NO** (Token not needed on Render) |

---

## 2. Why Only the Bot Token Goes to Render

- **Render is the server acting on behalf of the Bot.**
- When Render sends an outbound reply message back to Instagram, it signs the Meta Graph API request using the **Bot Account's Token**.
- The personal tester account does **not** send messages via API — it sends messages manually through the normal Instagram app UI like any real student.
- Therefore, **Render ONLY needs the Bot Account Token as `INSTAGRAM_TOKEN`**.

---

## 3. Data & Message Flow

```
1. Personal Instagram Account
   (Sends DM: "att" or "hello")
        │
        ▼
2. Meta Platform (Graph API v21.0 Webhooks)
   (Forwards event to https://tein.onrender.com/webhook)
        │
        ▼
3. Render Backend (routes/bot.py & bot/engine.py)
   (Processes attendance from NIET ERP portal)
        │
        ▼
4. Meta Graph API Outbound (/v21.0/me/messages)
   (Render calls Meta using the BOT ACCOUNT TOKEN: INSTAGRAM_TOKEN)
        │
        ▼
5. Personal Instagram Account receives reply in DMs!
```

---

## 4. Current Configuration Checklist

- [x] Dedicated Bot Instagram Professional/Creator account created.
- [x] Facebook Page & Meta Developer App connected (App ID: `2219568758955651`).
- [x] Webhook Callback URL verified: `https://tein.onrender.com/webhook`.
- [x] Webhook field `messages` subscribed.
- [x] Personal Instagram account added as "Instagram Tester" and accepted via Instagram settings.
- [x] Bot Account Token generated and set on Render as `INSTAGRAM_TOKEN`.
