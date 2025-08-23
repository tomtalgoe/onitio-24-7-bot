# Zabbix → Flask Webhook PoC

Dette er en enkel **Proof of Concept (PoC)** som demonstrerer hvordan Zabbix-varsler kan sendes direkte til en **Flask-app via webhook**, i stedet for via e-post.  
Hensikten er å etablere en API-basert alertflyt som kan integreres med ServiceNow eller andre systemer.  

## Funksjoner
- Tar imot Zabbix-varsler på `/zabbix/webhook` som JSON (tåler både flat og nested struktur).  
- Støtter token-autentisering via:
  - HTTP-header `X-Webhook-Token`
  - Query-param `?token=...`
  - JSON-body `{ "token": "..." }`
- Lagrer de siste **500 hendelser** i minne (`/events`).  
- Returnerer en normalisert *baseline*-struktur med felter som:
  - `system_source_id` (unik ID basert på Zabbix + event ID)
  - `status` (OK / PROBLEM)
  - `severity` (Info / Warning / High / Critical …)
  - `error_type` (f.eks. CPU > 90%)
  - `short_description` (fra melding/subject)
  - `resolution_link` (lenke tilbake til Zabbix-event)
  - `timestamp` (ISO8601 / UTC)  
- Enkel `/health`-sjekk for status.  
- `/debug/echo` for feilsøking (viser headers, args, JSON).  

## Installasjon og kjøring
1. Klon repo eller last ned koden.  
2. Installer avhengigheter:
   ```bash
   pip install flask
   ```
3. Start appen:
   ```bash
   python app.py
   ```
   Appen lytter på `0.0.0.0:8080` (kan overstyres med miljøvariabel `PORT`).

### Miljøvariabler
- `WEBHOOK_TOKEN` – overstyrer default token (`123`).
- `PORT` – portnummer (default `8080`).

## Bruk

### 1. Helse-sjekk
```bash
curl http://127.0.0.1:8080/health
# {"status":"ok"}
```

### 2. Send inn en test-event (fra `output.txt`)
```bash
curl -s -H 'Content-Type: application/json' -H 'X-Webhook-Token: 123' \
  -d '{
  "event": {
    "id": "10001",
    "status": "OK",
    "name": "CPU > 90%",
    "severity": "High",
    "severity_name": "High",
    "date": "2025-08-21",
    "time": "23:55:00",
    "url": "http://zabbix.local/zabbix.php?action=problem.view&eventid=10001",
    "recovery_date": "2025-08-21",
    "recovery_time": "23:55:00"
  },
  "trigger": {
    "id": "3001",
    "name": "CPU load high",
    "severity": "High",
    "status": "OK"
  },
  "host": { "name": "TestHost", "ip": "10.0.0.10", "dns": "testhost.local" },
  "message": { "subject": "RESOLVED: CPU load high on TestHost", "body": "Back to normal" }
}' http://127.0.0.1:8080/zabbix/webhook
```

Respons:
```json
{"status":"received","system_source_id":"Zabbix:10001"}
```

### 3. Hent lagrede events
```bash
curl http://127.0.0.1:8080/events | jq .
```

Eksempel:
```json
[
  {
    "system_source_id": "Zabbix:10001",
    "status": "OK",
    "severity": "High",
    "error_type": "CPU > 90%",
    "short_description": {
      "subject": "RESOLVED: CPU load high on TestHost",
      "body": "Back to normal"
    },
    "resolution_link": "http://zabbix.local/zabbix.php?action=problem.view&eventid=10001",
    "timestamp": "2025-08-21T23:55:00Z",
    "host": {
      "name": "TestHost",
      "ip": "10.0.0.10",
      "dns": "testhost.local"
    },
    "source_system": "Zabbix",
    "raw": {...}
  }
]
```

## Videre arbeid
- Integrere `/events`-output direkte mot ServiceNow API (f.eks. via Scripted REST API).  
- Implementere persistens (f.eks. SQLite/Postgres) i stedet for minne.  
- Legge på logging, retries og mer robust autentisering (OAuth2).  
- Standardisere baseline på tvers av flere overvåkningsverktøy.  
