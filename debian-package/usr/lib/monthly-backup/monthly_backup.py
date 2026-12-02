#!/usr/bin/env python3
"""Monthly ZIP backup of configurable paths, sent by SMTP."""
import os
import shutil
import smtplib
import socket
import ssl
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime
from email.message import EmailMessage
from email.utils import format_datetime, make_msgid, formataddr, parseaddr
from pathlib import Path

VERSION = "1.0.3"
CONFIG_FILE = "/etc/monthly-backup/config.conf"
PATHS_FILE = "/etc/monthly-backup/backup_paths.txt"
TMP_DIR = "/var/tmp"
HOSTNAME = socket.gethostname()
DEFAULT_MAX_MB = 20


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def load_env_file(path: str) -> dict:
    data = {}
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            data[key] = value
    return data


def load_backup_items(path: str) -> list:
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if not line.startswith("/"):
                log(f"Warnung: relativer Pfad wird übersprungen (bitte absolut angeben): {line}")
                continue
            items.append(line)
    if not items:
        raise RuntimeError(f"Keine Backup-Pfade in {path} eingetragen")
    return items


def add_to_zip(zipf: zipfile.ZipFile, source_path: str) -> int:
    """Add a file or directory; return the number of added entries."""
    source = Path(source_path)
    added = 0
    if source.is_file():
        zipf.write(source, str(source.relative_to("/")))
        return 1
    for root, dirs, files in os.walk(source):
        root_path = Path(root)
        if not dirs and not files:
            zipf.writestr(zipfile.ZipInfo(str(root_path.relative_to("/")) + "/"), "")
            added += 1
        for file_name in files:
            full_path = root_path / file_name
            try:
                zipf.write(full_path, str(full_path.relative_to("/")))
                added += 1
            except OSError as exc:
                log(f"Warnung: Datei übersprungen: {full_path} ({exc})")
    return added


def create_backup(items: list) -> str:
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    # mkstemp creates the file with mode 0600, so other users cannot read it.
    fd, zip_path = tempfile.mkstemp(prefix=f"backup_{HOSTNAME}_{timestamp}_",
                                    suffix=".zip", dir=TMP_DIR)
    os.close(fd)
    log(f"Erstelle ZIP-Datei: {zip_path}")
    total = 0
    missing = []
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zipf:
        for item in items:
            if not os.path.exists(item):
                log(f"Warnung: Pfad nicht gefunden, übersprungen: {item}")
                missing.append(item)
                continue
            count = add_to_zip(zipf, item)
            log(f"Hinzugefügt: {item} ({count} Einträge)")
            total += count
    if total == 0:
        os.unlink(zip_path)
        raise RuntimeError("Keiner der eingetragenen Pfade existiert; kein Backup erstellt")
    return zip_path, missing


def encrypt(path: str, recipient: str) -> str:
    gpg = shutil.which("gpg")
    if not gpg:
        raise RuntimeError("GPG_RECIPIENT ist gesetzt, aber gpg ist nicht installiert (Paket gnupg)")
    target = path + ".gpg"
    subprocess.run([gpg, "--batch", "--yes", "--trust-model", "always",
                    "--recipient", recipient, "--output", target, "--encrypt", path],
                   check=True, capture_output=True)
    os.chmod(target, 0o600)
    log(f"Backup mit GPG für {recipient} verschlüsselt")
    return target


def send_mail_with_attachment(settings: dict, attachment_path: str, missing: list) -> None:
    attachment_name = os.path.basename(attachment_path)
    msg = EmailMessage()
    sender_address = parseaddr(settings["MAIL_FROM"])[1]
    if not sender_address:
        raise ValueError("Ungültige Absender-E-Mail-Adresse")
    msg["From"] = formataddr((settings.get("MAIL_FROM_NAME", ""), sender_address))
    msg["To"] = settings["MAIL_TO"]
    msg["Date"] = format_datetime(datetime.now().astimezone())
    msg["Message-ID"] = make_msgid()
    msg["Subject"] = settings.get("MAIL_SUBJECT", f"Monatsbackup {HOSTNAME}").replace("$(hostname)", HOSTNAME)
    msg["Auto-Submitted"] = "auto-generated"
    msg["X-Mailer"] = "Monthly-Backup-Mailer/" + VERSION
    body = (f"Hallo,\n\nanbei das Monatsbackup von {HOSTNAME}.\n\n"
            f"Datei: {attachment_name}\n"
            f"Erstellt am: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    if missing:
        body += "\nNicht gefundene und daher fehlende Pfade:\n" + "".join(f"- {p}\n" for p in missing)
    msg.set_content(body)
    with open(attachment_path, "rb") as f:
        data = f.read()
    if attachment_path.endswith(".gpg"):
        msg.add_attachment(data, maintype="application", subtype="pgp-encrypted", filename=attachment_name)
    else:
        msg.add_attachment(data, maintype="application", subtype="zip", filename=attachment_name)

    smtp_host = settings["SMTP_HOST"]
    smtp_port = int(settings.get("SMTP_PORT", "587"))
    smtp_user = settings.get("SMTP_USER", "")
    smtp_password = settings.get("SMTP_PASSWORD", "")
    smtp_use_tls = settings.get("SMTP_USE_TLS", "true").lower() == "true"
    log(f"Verbinde zu SMTP-Server {smtp_host}:{smtp_port}")
    with smtplib.SMTP(smtp_host, smtp_port, timeout=60) as server:
        if smtp_use_tls:
            # Verify the server certificate; smtplib's default does not.
            server.starttls(context=ssl.create_default_context())
        if smtp_user:
            server.login(smtp_user, smtp_password)
        server.send_message(msg)
    log(f"E-Mail erfolgreich an {settings['MAIL_TO']} gesendet")


def validate_settings(settings: dict) -> None:
    missing = [key for key in ("SMTP_HOST", "SMTP_PORT", "MAIL_FROM", "MAIL_TO") if not settings.get(key)]
    if missing:
        raise RuntimeError(f"Fehlende Konfiguration: {', '.join(missing)}")


def main() -> int:
    os.umask(0o077)
    files = []
    try:
        for path in (CONFIG_FILE, PATHS_FILE):
            if not os.path.exists(path):
                raise FileNotFoundError(f"Datei fehlt: {path}")
        settings = load_env_file(CONFIG_FILE)
        validate_settings(settings)
        items = load_backup_items(PATHS_FILE)
        zip_path, missing = create_backup(items)
        files.append(zip_path)
        attachment = zip_path
        recipient = settings.get("GPG_RECIPIENT", "").strip()
        if recipient:
            attachment = encrypt(zip_path, recipient)
            files.append(attachment)
        max_mb = int(settings.get("MAX_ATTACHMENT_MB", "") or DEFAULT_MAX_MB)
        size_mb = os.path.getsize(attachment) / (1024 * 1024)
        if max_mb > 0 and size_mb > max_mb:
            raise RuntimeError(f"Backup ist {size_mb:.1f} MB groß und überschreitet das Limit "
                               f"von {max_mb} MB (MAX_ATTACHMENT_MB); nicht versendet")
        send_mail_with_attachment(settings, attachment, missing)
        log("Backup erfolgreich abgeschlossen" + (" (mit Warnungen)" if missing else ""))
        return 0
    except Exception as e:
        log(f"Fehler: {e}")
        return 1
    finally:
        for path in files:
            try:
                os.unlink(path)
            except OSError:
                pass


if __name__ == "__main__":
    sys.exit(main())
