"""Minimal Telegram Bot API client (no extra packages needed)."""
import json
import os
import urllib.parse
import urllib.request
import uuid

API = os.environ.get("TELEGRAM_API", "https://api.telegram.org")


def _call(token, method, fields, document=None):
    url = f"{API}/bot{token}/{method}"
    if document:
        boundary = uuid.uuid4().hex
        parts = []
        for key, value in fields.items():
            parts.append(
                f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
            )
        filename, content = document
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{filename}"\r\n'
            f"Content-Type: application/pdf\r\n\r\n".encode() + content + b"\r\n"
        )
        parts.append(f"--{boundary}--\r\n".encode())
        data = b"".join(parts)
        content_type = f"multipart/form-data; boundary={boundary}"
    else:
        data = urllib.parse.urlencode(fields).encode()
        content_type = "application/x-www-form-urlencoded"
    request = urllib.request.Request(url, data=data, headers={"Content-Type": content_type})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode())
    if not result.get("ok"):
        raise RuntimeError(result.get("description", "Telegram error"))
    return result["result"]


def send_message(token, chat_id, text):
    return _call(token, "sendMessage", {"chat_id": chat_id, "text": text})


def send_document(token, chat_id, filename, content, caption=""):
    return _call(token, "sendDocument", {"chat_id": chat_id, "caption": caption}, document=(filename, content))


def get_updates(token):
    return _call(token, "getUpdates", {})
