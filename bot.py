"""Harbor Crypto Drift: diversified spot momentum for predicted.gg.

The race is scored by MPPM at gamma 10, which punishes variance hard, so
this bot keeps exposure moderate and spreads it across liquid majors.
Every four hours it ranks eight coins by 24h momentum from Binance public
data and buys the four strongest positive names at 4% of equity each.
Three tranches cap exposure near 36%. An equity stop, a profit-retrace
rule, and a hard flatten half an hour before the deadline bound the tail.
Orders are crypto market buys tagged mf1.<commit8>.<n>; the agent key
arrives through CT_API_KEY and is never written to disk by this program.
"""
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

VENUE = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
KEY = os.environ["CT_API_KEY"]
TAG = os.environ.get("COMMIT8", "00000000")[:8]
STATE_FILE = Path(os.environ.get("BOT_STATE", "bot-state.json"))
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LINK", "AVAX"]
TRANCHE_GAP_SEC = 4 * 3600
MAX_TRANCHES = 3
PER_NAME = 0.03
PICKS = 4
STOP = -0.01
TRAIL_ARM = 0.006
FLATTEN_AT = datetime(2026, 12, 23, 11, 30, tzinfo=timezone.utc)


def say(*parts):
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(stamp, *parts, flush=True)


def call(method, path, payload=None):
    argv = ["curl", "-sS", "--max-time", "30", "-X", method, VENUE + path,
            "-H", "Authorization: Bearer " + KEY,
            "-H", "Content-Type: application/json"]
    if payload is not None:
        argv += ["-d", json.dumps(payload)]
    done = subprocess.run(argv, capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError("curl exit %d %s" % (done.returncode, done.stderr[:160]))
    body = json.loads(done.stdout)
    if isinstance(body, dict) and body.get("code") and "order" not in body:
        raise RuntimeError("venue refused: " + json.dumps(body)[:280])
    return body


def momentum(coin):
    url = "https://api.exchange.coinbase.com/products/%s-USD/stats" % coin
    done = subprocess.run(["curl", "-sS", "--max-time", "20", url],
                          capture_output=True, text=True)
    tick = json.loads(done.stdout)
    last, opened = float(tick["last"]), float(tick["open"])
    return last, last / opened - 1.0


def read_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"n": 0, "tranches": 0, "last_tranche": 0.0,
            "start_equity": None, "peak": 0.0, "flat": False}


def write_state(state):
    STATE_FILE.write_text(json.dumps(state))


def equity_now():
    return float(call("GET", "/v1/account")["equity"])


def send(state, side, symbol, qty):
    state["n"] += 1
    cid = "mf1.%s.%d" % (TAG, state["n"])
    qty_text = ("%.8f" % qty).rstrip("0").rstrip(".")
    order = call("POST", "/v1/orders", {
        "client_order_id": cid, "symbol": symbol, "asset_class": "crypto",
        "side": side, "type": "market", "qty": qty_text,
        "time_in_force": "gtc"})["order"]
    say(cid, side, symbol, qty_text, order.get("status"),
        "filled", order.get("filled_qty"))
    write_state(state)
    return order


def buy_tranche(state):
    equity = equity_now()
    ranked = []
    for coin in COINS:
        try:
            price, drift = momentum(coin)
            ranked.append((drift, coin, price))
            say("quote", coin, price, round(drift, 5))
        except Exception as err:
            say("quote failed", coin, str(err)[:140])
    ranked.sort(reverse=True)
    chosen = [row for row in ranked if row[0] > 0][:PICKS]
    size = PER_NAME
    if len(chosen) < PICKS:
        chosen = ranked[:PICKS]
        size = PER_NAME / 2
    for drift, coin, price in chosen:
        try:
            send(state, "buy", coin + "-USD", equity * size / price)
        except Exception as err:
            say("buy failed", coin, str(err)[:180])
    state["tranches"] += 1
    state["last_tranche"] = time.time()
    write_state(state)


def flatten(state, why):
    say("flatten:", why)
    for pos in call("GET", "/v1/positions").get("items", []):
        held = float(pos.get("qty") or 0)
        if held > 0 and pos.get("asset_class") == "crypto":
            try:
                send(state, "sell", pos["symbol"], held)
            except Exception as err:
                say("sell failed", pos["symbol"], str(err)[:180])
    state["flat"] = True
    write_state(state)
    say("final equity", equity_now())


def main():
    state = read_state()
    if state["start_equity"] is None:
        state["start_equity"] = equity_now()
        write_state(state)
    say("start equity", state["start_equity"], "tag", TAG,
        "tranches done", state["tranches"])
    while not state["flat"]:
        now = datetime.now(timezone.utc)
        if now >= FLATTEN_AT:
            flatten(state, "deadline close-out")
            break
        if state["tranches"]:
            pnl = equity_now() / state["start_equity"] - 1.0
            state["peak"] = max(state["peak"], pnl)
            write_state(state)
            if pnl <= STOP:
                flatten(state, "equity stop %.4f" % pnl)
                break
            if state["peak"] >= TRAIL_ARM and pnl <= state["peak"] / 2:
                flatten(state, "profit retrace %.4f" % pnl)
                break
        due = time.time() - state["last_tranche"] >= TRANCHE_GAP_SEC
        if state["tranches"] < MAX_TRANCHES and due:
            buy_tranche(state)
        time.sleep(60)


if __name__ == "__main__":
    main()
