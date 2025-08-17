from flask import Flask, request, jsonify
import requests
from datetime import datetime
import os
import json
import threading
import time

app = Flask(__name__)


# Load config on startup
def load_config():
    config_path = "Pushover/server/config.json"
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"{config_path} not found. Please create it with pushover_token and pushover_user.")
    with open(config_path, "r") as f:
        try:
            data = json.load(f)
            if not data:
                raise ValueError("config.json is empty. Please add pushover_token and pushover_user.")
            return data
        except json.JSONDecodeError:
            raise ValueError("config.json is not valid JSON. Please fix the file.")

config = load_config()

PUSHOVER_TOKEN = config["pushover_token"]
PUSHOVER_USER = config["pushover_user"]

# Log file path
LOG_FILE = "alerts.log"

def log_event(entry):
    # Make sure we always log exactly one line per event
    if isinstance(entry, dict):
        text = json.dumps(entry, ensure_ascii=False)
    else:
        text = str(entry)

    # Collapse newlines so messages don't break formatting in /log and /log.json
    text = text.replace("\r", "").replace("\n", " ⏎ ")
    
    def _one_line(text: str) -> str:
        """Gjør multiline-tekst til én linje for pen logging."""
        return str(text).replace("\r", "").replace("\n", " ⏎ ")

    def _preview(msg: str, max_len: int = 160) -> str:
        """Kort forhåndsvisning for logging."""
        flat = _one_line(msg)
        return (flat[:max_len] + "…") if len(flat) > max_len else flat


    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    full_entry = f"[{timestamp}] {text}\n"

    print(full_entry.strip())
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(full_entry)



def poll_acknowledgment(receipt_id):
    url = f"https://api.pushover.net/1/receipts/{receipt_id}.json"
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    params = {
        "token": PUSHOVER_TOKEN
    }

    for _ in range(60):  # Poll for up to 5 minutes
        response = requests.get(url, params=params, headers=headers)
        if response.status_code == 200:
            data = response.json()
            if data.get("acknowledged"):
                ack_time = datetime.fromtimestamp(data["acknowledged_at"]).strftime("%Y-%m-%d %H:%M:%S")
                log_event(f"Alert acknowledged at {ack_time} by user {PUSHOVER_USER}")
                return
        time.sleep(10)  # Wait 10 seconds between checks
    log_event(f"Alert not acknowledged after 5 minutes (receipt: {receipt_id})")


def poll_acknowledgment(receipt_id, user_key):
    url = f"https://api.pushover.net/1/receipts/{receipt_id}.json"
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    params = {
        "token": PUSHOVER_TOKEN
    }

    for _ in range(60):  # Up to 10 minutes total (10s x 60)
        response = requests.get(url, params=params, headers=headers)
        if response.status_code == 200:
            data = response.json()
            if data.get("acknowledged"):
                ack_time = datetime.fromtimestamp(data["acknowledged_at"]).strftime("%Y-%m-%d %H:%M:%S")
                log_event(f"Alert acknowledged at {ack_time} by user {user_key} | Receipt: {receipt_id}")
                return
        time.sleep(10)

    log_event(f"Alert not acknowledged after timeout | Receipt: {receipt_id} | User: {user_key}")

def send_pushover_alert(message):
    timestamp = int(time.time())
    pushover_data = {
        "token": PUSHOVER_TOKEN,
        "user": PUSHOVER_USER,
        "message": message,
        "title": "WAKE UP!",
        "priority": 2,
        "retry": 30,
        "expire": 600,
        "sound": "persistent",
        "timestamp": timestamp
    }

    try:
        response = requests.post("https://api.pushover.net/1/messages.json", data=pushover_data)
        response_data = response.json()
        receipt_id = response_data.get("receipt")

        # Always log send attempt
        log_event(f"Alert SENT at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} "
                  f"| To user: {PUSHOVER_USER} | Receipt: {receipt_id or 'N/A'} | Status: {response.status_code}")

        # Start receipt polling if receipt exists
        if receipt_id:
            threading.Thread(
                target=poll_acknowledgment,
                args=(receipt_id, PUSHOVER_USER),
                daemon=True
            ).start()

        return response.status_code, response_data

    except Exception as e:
        log_event(f"Error sending alert: {str(e)}")
        return 500, {"error": str(e)}

@app.route('/trigger', methods=['POST'])
def _preview(msg: str, max_len: int = 160) -> str:
    return (msg.replace("\r", "").replace("\n", " ⏎ ")[:max_len] + "…") if len(msg) > max_len else msg.replace("\r", "").replace("\n", " ⏎ ")

@app.route('/trigger', methods=['POST'])
def trigger_alarm():
    client_ip = request.remote_addr
    payload = request.get_json(silent=True) or {}

    alert_text = payload.get("message", "Critical Alert from ServiceNow [TEST]")

    # Logg en kort/énlinje preview (unngå multiline-støy)
    log_event(f"Triggered by IP: {client_ip} | MessagePreview: {_preview(alert_text)}")

    status_code, pushover_result = send_pushover_alert(alert_text)

    return jsonify({
        "result": "Pushover alert sent",
        "status_code": status_code,
        "pushover_response": pushover_result
    }), status_code


@app.route('/log', methods=['GET'])
def show_log():
    if not os.path.exists(LOG_FILE):
        return "Log file not found.", 404

    with open(LOG_FILE, "r", encoding="utf-8") as f:
        log_content = f.read()

    html_content = f"""
<html>
    <head>
        <title>Alert Log</title>
        <style>
            body {{
                font-family: monospace;
                white-space: pre-wrap;
                background: #111;
                color: #0f0;
                padding: 20px;
                margin: 0;
            }}
            h1 {{
                color: #0ff;
                margin-top: 0;
            }}
        </style>
    </head>
    <body>
        <h1>Alert Log</h1>
{log_content.replace('<', '&lt;').replace('>', '&gt;')}
    </body>
</html>
"""

    return html_content

@app.route('/', methods=['GET'])
def index():
    return """
    <html>
        <head>
            <title>Overview</title>
            <style>
                body { font-family: sans-serif; background-color: #f0f0f0; padding: 2em; }
                h2 { font-size: 2.5em; }
                ul { font-size: 1.5em; }
                li { margin-bottom: 1em; }
                button { font-size: 2em; padding: 0.75em 2em; margin-top: 0.5em; }
                pre, code { font-size: 1.3em; background: #eee; padding: 0.5em; border-radius: 5px; }
            </style>
        </head>
        <body>
            <h2>Test</h2>
            <p style="font-size:1.5em;">Use the following endpoints:</p>
            <ul>
                <li>
                    <a href="/home">/home</a> - GO to /home to test send alert
                    <form method="post" action="/home">
                        <button type="submit">Go to /home</button>
                    </form>
                </li>
                <li>
                    <a href="/dashboard">/dashboard</a> - View real-time alert dashboard
                    <form method="get" action="/dashboard">
                        <button type="submit">Go to /dashboard</button>
                    </form>
                </li>
                <li>
                    <a href="/log">/log</a> - View alert log
                    <form method="get" action="/log">
                        <button type="submit">Go to /log</button>
                    </form>
                </li>
                <li>
                    <a href="/log.json">/log.json</a> - View alert log in JSON format
                </li>
            </ul>
            <p style="font-size:1.3em;">To test /trigger use ([POST]):</p>
            <pre><code>curl -X POST -H "Content-Type: application/json" -d '{"message": "Test alert from /trigger"}' http://CLOUDFLAREURL/trigger</code></pre>
        </body>
    </html>
    """


@app.route('/log.json', methods=['GET'])
def log_json():
    if not os.path.exists(LOG_FILE):
        return jsonify({"error": "Log file not found."}), 404

    log_entries = []
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                log_entries.append(line.strip())

    return jsonify({
        "log_entries": log_entries,
        "count": len(log_entries)
    })

@app.route('/home', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        test_message = "Test alert from /home"
        log_event("test triggered from /home")
        status_code, pushover_result = send_pushover_alert(test_message)
        return f"""
        <html><body style='font-family:sans-serif;'>
        <h2>Test sent!</h2>
        <p>Status Code: {status_code}</p>
        <p>Response: {json.dumps(pushover_result)}</p>
        <p><a href="/home">Back</a></p>
        </body></html>
        """
    else:
        return """
        <html>
            <head><title>Supervisor Test</title></head>
            <body style="font-family:sans-serif; background-color:#f0f0f0; padding:2em;">
                <h2>Send Test Alert</h2>
                <form method="post">
                    <button type="submit" style="font-size:1.5em; padding:0.5em 1em;">Send Test Notification</button>
                </form>
                <p>Test will go to configured Pushover user.</p>
            </body>
        </html>
        """
    
@app.route('/dashboard', methods=['GET'])
def dashboard():
    return """
    <html>
    <head>
        <title> Real-Time Alert Dashboard</title>
        <style>
            body { font-family: sans-serif; background-color: #1e1e1e; color: #e0e0e0; padding: 20px; }
            h1 { color: #00ffff; }
            .entry { border-bottom: 1px solid #333; padding: 10px 0; }
            .acknowledged { color: #0f0; }
            .pending { color: #ff0; }
        </style>
        <script>
            function loadLog() {
                fetch('/log.json')
                    .then(response => response.json())
                    .then(data => {
                        let logDiv = document.getElementById("log");
                        logDiv.innerHTML = "";
                        for (let i = data.log_entries.length - 1; i >= 0; i--) {
                            let entry = document.createElement("div");
                            entry.className = "entry";
                            entry.textContent = data.log_entries[i];
                            logDiv.appendChild(entry);
                        }
                        document.getElementById("count").textContent = data.count;
                    });
            }

            setInterval(loadLog, 5000);
            window.onload = loadLog;
        </script>
    </head>
    <body>
        <h1> Alert Dashboard</h1>
        <p>Total Logged Events: <span id="count">?</span></p>
        <div id="log"></div>
    </body>
    </html>
    """

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy"}), 200


if __name__ == "__main__":
    log_event("Flask Pushover Alert Server started")
    try:
        app.run(host='0.0.0.0', port=5001)
    finally:
        log_event("Flask Pushover Alert Server shut down")
