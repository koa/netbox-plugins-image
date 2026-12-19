"""Smoke-Test des Images, ohne Datenbank.

`manage.py check` braucht seit Django 6.1 eine laufende PostgreSQL: Ohne `--database` prüft
Django die Modelle gegen alle Datenbanken, und das `GeneratedField` von netbox-notices fragt
dafür die Version des Servers ab. Dieser Test führt dieselben Checks mit `databases=[]` aus:
alles, was Django und die Plugins statisch prüfen, aber nichts, was eine Verbindung braucht
(die Checks mit dem Tag `database` laufen dann nicht). Migrationen und Verhalten gegen eine
echte Datenbank prüft er nicht.

Zusätzlich muss jedes Plugin aus PLUGINS wirklich geladen sein, und PLUGINS darf nicht leer
sein: Sonst bliebe der Test grün, obwohl er kein Plugin prüft.

Aufruf im Image: /opt/netbox/venv/bin/python smoke_test.py
"""

import os
import sys

sys.path.insert(0, os.environ.get("NETBOX_DIR", "/opt/netbox/netbox"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "netbox.settings")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.core import checks  # noqa: E402
from netbox.registry import registry  # noqa: E402

failed = False

configured = list(settings.PLUGINS)
loaded = list(registry["plugins"]["installed"])
print(f"Plugins konfiguriert: {configured}")
print(f"Plugins geladen:      {loaded}")
if not configured:
    print("FEHLER: PLUGINS ist leer, der Test prüft so nichts", file=sys.stderr)
    failed = True
missing = [name for name in configured if name not in loaded]
if missing:
    print(f"FEHLER: nicht geladen: {missing}", file=sys.stderr)
    failed = True

# databases=[]: keine Datenbank-Checks und keine Verbindung (None hiesse: alle Datenbanken)
messages = checks.run_checks(databases=[])
for message in messages:
    print(message)
errors = [m for m in messages if m.level >= checks.ERROR]
print(f"Django-Checks: {len(messages)} Meldungen, davon {len(errors)} Fehler")
if errors:
    failed = True

sys.exit(1 if failed else 0)
