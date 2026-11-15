"""
bot/meta_client.py — WhatsApp Cloud API & Meta Graph API Client.

Sends outbound text messages, interactive quick-reply buttons, and marks
messages as read using the official Meta WhatsApp Cloud API.
"""

import os
import json
import logging
from typing import List, Dict, Any, Optional
import requests

logger = logging.getLogger("tein.bot.meta")

# Environment variables configured via .env or Meta App Dashboard
META_GRAPH_VERSION = os.environ.get("META_GRAPH_VERSION", "v21.0")
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_ID = os.environ.get("WHATSAPP_PHONE_ID", "")
INSTAGRAM_TOKEN = os.environ.get("INSTAGRAM_TOKEN", "")
INSTAGRAM_ACCOUNT_ID = os.environ.get("INSTAGRAM_ACCOUNT_ID", "")
WHATSAPP_VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN", os.environ.get("META_VERIFY_TOKEN", "tein_whatsapp_webhook_secret_2026"))


def _get_api_url() -> str:
    instagram_token = os.environ.get("INSTAGRAM_TOKEN", INSTAGRAM_TOKEN)
    version = os.environ.get("META_GRAPH_VERSION", META_GRAPH_VERSION)
    if instagram_token:
        # Instagram Graph API sends via /{account_id}/messages
        account_id = os.environ.get("INSTAGRAM_ACCOUNT_ID", INSTAGRAM_ACCOUNT_ID).strip() or "me"
        return f"https://graph.facebook.com/{version}/{account_id}/messages"
    phone_id = os.environ.get("WHATSAPP_PHONE_ID", WHATSAPP_PHONE_ID)
    return f"https://graph.facebook.com/{version}/{phone_id}/messages"


def _get_headers() -> Dict[str, str]:
    token = os.environ.get("INSTAGRAM_TOKEN", INSTAGRAM_TOKEN) or os.environ.get("WHATSAPP_TOKEN", WHATSAPP_TOKEN)
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


def get_user_profile(user_id: str) -> Dict[str, str]:
    """Fetch user's first name / username from Meta Graph API."""
    token = os.environ.get("INSTAGRAM_TOKEN", INSTAGRAM_TOKEN)
    if not token or not user_id:
        return {}
    version = os.environ.get("META_GRAPH_VERSION", META_GRAPH_VERSION)
    url = f"https://graph.facebook.com/{version}/{user_id}"
    try:
        res = requests.get(url, params={"access_token": token, "fields": "first_name,name,username"}, timeout=5)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        logger.debug("Could not fetch user profile for %s: %s", user_id, e)
    return {}


def send_button_template(to: str, text: str, buttons: List[Dict[str, str]]) -> bool:
    """
    Send an interactive button template or quick replies to a recipient.
    Supports Instagram URL buttons and Quick Reply buttons.
    """
    ig_token = os.environ.get("INSTAGRAM_TOKEN", INSTAGRAM_TOKEN)
    if not ig_token:
        return send_interactive_buttons(to, text, buttons)

    url_buttons = [b for b in buttons if b.get("url")]
    if url_buttons:
        formatted_btns = []
        for b in buttons[:3]:
            if b.get("url"):
                formatted_btns.append({
                    "type": "web_url",
                    "url": b["url"],
                    "title": b["title"][:20],
                })
            else:
                formatted_btns.append({
                    "type": "postback",
                    "title": b["title"][:20],
                    "payload": b.get("id") or b.get("payload") or b["title"],
                })
        payload = {
            "recipient": {"id": to},
            "message": {
                "attachment": {
                    "type": "template",
                    "payload": {
                        "template_type": "button",
                        "text": text,
                        "buttons": formatted_btns,
                    }
                }
            }
        }
    else:
        quick_replies = []
        for b in buttons[:10]:
            quick_replies.append({
                "content_type": "text",
                "title": b["title"][:20],
                "payload": b.get("id") or b.get("payload") or b["title"],
            })
        payload = {
            "recipient": {"id": to},
            "message": {
                "text": text,
                "quick_replies": quick_replies,
            }
        }

    try:
        url = _get_api_url()
        res = requests.post(url, headers=_get_headers(), json=payload, timeout=10)
        print(f"[BOT BUTTON OUTBOUND] Sent to {to}: status={res.status_code}, response={res.text}", flush=True)
        if res.status_code in (200, 201):
            return True
        else:
            logger.warning("Button template returned %s; falling back to text: %s", res.status_code, res.text)
            link_extra = "\n\n" + "\n".join(f"{b['title']}: {b['url']}" for b in buttons if b.get("url")) if url_buttons else ""
            return send_text_message(to, text + link_extra)
    except Exception as e:
        logger.error("Exception sending button template to %s: %s", to, e)
        return send_text_message(to, text)


def send_text_message(to: str, text: str) -> bool:
    """Send a plain text message to a recipient (WhatsApp phone number or Instagram user ID)."""
    ig_token = os.environ.get("INSTAGRAM_TOKEN", INSTAGRAM_TOKEN)
    wa_token = os.environ.get("WHATSAPP_TOKEN", WHATSAPP_TOKEN)
    phone_id = os.environ.get("WHATSAPP_PHONE_ID", WHATSAPP_PHONE_ID)

    if not ig_token and (not wa_token or not phone_id):
        logger.warning("Meta API credentials missing (INSTAGRAM_TOKEN or WHATSAPP_TOKEN). Outbound text simulated.")
        print(f"\n[BOT SIMULATION -> {to}]:\n{text}\n")
        return True

    # If Instagram token is configured, use Instagram Messenger API format
    if ig_token:
        payload = {
            "recipient": {"id": to},
            "message": {"text": text},
        }
    else:
        # WhatsApp Cloud API format
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {
                "preview_url": False,
                "body": text,
            },
        }

    try:
        url = _get_api_url()
        response = requests.post(url, headers=_get_headers(), json=payload, timeout=10)
        print(f"[BOT OUTBOUND] Sent to {to} via {url}: status={response.status_code}, response={response.text}", flush=True)
        if response.status_code in (200, 201):
            logger.info("Successfully sent message to %s", to)
            return True
        else:
            logger.error("Failed to send Meta message: %s - %s", response.status_code, response.text)
            return False
    except Exception as e:
        print(f"[BOT OUTBOUND EXCEPTION] {e}", flush=True)
        logger.error("Exception sending Meta message to %s: %s", to, e)
        return False


def send_interactive_buttons(to: str, body_text: str, buttons: List[Dict[str, str]]) -> bool:
    """
    Send an interactive button message (up to 3 buttons) to a recipient.
    buttons format: [{"id": "btn_att", "title": "📊 Attendance"}, ...]
    """
    token = os.environ.get("WHATSAPP_TOKEN", WHATSAPP_TOKEN)
    phone_id = os.environ.get("WHATSAPP_PHONE_ID", WHATSAPP_PHONE_ID)

    if not token or not phone_id:
        button_labels = " | ".join(f"[{b['title']}]" for b in buttons)
        print(f"\n[BOT SIMULATION -> {to}]:\n{body_text}\nButtons: {button_labels}\n")
        return True

    formatted_buttons = []
    for btn in buttons[:3]:  # WhatsApp supports max 3 quick-reply buttons
        formatted_buttons.append({
            "type": "reply",
            "reply": {
                "id": btn["id"],
                "title": btn["title"][:20],  # Max 20 chars
            }
        })

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": body_text},
            "action": {
                "buttons": formatted_buttons
            }
        }
    }

    try:
        response = requests.post(_get_api_url(), headers=_get_headers(), json=payload, timeout=10)
        if response.status_code in (200, 201):
            return True
        else:
            logger.warning("Buttons API returned %s; falling back to text: %s", response.status_code, response.text)
            # Fallback to plain text if buttons fail
            return send_text_message(to, body_text)
    except Exception as e:
        logger.error("Exception sending WhatsApp interactive buttons: %s", e)
        return send_text_message(to, body_text)


def mark_as_read(message_id: str):
    """Mark an incoming WhatsApp message as read (blue ticks)."""
    token = os.environ.get("WHATSAPP_TOKEN", WHATSAPP_TOKEN)
    phone_id = os.environ.get("WHATSAPP_PHONE_ID", WHATSAPP_PHONE_ID)
    if not token or not phone_id:
        return

    payload = {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": message_id,
    }

    try:
        requests.post(_get_api_url(), headers=_get_headers(), json=payload, timeout=5)
    except Exception:
        pass
