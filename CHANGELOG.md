# Änderungen / Changelog

## 1.0.4

- Fehler behoben: Ein Update hat die vorhandene Konfiguration mit veralteten, in debconf gespeicherten Werten überschrieben (z. B. falscher SMTP-Benutzer oder falsches Passwort). Jetzt werden vor jedem Update und bei `dpkg-reconfigure` die Werte aus der installierten Konfigurationsdatei übernommen. Die Datei auf dem Server gilt damit immer; `dpkg-reconfigure` zeigt die aktuellen Werte als Vorschlag. Passwörter werden nicht in debconf gespeichert; ein leeres Passwortfeld behält das vorhandene.

## 1.0.3

- Sicherheitsfix: Die ZIP-Datei war während des Versands für alle Benutzer lesbar; sie wird jetzt nur für root lesbar angelegt (`mkstemp`, `UMask=0077`, `PrivateTmp`).
- Optionale GPG-Verschlüsselung des Backups.
- Größenlimit für den Anhang (Standard 20 MB, einstellbar).
- Fehlende Pfade werden übersprungen und in der Mail genannt, statt das ganze Backup abzubrechen.
- Die mitgelieferte Pfadliste ist leer (vorher Pfade von Keygen-Mail, deren Konfiguration Passwörter enthält). **Bei einem Update die eigenen Pfade prüfen und gegebenenfalls neu eintragen.**
- STARTTLS prüft das Serverzertifikat.
- Einrichtungsfragen zweisprachig; Paketbeschreibung ergänzt.
- Build setzt Dateirechte selbst (Upload über die GitHub-Weboberfläche verliert Ausführungsrechte).

## 1.0.2

- Erste veröffentlichte Fassung.
