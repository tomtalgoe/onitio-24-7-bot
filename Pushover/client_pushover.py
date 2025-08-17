# Dette hadde vært håndteringen av events fra api filtrert og hva som inneholder i pushover meldingene.
# Dette er hva som blir sendt med alertsene.
import requests
import sys

API_URL = "http://localhost:5001/trigger"   # endre til din server hvis ikke lokalt

alerts = {
    "cpu": """CRITICAL | srv-app-01 | CPU høy
Kunde: Kunde-ACME-Prod
CI: srv-app-01 (DC-Oslo)
Problem: CPU > 95% i 10 min
Nå: 97.8% | Top: w3wp.exe, sqlservr.exe
""",

    "disk": """HIGH | srv-db-02 | Disk C: 92.4%
Kunde: Kunde-Beta-Test
CI: srv-db-02 (DC-Trondheim)
Problem: Disk C: > 90% brukt
Status: 92.4% (12.6 GB ledig)
""",

    "node": """CRITICAL | sw-core-01 | Node DOWN
Kunde: Kunde-Gamma
Enhet: sw-core-01 (DC-Oslo)
Problem: Node down (100% packet loss)
Sist oppe: 18:55 UTC
"""
}

def send_alert(message: str):
    payload = {"message": message}
    try:
        r = requests.post(API_URL, json=payload, timeout=10)
        print("Status:", r.status_code)
        print("Response:", r.json())
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in alerts:
        print("Bruk: python client.py [cpu|disk|node]")
        sys.exit(1)

    alert_type = sys.argv[1]
    print(f"Sender {alert_type.upper()} alert...")
    send_alert(alerts[alert_type])
