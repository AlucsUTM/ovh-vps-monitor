# OVH VPS Monitor

Controlla circa ogni minuto (5 controlli per ogni avvio, un avvio ogni 5 minuti) se **VPS-2** e **VPS-3** (gamma 2027, Linux) sono disponibili nei datacenter OVHcloud di Germania, Francia e Italia e manda un messaggio su Telegram quando lo stato cambia.

Datacenter monitorati: Limburg (DE), Gravelines, Strasburgo, Roubaix (FR), Milano (IT).

## Setup

1. Crea un bot con @BotFather (`/newbot`) e salva il token.
2. Apri il bot su Telegram e premi **Avvia**.
3. Apri `https://api.telegram.org/bot<TOKEN>/getUpdates` nel browser e copia il numero in `"chat":{"id": ...}`.
4. Nel repo: **Settings > Secrets and variables > Actions > New repository secret**
   - `TELEGRAM_BOT_TOKEN` = token del bot
   - `TELEGRAM_CHAT_ID` = il tuo chat ID
5. **Actions > Monitor OVH VPS > Run workflow**, spunta "test": deve arrivarti un messaggio di prova.

## Note

- Notifica solo i cambiamenti (disponibile / di nuovo esaurito / errore API), non ogni controllo.
- Per cambiare piani o datacenter modifica `PLANS` e `DATACENTERS` in `monitor.py`.
- Quando OVH passa a una nuova gamma (es. 2028) il planCode cambia: riceverai un avviso di errore e andrà aggiornato `PLANS`.
- GitHub disattiva i workflow pianificati dopo 60 giorni senza attività nel repo: se succede, riattivalo dalla tab Actions.
