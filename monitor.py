#!/usr/bin/env python3
"""Controlla la disponibilita' dei VPS OVHcloud (Linux) e avvisa su Telegram.

Avvisa solo quando qualcosa CAMBIA rispetto al controllo precedente
(es. un datacenter passa da esaurito a disponibile, o torna esaurito),
cosi' non arriva un messaggio ogni 10 minuti.
Lo stato viene salvato in state.json, che il workflow committa nel repo.
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request

PLANS = {
    "vps-2027-model2": "VPS-2",
    "vps-2027-model3": "VPS-3",
}

# Datacenter da monitorare: code API -> etichetta
DATACENTERS = {
    "eu-west-lim": "🇩🇪 Germania (Limburg)",
    "eu-west-gra": "🇫🇷 Francia (Gravelines)",
    "eu-west-sbg": "🇫🇷 Francia (Strasburgo)",
    "eu-west-rbx": "🇫🇷 Francia (Roubaix)",
    "eu-south-mil": "🇮🇹 Italia (Milano)",
}

API = "https://eu.api.ovh.com/v1/vps/order/rule/datacenter?ovhSubsidiary=IT&planCode={plan}&os=Linux"
CONFIGURATOR = "https://www.ovhcloud.com/it/vps/configurator/?planCode={plan}"
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")


def http_get_json(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "ovh-vps-monitor"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def send_telegram(text):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    data = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": "true",
    }).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if not body.get("ok"):
        raise RuntimeError(f"Telegram ha risposto: {body}")


def check():
    """Ritorna (stato, errori). stato = {"plan|code": True/False}"""
    state, errors = {}, []
    for plan in PLANS:
        try:
            data = http_get_json(API.format(plan=plan))
        except Exception as e:  # noqa: BLE001
            errors.append(f"{PLANS[plan]} ({plan}): {e}")
            continue
        dcs = {d.get("code"): d for d in data.get("datacenters", [])}
        if not dcs:
            errors.append(f"{PLANS[plan]} ({plan}): nessun datacenter nella risposta, il planCode potrebbe essere cambiato")
            continue
        for code in DATACENTERS:
            if code in dcs:
                state[f"{plan}|{code}"] = dcs[code].get("linuxStatus") == "available"
    return state, errors


def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def main():
    if "--test" in sys.argv:
        send_telegram("✅ Monitor OVH VPS collegato. Ti scrivo quando VPS-2 o VPS-3 Linux tornano disponibili in DE/FR/IT.")
        print("Messaggio di prova inviato.")
        return

    # --loop N: esegue N controlli a distanza di --interval secondi (default 60)
    loops, interval = 1, 60
    if "--loop" in sys.argv:
        loops = int(sys.argv[sys.argv.index("--loop") + 1])
    if "--interval" in sys.argv:
        interval = int(sys.argv[sys.argv.index("--interval") + 1])

    for i in range(loops):
        if i:
            time.sleep(interval)
        print(f"--- Controllo {i + 1}/{loops} ({time.strftime('%H:%M:%S', time.gmtime())} UTC)")
        try:
            run_once()
        except Exception as e:  # noqa: BLE001  un errore non deve fermare i controlli successivi
            print(f"Errore nel controllo: {e}")


def run_once():
    previous = load_state()
    current, errors = check()

    newly_available, newly_gone = [], []
    for key, available in current.items():
        was = previous.get("availability", {}).get(key, False)
        plan, code = key.split("|")
        if available and not was:
            newly_available.append((plan, code))
        elif was and not available:
            newly_gone.append((plan, code))

    lines = []
    if newly_available:
        lines.append("🟢 <b>VPS OVH DISPONIBILI</b> (Linux)")
        for plan, code in newly_available:
            lines.append(f"• <b>{PLANS[plan]}</b> in {DATACENTERS[code]}")
        for plan in sorted({p for p, _ in newly_available}):
            lines.append(f'\n👉 <a href="{CONFIGURATOR.format(plan=plan)}">Ordina {PLANS[plan]}</a>')
    if newly_gone:
        lines.append("\n🔴 Di nuovo esauriti:" if lines else "🔴 Di nuovo esauriti:")
        for plan, code in newly_gone:
            lines.append(f"• {PLANS[plan]} in {DATACENTERS[code]}")

    # Errori: avvisa solo la prima volta che compaiono (o quando cambiano)
    error_sig = "\n".join(sorted(errors))
    if errors and error_sig != previous.get("errors", ""):
        lines.append("\n⚠️ <b>Problema col monitor OVH</b>\n" + "\n".join(errors))

    if lines:
        send_telegram("\n".join(lines).strip())
        print("Notifica inviata:\n" + "\n".join(lines))
    else:
        print("Nessun cambiamento.")

    # Mantieni lo stato precedente per i piani non letti a causa di errori
    merged = dict(previous.get("availability", {}))
    merged.update(current)
    with open(STATE_FILE, "w") as f:
        json.dump({"availability": merged, "errors": error_sig}, f, indent=2, sort_keys=True)
        f.write("\n")

    for k, v in sorted(current.items()):
        print(f"{k}: {'available' if v else 'out-of-stock'}")


if __name__ == "__main__":
    main()
