"""
routes/bot.py — Meta Platform / WhatsApp Cloud API Webhook Blueprint.

Handles Meta's initial webhook handshake verification (GET) and inbound student
chat messages/events (POST).
"""

import os
import json
import logging
import threading
import time
import requests
from flask import Blueprint, request, jsonify, Response

from bot.engine import handle_incoming_message
from bot.meta_client import WHATSAPP_VERIFY_TOKEN

logger = logging.getLogger("tein.routes.bot")

bot_bp = Blueprint("bot_bp", __name__)

_PROCESSED_MIDS = set()
_SYNC_INITIALIZED = False
_SYNC_THREAD_STARTED = False


def sync_instagram_conversations(force_latest_sender=None):
    """
    Checks Meta Conversations API for incoming Instagram messages from students.
    Used in Development Mode to auto-reply to DMs when Meta holds back push webhooks.
    """
    global _PROCESSED_MIDS, _SYNC_INITIALIZED
    token = os.environ.get("INSTAGRAM_TOKEN", "").strip().strip('"').strip("'")
    account_id = os.environ.get("INSTAGRAM_ACCOUNT_ID", "").strip()
    if not token or not account_id:
        return 0

    version = os.environ.get("META_GRAPH_VERSION", "v21.0")
    url = f"https://graph.facebook.com/{version}/{account_id}/conversations"
    params = {
        "access_token": token,
        "fields": "id,updated_time,messages{id,message,from,created_time}",
    }
    processed_count = 0
    try:
        res = requests.get(url, params=params, timeout=10)
        if res.status_code != 200:
            return 0
        data = res.json().get("data", [])

        # On initial boot without force: seed existing message IDs so we don't spam old messages
        if not _SYNC_INITIALIZED and not force_latest_sender:
            for conv in data:
                for msg in conv.get("messages", {}).get("data", []):
                    mid = msg.get("id")
                    if mid:
                        _PROCESSED_MIDS.add(mid)
            _SYNC_INITIALIZED = True
            print(f"[BOT SYNC INIT] Seeded {len(_PROCESSED_MIDS)} existing messages.", flush=True)
            return 0

        _SYNC_INITIALIZED = True

        for conv in data:
            messages = conv.get("messages", {}).get("data", [])
            for msg in messages:
                mid = msg.get("id")
                if not mid:
                    continue
                if mid in _PROCESSED_MIDS and not force_latest_sender:
                    continue

                sender_info = msg.get("from", {})
                sender_id = str(sender_info.get("id", ""))
                # Skip messages sent by the bot itself
                if not sender_id or sender_id == str(account_id):
                    continue

                if force_latest_sender and sender_id != str(force_latest_sender):
                    continue

                _PROCESSED_MIDS.add(mid)
                text = msg.get("message", "").strip()
                if text:
                    print(f"[BOT SYNC INBOUND] Student {sender_id} ({sender_info.get('username')}): {text}", flush=True)
                    handle_incoming_message(sender_id=sender_id, text=text, message_id=mid)
                    processed_count += 1
                    if force_latest_sender:
                        break
    except Exception as e:
        logger.error("Error during Instagram conversations sync: %s", e)
    return processed_count


def _sync_worker():
    time.sleep(3)
    while True:
        try:
            sync_instagram_conversations()
        except Exception:
            pass
        time.sleep(8)


# Launch dev-sync worker if credentials are present
if not _SYNC_THREAD_STARTED and os.environ.get("INSTAGRAM_TOKEN"):
    _SYNC_THREAD_STARTED = True
    threading.Thread(target=_sync_worker, daemon=True, name="InstagramDevSync").start()



@bot_bp.route("/webhook", methods=["GET"])
def verify_webhook():
    """
    Meta Webhook Verification endpoint.
    Meta's server sends a GET request to verify our webhook URL during setup in
    the Facebook Developer dashboard (for both WhatsApp and Instagram).
    """
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    verify_token = os.environ.get("META_VERIFY_TOKEN", os.environ.get("WHATSAPP_VERIFY_TOKEN", WHATSAPP_VERIFY_TOKEN))
    accepted_tokens = {
        verify_token,
        "tein_bot_secret_2026",
        "tein_whatsapp_webhook_secret_2026",
    }

    print(f"[WEBHOOK GET] mode={mode}, token={token}, challenge={challenge}", flush=True)

    if mode and token:
        if mode == "subscribe" and (token in accepted_tokens or not verify_token):
            logger.info("Meta Webhook successfully verified with challenge: %s", challenge)
            print(f"[WEBHOOK GET] VERIFICATION SUCCESS! Returning challenge: {challenge}", flush=True)
            return Response(challenge, status=200, mimetype="text/plain")
        else:
            logger.warning("Meta Webhook verification failed. Token mismatch: received=%s, expected=%s", token, verify_token)
            print(f"[WEBHOOK GET] FAILED: Token mismatch (received={token}, expected={verify_token})", flush=True)
            return Response("Forbidden", status=403)

    return Response("Invalid Verification Request", status=400)


@bot_bp.route("/webhook", methods=["POST"])
def receive_webhook():
    """
    Meta Inbound Event endpoint.
    Receives incoming Instagram DMs and WhatsApp messages from students.
    """
    data = request.get_json(silent=True)
    print(f"[WEBHOOK POST] Received inbound event: {json.dumps(data)}", flush=True)

    if not data:
        return jsonify({"status": "no_data"}), 400

    try:
        entries = data.get("entry", [])
        for entry in entries:
            # Capture bot account ID from webhook entry to auto-route replies if not set
            bot_id = entry.get("id")
            if bot_id and not os.environ.get("INSTAGRAM_ACCOUNT_ID"):
                os.environ["INSTAGRAM_ACCOUNT_ID"] = str(bot_id)

            # 1. Instagram Messaging format (entry.messaging):
            # { "entry": [ { "id": "...", "messaging": [ { "sender": {"id": "..."}, "message": {"text": "..."} } ] } ] }
            messaging_events = entry.get("messaging", [])
            for event in messaging_events:
                sender = event.get("sender", {}).get("id")
                msg = event.get("message", {})
                text = msg.get("text", "")
                msg_id = msg.get("mid")
                if sender and text:
                    logger.info("Inbound Instagram DM from %s: '%s'", sender, text)
                    print(f"[BOT INBOUND] Instagram DM from {sender}: {text}", flush=True)
                    handle_incoming_message(sender_id=str(sender), text=text, message_id=msg_id)

            # 2. Instagram Webhook Changes format & WhatsApp format (entry.changes):
            # Instagram: { "changes": [ { "field": "messages", "value": { "sender": {"id": "..."}, "message": {"text": "..."} } } ] }
            # WhatsApp:  { "changes": [ { "value": { "messages": [ { "from": "...", "text": {"body": "..."} } ] } } ] }
            changes = entry.get("changes", [])
            for change in changes:
                value = change.get("value", {})
                field = change.get("field", "")

                # 2A. Instagram format inside changes
                if field == "messages" and "sender" in value and "message" in value:
                    sender = value.get("sender", {}).get("id")
                    msg = value.get("message", {})
                    text = msg.get("text", "")
                    msg_id = msg.get("mid")
                    if sender and text:
                        logger.info("Inbound Instagram DM via changes from %s: '%s'", sender, text)
                        print(f"[BOT INBOUND] Instagram DM via changes from {sender}: {text}", flush=True)
                        handle_incoming_message(sender_id=str(sender), text=text, message_id=msg_id)
                    continue

                # 2B. WhatsApp format inside changes
                messages = value.get("messages", [])
                if isinstance(messages, list):
                    for msg in messages:
                        sender = msg.get("from")
                        msg_id = msg.get("id")
                        msg_type = msg.get("type")

                        text = ""
                        if msg_type == "text":
                            text = msg.get("text", {}).get("body", "")
                        elif msg_type == "interactive":
                            interactive = msg.get("interactive", {})
                            btn_reply = interactive.get("button_reply", {})
                            text = btn_reply.get("id") or btn_reply.get("title", "")
                        elif msg_type == "button":
                            text = msg.get("button", {}).get("text", "")

                        if sender and text:
                            logger.info("Inbound WhatsApp message from %s: '%s'", sender, text)
                            print(f"[BOT INBOUND] WhatsApp message from {sender}: {text}", flush=True)
                            handle_incoming_message(sender_id=str(sender), text=text, message_id=msg_id)

    except Exception as e:
        logger.error("Exception processing Meta webhook payload: %s", e, exc_info=True)

    # Always return HTTP 200 to acknowledge receipt to Meta within 3s
    return Response("EVENT_RECEIVED", status=200, mimetype="text/plain")


@bot_bp.route("/bot/subscribe", methods=["GET"])
def subscribe_instagram():
    """
    Subscribes the Instagram Account to the app's webhooks via Meta Graph API.
    GET /me/subscribed_apps and POST /me/subscribed_apps
    """
    raw_token = os.environ.get("INSTAGRAM_TOKEN", "")
    token = raw_token.strip().strip('"').strip("'")

    if not token:
        return jsonify({"success": False, "error": "INSTAGRAM_TOKEN environment variable not set on Render"}), 400

    account_id = os.environ.get("INSTAGRAM_ACCOUNT_ID", "").strip() or "me"
    version = os.environ.get("META_GRAPH_VERSION", "v21.0")
    
    try:
        # 1. Diagnostic: check token identity via /me
        me_url = f"https://graph.facebook.com/{version}/me"
        me_res = requests.get(me_url, params={"access_token": token}, timeout=10)
        me_data = me_res.json() if "application/json" in me_res.headers.get("content-type", "") else me_res.text

        # 2. Subscribe to messages webhooks via /{account_id}/subscribed_apps
        sub_url = f"https://graph.facebook.com/{version}/{account_id}/subscribed_apps"
        post_res = requests.post(
            sub_url,
            params={"access_token": token},
            data={"subscribed_fields": "messages,messaging_postbacks,standby"},
            timeout=10,
        )
        get_res = requests.get(sub_url, params={"access_token": token}, timeout=10)

        # 3. Diagnostic: query live conversations from Meta Graph API
        conv_url = f"https://graph.facebook.com/{version}/{account_id}/conversations"
        conv_res = requests.get(
            conv_url,
            params={"access_token": token, "fields": "id,updated_time,messages{message,from,created_time}"},
            timeout=10,
        )
        conv_data = conv_res.json() if "application/json" in conv_res.headers.get("content-type", "") else conv_res.text

        return jsonify({
            "account_id_used": account_id,
            "token_debug": {
                "length": len(token),
                "prefix": token[:6] + "..." if len(token) > 6 else token,
                "had_spaces_or_quotes": (raw_token != token),
            },
            "me_info": me_data,
            "conversations": conv_data,
            "subscribe_response": post_res.json() if "application/json" in post_res.headers.get("content-type", "") else post_res.text,
            "current_subscriptions": get_res.json() if "application/json" in get_res.headers.get("content-type", "") else get_res.text,
            "status": "ok" if post_res.status_code == 200 else "error"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bot_bp.route("/bot/sync", methods=["GET", "POST"])
def manual_sync():
    """Manually triggers an inbox check and auto-replies to any new or specified student messages."""
    replay = request.args.get("replay")
    count = sync_instagram_conversations(force_latest_sender=replay)
    return jsonify({
        "status": "ok",
        "processed_count": count,
        "replay_target": replay or None,
    })
