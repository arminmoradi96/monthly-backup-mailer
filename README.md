# Monthly Backup Mailer

Konfigurierbare Dateien und Verzeichnisse monatlich als ZIP per SMTP versenden.

**Version:** 1.0.3  
**System:** Debian 13 (trixie), Python 3, systemd, debconf  
**Status:** Quellcode aus dem zuletzt getesteten Debian-Paket rekonstruiert; auf GitHub veröffentlicht, nicht live getestet.

## Funktionen

- Python 3 und SMTP-Versand mit optionalem STARTTLS
- `Date`- und `Message-ID`-Header sowie konfigurierbarer Absendername
- Automatisierung über `monthly-backup.timer` und `monthly-backup.service`
- Konfiguration über Debian debconf (`dpkg-reconfigure monthly-backup-mailer`)

## Download und Installation

Fertiges Paket: [monthly-backup-mailer_1.0.3_all.deb](https://github.com/arminmoradi96/monthly-backup-mailer/releases/download/v1.0.3/monthly-backup-mailer_1.0.3_all.deb) aus dem [Release v1.0.3](https://github.com/arminmoradi96/monthly-backup-mailer/releases/tag/v1.0.3). Alle Versionen: [Releases](https://github.com/arminmoradi96/monthly-backup-mailer/releases).

```bash
wget https://github.com/arminmoradi96/monthly-backup-mailer/releases/download/v1.0.3/monthly-backup-mailer_1.0.3_all.deb
sudo apt install ./monthly-backup-mailer_1.0.3_all.deb
```

## Paket bauen

```bash
bash build-deb.sh
sudo apt install ./dist/monthly-backup-mailer_1.0.3_all.deb
```

Zum erneuten Einrichten:

```bash
sudo DEBIAN_FRONTEND=readline dpkg-reconfigure -plow monthly-backup-mailer
```

Testlauf und Protokoll:

```bash
sudo systemctl start monthly-backup.service
sudo journalctl -u monthly-backup.service -n 50 --no-pager -l
```

## Quellcode

- `debian-package/usr/lib/`: Python-Anwendung
- `debian-package/usr/lib/systemd/system/`: systemd-Units
- `debian-package/DEBIAN/`: Paket-Metadaten und debconf-Installer
- `debian-package/etc/`: mitgelieferte Standarddateien, sofern vorhanden

## Voraussetzungen und Hinweise

Es werden keine SMTP- oder POP3-Zugangsdaten im Repository veröffentlicht. Produktive Konfigurationen werden beim Installieren erzeugt und gehören nicht ins Git.

## Backup-Pfade, Verschlüsselung und Größe

- Die Pfadliste `/etc/monthly-backup/backup_paths.txt` ist nach der Installation leer und muss vor dem ersten Lauf befüllt werden (absolute Pfade, eine Zeile pro Datei oder Verzeichnis). Nicht vorhandene Pfade werden übersprungen und in der Mail aufgeführt.
- ZIP-Backups können Passwörter enthalten, etwa Konfigurationsdateien. Optional verschlüsselt das Programm das Backup mit GPG: bei der Einrichtung die Schlüssel-ID oder E-Mail-Adresse eines öffentlichen Schlüssels aus dem Schlüsselbund von root angeben und das Paket `gnupg` installieren.
- Viele Mailserver nehmen nur Anhänge bis etwa 25 MB an. Standardmäßig wird ein Backup über 20 MB nicht versendet (einstellbar, 0 = kein Limit).
- Die ZIP-Datei entsteht nur für root lesbar und wird nach dem Versand gelöscht. STARTTLS prüft das Serverzertifikat.

## Lizenz

MIT-Lizenz, Copyright (c) 2026 arminmoradi96. Siehe [LICENSE](LICENSE). Externe Abhängigkeiten behalten ihre eigenen Lizenzbedingungen.

Projektidee / Project idea: arminmoradi96. Entwicklung mit Unterstützung von OpenAI ChatGPT und Anthropic Claude / Development assisted by OpenAI ChatGPT and Anthropic Claude.
