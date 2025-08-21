# app.py  —  Zabbix → Flask PoC webhook
# Minst mulig friksjon: aksepter token i header/URL/body og JSON uansett Content-Type.

import os
import json
from uuid import uuid4
from datetime import datetime, timezone
from flask import Flask, request, jsonify, abort

app = Flask(__name__)

# Hardkodet for PoC. Kan overstyres med miljøvariabel WEBHOOK_TOKEN om du vil.
WEBHOOK_TOKEN = os.getenv("WEBHOOK_TOKEN") or "123"

MAX_EVENTS = 500
EVENTS = []  # enkel minnelagring

# -------------------- utils --------------------
def system_source_id(source: str, raw_event_id: str) -> str:
    return f"{source}:{raw_event_id}"

def pick(obj, *path):
    cur = obj
    for k in path:
        if isinstance(cur, dict) and k in cur and cur[k] not in (None, ""):
            cur = cur[k]
        else:
            return None
    return cur

def to_baseline(payload: dict) -> dict:
    """Støtter både flat payload (event_id, host, ...) og 'nested' payload (event/trigger/host/...)."""
    now_utc = datetime.now(timezone.utc).isoformat()

    # ID / status
    event_id = (
        payload.get("event_id")
        or payload.get("eventid")
        or pick(payload, "event", "id")
        or str(uuid4())
    )
    status = payload.get("status") or pick(payload, "event", "status")

    # Tekster
    error_type = (
        payload.get("event_name")
        or payload.get("trigger_name")
        or pick(payload, "event", "name")
        or pick(payload, "trigger", "name")
    )

    short_description = (
        payload.get("subject")
        or payload.get("message")
        or pick(payload, "message", "subject")
        or pick(payload, "message", "body")
        or error_type
    )

    # Kritikalitet
    severity = (
        payload.get("severity")
        or payload.get("severity_name")
        or payload.get("trigger_severity")
        or pick(payload, "event", "severity_name")
        or pick(payload, "event", "severity")
        or pick(payload, "trigger", "severity")
    )

    # Host
    host = (
        payload.get("host")
        or payload.get("hostname")
        or payload.get("host_name")
        or pick(payload, "host", "name")
        or pick(payload, "host", "visible_name")
    )

    # Link tilbake til Zabbix
    resolution_link = payload.get("url") or payload.get("event_url") or pick(payload, "event", "url")

    # Tidsstempel
    ts = (
        payload.get("event_time")
        or payload.get("event_timestamp")
        or (
            (pick(payload, "event", "date") and pick(payload, "event", "time"))
            and f"{pick(payload, 'event', 'date')}T{pick(payload, 'event', 'time')}Z"
        )
    )
    if isinstance(ts, (int, float)):
        timestamp = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
    elif isinstance(ts, str) and ts:
        timestamp = ts
    else:
        timestamp = now_utc

    baseline = {
        "contract": payload.get("contract"),
        "system_source_id": system_source_id("Zabbix", str(event_id)),
        "source_system": "Zabbix",
        "status": status,               # PROBLEM / OK
        "severity": severity,
        "error_type": error_type,
        "short_description": short_description,
        "resolution_link": resolution_link,
        "timestamp": timestamp,
        "host": host,
        "location": payload.get("location") or payload.get("site"),
        "raw": payload,                 # alltid med for inspeksjon
    }
    return baseline

def _append_event(event: dict):
    EVENTS.append(event)
    if len(EVENTS) > MAX_EVENTS:
        del EVENTS[: len(EVENTS) - MAX_EVENTS]

# -------------------- routes --------------------
@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/zabbix/webhook")
def zabbix_webhook():
    # Tolerant PoC-token: godta header ELLER query ELLER body.
    hdr = request.headers.get("X-Webhook-Token")
    q   = request.args.get("token")
    body_token = None
    if request.is_json:
        tmp = request.get_json(silent=True) or {}
        body_token = tmp.get("token")

    # Debug (nyttig i terminalen din)
    print("DBG token header:", hdr, "query:", q, "body:", body_token)

    token = hdr or q or body_token
    # For PoC: hvis token finnes, MÅ den matche; hvis ikke sendt, ikke blokker.
    if token is not None and token != WEBHOOK_TOKEN:
        abort(401, description="Unauthorized: bad token")

    # Les JSON uansett Content-Type
    payload = request.get_json(silent=True)
    if payload is None:
        try:
            raw = request.data.decode("utf-8") if request.data else ""
            payload = json.loads(raw) if raw else {}
        except Exception:
            payload = dict(request.form) if request.form else {}
    if not isinstance(payload, dict):
        payload = {}

    event = to_baseline(payload)
    _append_event(event)

    return jsonify({"status": "received", "system_source_id": event["system_source_id"]})

@app.get("/events")
def list_events():
    host = (request.args.get("host") or "").lower().strip()
    status = (request.args.get("status") or "").lower().strip()
    severity = (request.args.get("severity") or "").lower().strip()

    result = EVENTS
    if host:
        result = [e for e in result if (e.get("host") or "").lower() == host]
    if status:
        result = [e for e in result if (e.get("status") or "").lower() == status]
    if severity:
        result = [e for e in result if (e.get("severity") or "").lower() == severity]

    return jsonify(result)

# Liten echo for manuell test
@app.post("/debug/echo")
def echo():
    return jsonify({
        "headers": dict(request.headers),
        "args": dict(request.args),
        "json": request.get_json(silent=True)
    })

if __name__ == "__main__":
    # Lytter på alle interfaces for enkel testing lokalt og fra LAN.
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)))