# crypto-bot (testnet, cloud)

Bot care tranzacționează 8 monede pe **Binance Spot Testnet** (bani falși), rulat
non-stop prin **GitHub Actions** (fără calculatorul personal pornit).

- La ~15 min: citește prețuri reale (orar), aplică strategia „Combinat", plasează
  ordine pe testnet, actualizează o pagină de telefon (gist) și trimite alerte pe Telegram.
- Stare (baza de profit) ținută în gist (`bot_meta.json`). Nicio stare în depozit.
- **Niciun ban real.** Cheile sunt de testnet și de gist, puse în GitHub Secrets.

## Secrete necesare (Settings → Secrets and variables → Actions)
`BINANCE_KEY`, `BINANCE_SECRET`, `TELEGRAM_TOKEN`, `TELEGRAM_CHAT`, `GIST_TOKEN`, `GIST_ID`

## Pornire manuală
Actions → crypto-bot → Run workflow.
