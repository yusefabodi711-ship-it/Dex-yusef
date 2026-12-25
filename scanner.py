import os, time, requests

BOT_TOKEN = os.getenv("TG_BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("TG_CHAT_ID", "").strip()

MIN_LIQ, MIN_VOL, VOL_TF = 20_000.0, 100_000.0, "h1"
MC_MIN, MC_MAX, GROWTH_PCT, INTERVAL = 95_000.0, 120_000.0, 15.0, 20
watch = {}

def notify(msg: str):
    if not BOT_TOKEN or not CHAT_ID:
        print(msg + "\n" + "-" * 35)
        return
    requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        json={"chat_id": CHAT_ID, "text": msg, "disable_web_page_preview": True},
        timeout=10,
    )

def scan():
    latest = requests.get("https://api.dexscreener.com/token-profiles/latest/v1", timeout=15).json()
    mints = list(dict.fromkeys(list(watch) + [x["tokenAddress"] for x in latest if x.get("chainId") == "solana"][:30]))

    for mint in mints:
        pairs = [p for p in (requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{mint}", timeout=15).json().get("pairs") or []) if p.get("chainId") == "solana"]
        if not pairs:
            continue
        p = max(pairs, key=lambda x: float((x.get("liquidity") or {}).get("usd") or 0))
        mc = float(p.get("marketCap") or p.get("fdv") or 0)
        liq = float((p.get("liquidity") or {}).get("usd") or 0)
        vol = float((p.get("volume") or {}).get(VOL_TF) or 0)
        sym = (p.get("baseToken") or {}).get("symbol", mint[:6])

        if liq < MIN_LIQ or vol < MIN_VOL:
            continue
        if mint not in watch:
            if MC_MIN <= mc <= MC_MAX:
                watch[mint] = {"base": mc, "done": False}
            continue
        if not watch[mint]["done"] and mc > watch[mint]["base"]:
            g = (mc - watch[mint]["base"]) / watch[mint]["base"] * 100
            if g >= GROWTH_PCT:
                watch[mint]["done"] = True
                notify(f"🚀 {sym} | ${watch[mint]['base']:,.0f} -> ${mc:,.0f} (+{g:.1f}%) | Liq ${liq:,.0f} | Vol ${vol:,.0f}\nhttps://dexscreener.com/solana/{mint}")

if __name__ == "__main__":
    while True:
        try:
            scan()
        except Exception as e:
            print("Err:", e)
        time.sleep(INTERVAL)
