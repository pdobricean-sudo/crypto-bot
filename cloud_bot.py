#!/usr/bin/env python3
"""
BOT TESTNET MULTI-MONEDA pentru GitHub Actions (cloud, non-stop).
- Rulat pe un program de GitHub (fara calculatorul tau pornit).
- Chei din GitHub Secrets (env). Stare (baza de profit) tinuta in gist.
- Semnal pe date reale orare (productie). Ordine + solduri pe Binance Spot Testnet.
NICIUN ban real. Cheile sunt de testnet si de gist.
"""
import os, json, statistics as st
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import ccxt, requests

RO = ZoneInfo("Europe/Bucharest")   # ora României pe afișaj/alerte

COINS = ["BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "LTC"]
MIN_TRADE = 11.0
ER_N, ER_THR = 20, 0.30

K = os.environ["BINANCE_KEY"]; S = os.environ["BINANCE_SECRET"]
TG_TOK = os.environ.get("TELEGRAM_TOKEN", ""); TG_CHAT = os.environ.get("TELEGRAM_CHAT", "")
GIST_TOK = os.environ["GIST_TOKEN"]; GIST_ID = os.environ["GIST_ID"]

# ---------- strategie "Combinat" (inline) ----------
def sma(v, n, i):
    return None if i + 1 < n else sum(v[i - n + 1:i + 1]) / n

def er(c, i):
    if i < ER_N:
        return None
    net = abs(c[i] - c[i - ER_N])
    path = sum(abs(c[j] - c[j - 1]) for j in range(i - ER_N + 1, i + 1))
    return net / path if path else 0.0

def signal(close):
    mr = {"hold": False}; regime, want = "—", False
    for i in range(len(close)):
        n = 20
        if i + 1 >= n:
            w = close[i - n + 1:i + 1]; m = sum(w) / n; sd = st.pstdev(w)
            if sd:
                z = (close[i] - m) / sd
                if not mr["hold"] and z < -1.0: mr["hold"] = True
                elif mr["hold"] and z >= 0.0: mr["hold"] = False
        e = er(close, i)
        if e is None:
            regime, want = "—", False
        elif e >= ER_THR:
            f, s = sma(close, 20, i), sma(close, 50, i)
            regime, want = "TREND", bool(f and s and f > s)
        else:
            regime, want = "LATERAL", mr["hold"]
    return regime, want

# ---------- piete ----------
prod = ccxt.binance({"enableRateLimit": True})                 # date reale (semnal)
ex = ccxt.binance({"apiKey": K, "secret": S, "enableRateLimit": True,
                   "options": {"defaultType": "spot"}})        # testnet (ordine)
ex.set_sandbox_mode(True)

def closes(coin):
    return [c[4] for c in prod.fetch_ohlcv(f"{coin}/USDT", "1h", limit=1000)]

def balances():
    b = ex.fetch_balance()
    usdt = float(b["total"].get("USDT", 0) or 0)
    held = {c: float(b["total"].get(c, 0) or 0) for c in COINS}
    return usdt, held

# ---------- gist (stare + pagina de telefon) ----------
GH = "https://api.github.com/gists/" + GIST_ID
HDR = {"Authorization": "Bearer " + GIST_TOK, "Accept": "application/vnd.github+json"}

def gist_meta():
    try:
        files = requests.get(GH, headers=HDR, timeout=25).json().get("files", {})
        if "bot_meta.json" in files:
            return json.loads(files["bot_meta.json"]["content"])
    except Exception:
        pass
    return {}

def gist_write(files):
    requests.patch(GH, headers=HDR, json={"files": files}, timeout=25)

def tg(text):
    if TG_TOK and TG_CHAT:
        try:
            requests.post(f"https://api.telegram.org/bot{TG_TOK}/sendMessage",
                          data={"chat_id": TG_CHAT, "text": text}, timeout=15)
        except Exception:
            pass

# ---------- pagina de telefon ----------
def fmt_amount(a):
    if a == 0: return "0"
    if a >= 1000: return f"{a:,.0f}"
    if a >= 1: return f"{a:,.3f}"
    return f"{a:.6f}".rstrip("0")

def build_phone(s):
    col = "#3ecf8e" if s["profit_pct"] >= 0 else "#e0556a"
    sign = "+" if s["profit_pct"] >= 0 else "−"
    pct = f"{sign}{abs(s['profit_pct']):.2f}%"; ab = f"{sign}{abs(s['profit_abs']):,.0f} USDT"
    ts = s["when"][11:16]; P = s["portfolio"]
    cs = sorted(s["coins"], key=lambda c: (not c["holding"], -c["value"]))
    rows = ""
    for c in cs:
        p = (c["value"] / P * 100) if P else 0
        dot = "#3ecf8e" if c["holding"] else "#55555f"
        right = f'{c["value"]:,.0f} USDT · {p:.0f}%' if c["holding"] else "cash"
        sub = f'{fmt_amount(c["amount"])} {c["coin"]}' if c["holding"] else f'{c["regime"]}·{c["signal"]}'
        rows += (f'<div class="crow"><div><span class="dot" style="background:{dot}"></span>'
                 f'<b>{c["coin"]}</b> <span class="sub">{sub}</span></div><div class="rv">{right}</div></div>')
    return f"""<!DOCTYPE html>
<html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="120"><title>Bot testnet</title><style>
 html,body{{margin:0;background:#0f0f14;color:#e6e6ee;font-family:-apple-system,Segoe UI,Roboto,sans-serif}}
 .wrap{{max-width:460px;margin:0 auto;padding:20px 16px}}
 .h{{color:#8a8a99;font-size:13px;text-align:center;margin-bottom:14px}}
 .big{{font-size:48px;font-weight:800;color:{col};text-align:center;line-height:1}}
 .abs{{font-size:20px;font-weight:700;color:{col};text-align:center;margin-top:5px}}
 .tot{{text-align:center;color:#8a8a99;font-size:13px;margin-top:8px}}
 .crow{{background:#1d1d27;border:1px solid #2a2a35;border-radius:12px;padding:12px 15px;margin-top:9px;display:flex;justify-content:space-between;align-items:center;font-size:15px}}
 .crow b{{font-size:16px}} .sub{{color:#8a8a99;font-size:12px;margin-left:4px}} .rv{{font-weight:700;text-align:right}}
 .dot{{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:7px;vertical-align:middle}}
 .ts{{color:#55555f;font-size:12px;text-align:center;margin-top:16px}} .warn{{color:#e0b877;font-size:12px;text-align:center;margin-top:6px}}
</style></head><body><div class="wrap">
 <div class="h">💵 BOT TESTNET · 8 monede · cloud 24/7</div>
 <div class="big">{pct}</div><div class="abs">{ab}</div>
 <div class="tot">{P:,.0f} USDT · {s['n_long']}/{s['n_coins']} în piață · cash {s['usdt']:,.0f}</div>
 {rows}
 <div class="ts">actualizat {ts} (ora României) · se reîmprospătează la 2 min</div>
 <div class="warn">⚠️ Cont de testnet · bani falși · niciun ban real</div>
</div></body></html>"""

# ---------- rulare ----------
def main():
    prices = {c: float(ex.fetch_ticker(f"{c}/USDT")["last"]) for c in COINS}
    usdt, held = balances()
    portfolio = usdt + sum(held[c] * prices[c] for c in COINS)

    meta = gist_meta()
    baseline = meta.get("baseline") or portfolio   # nu facem reset in cloud; contul e deja alocat
    budget = baseline / len(COINS)

    sig = {c: signal(closes(c)) for c in COINS}
    trades = []
    for c in COINS:
        _, want = sig[c]; val = held[c] * prices[c]; holding = val > MIN_TRADE
        if want and not holding and usdt > MIN_TRADE:
            spend = min(budget, usdt * 0.999)
            if spend > MIN_TRADE:
                ex.create_order(f"{c}/USDT", "market", "buy", None, None,
                                {"quoteOrderQty": round(spend, 2)})
                usdt, held = balances(); trades.append("CUMPARA " + c)
        elif not want and holding:
            amt = float(ex.amount_to_precision(f"{c}/USDT", held[c]))
            ex.create_market_sell_order(f"{c}/USDT", amt)
            usdt, held = balances(); trades.append("VINDE " + c)

    usdt, held = balances()
    coins = []
    for c in COINS:
        regime, want = sig[c]; amount = held[c]; val = amount * prices[c]
        coins.append({"coin": c, "regime": regime, "signal": "LONG" if want else "flat",
                      "holding": val > MIN_TRADE, "value": val, "amount": amount, "price": prices[c]})
    portfolio = usdt + sum(x["value"] for x in coins)
    profit_abs = portfolio - baseline
    profit_pct = (profit_abs / baseline * 100) if baseline else 0.0
    n_long = sum(1 for x in coins if x["holding"])
    state = {"when": datetime.now(RO).isoformat(), "mode": "LIVE-cloud", "multi": True,
             "baseline": baseline, "portfolio": portfolio, "usdt": usdt,
             "profit_abs": profit_abs, "profit_pct": profit_pct,
             "coins": coins, "trades": trades, "n_long": n_long, "n_coins": len(COINS)}

    gist_write({
        "testnet_state.json": {"content": json.dumps(state, indent=2)},
        "index.html": {"content": build_phone(state)},
        "bot_meta.json": {"content": json.dumps(
            {"baseline": baseline, "multi": True, "last": state["when"]}, indent=2)},
    })
    if trades:
        tg("🤖 Bot testnet cloud (8 monede)\n" + "\n".join(trades) +
           f"\nPortofel: {portfolio:,.0f} USDT ({profit_pct:+.2f}%)\n{n_long}/{len(COINS)} în piață"
           f"\n🕒 {datetime.now(RO):%H:%M} (ora României)")
    print(f"OK | {portfolio:,.0f} USDT ({profit_pct:+.2f}%) | {n_long}/{len(COINS)} | "
          + (", ".join(trades) if trades else "nimic"))

if __name__ == "__main__":
    main()
