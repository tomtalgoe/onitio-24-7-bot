# Pushover AlarmServiceNow

Dette prosjektet er en prototype for å teste Pushover-integrasjon. Hovedmålet er å evaluere om Pushover er egnet for varsling, med fokus på "Do Not Disturb"-funksjonalitet og avansert logging av sendte og mottatte alarmer.

## Innhold

- `api.py`: Håndterer kommunikasjon med Pushover API for sending og mottak av varsler.
- `logs/`: Inneholder loggfiler for alle sendte og mottatte alarmer, inkludert detaljer for feilsøking og analyse.

## Funksjoner

- **Do Not Disturb**: Støtte for å unngå varsler i definerte tidsrom. - Dette kan du konfigurere akkrurat som du vil men for å skru av override på dnd må dette skje på enheten.
- **Avansert logging**: Alle hendelser logges for sporbarhet og evaluering.
- **Send/Receive Alerts**: Prototypisk støtte for å sende og motta varsler via Pushover.

## Bruk

Dette er kun en proof-of-concept for å vurdere Pushover som varslingsløsning. Ingen produksjonsklar kode. Bruk gjenre som utgangspunkt.

## Config.json

'''json
{
  "log_file": "alerts.log",
  "log_level": "DEBUG",
  "log_format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
  "pushover_token": "xxxxxxxxxxxxxxxxxxxxxxxxx",
  "pushover_user": "xxxxxxxxxxxxxxxxxxxxxxxxxxx"
}
'''

## Kontakt

For spørsmål, kontakt tom.talgo@onitio.com
