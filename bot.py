"""Steady Pip Ledger — live forex paper-trading bot for predicted.gg.

Strategy (MPPM gamma=10): the score punishes downside variance far
more than it rewards upside, so this bot holds a small diversified
basket of major currency pairs instead of one leveraged bet. Total
planned notional is under 8% of the $100k paper equity, each order
under 1% of equity (venue cap is 25%), margin on majors is 5% of
notional, so liquidation is remote. The basket is slightly short
USD (long EUR/GBP/AUD, long JPY via short USD-JPY) partly offset by
long USD-CHF/USD-CAD carry legs, plus EUR-JPY/EUR-GBP crosses, so
no single currency move dominates the five trading-day splits.
USD-MXN is excluded: wider spread, 10% margin, higher volatility.

Rules enforced here:
- forex only (asset_class fx, out_of_class_fills must stay 0)
- every race order tagged client_order_id mf1.<commit8>.<n>
- idempotent client_order_id per plan step, safe to re-run
- never place orders without COMMIT8 (tags need the submitted commit)

Env: CT_API_KEY (agent key, never committed), COMMIT8 (submitted
commit, first 8 hex chars). Usage: python3 bot.py plan.json [--dry-run]
Paper trading only; no real money moves.
"""
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.predicted.gg/v1"


def call(method, path, key, body=None):
    req = urllib.request.Request(
        API + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "steady-pip-ledger/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def validate_plan(plan, equity):
    """Refuse a plan that breaks the race gates or the risk budget.

    Checks the hard gates this bot controls: at least 10 planned
    fills, forex symbols only, quantities at or above each pair's
    min_qty and on its qty_increment, per-order notional far below
    the venue 25% cap, and total notional inside the plan's own
    conservative budget (default 10% of equity).
    """
    steps = plan["steps"]
    if len(steps) < 10:
        raise SystemExit(f"plan has {len(steps)} steps, race needs >=10 fills")
    if len({s["n"] for s in steps}) != len(steps):
        raise SystemExit("plan step numbers must be unique (tag counter)")
    total = 0.0
    for step in steps:
        if not (step["symbol"].endswith(".KRAKEN")
                or step["symbol"].endswith(".MASSIVE_FX")):
            raise SystemExit(f"not a listed fx symbol: {step['symbol']}")
        if step["side"] not in ("buy", "sell"):
            raise SystemExit(f"bad side in step {step['n']}")
        qty = float(step["qty"])
        if qty < float(step["min_qty"]):
            raise SystemExit(f"step {step['n']} qty below min_qty")
        inc = float(step["qty_increment"])
        if inc and abs(qty / inc - round(qty / inc)) > 1e-6:
            raise SystemExit(f"step {step['n']} qty off qty_increment")
        if step["notional_usd"] > 0.05 * equity:
            raise SystemExit(f"step {step['n']} notional over 5% of equity")
        total += step["notional_usd"]
    budget = float(plan.get("max_total_notional_frac", 0.10)) * equity
    if total > budget:
        raise SystemExit(f"planned notional {total:.0f} over budget {budget:.0f}")
    return total


def order_body(step, commit8):
    return {
        "client_order_id": f"mf1.{commit8}.{step['n']}",
        "symbol": step["symbol"],
        "asset_class": "fx",
        "side": step["side"],
        "qty": str(step["qty"]),
        "type": "market",
        "time_in_force": "gtc",
    }


def main() -> None:
    plan_path = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "plan.json"
    dry = "--dry-run" in sys.argv
    plan = json.load(open(plan_path))
    commit8 = os.environ.get("COMMIT8", "00000000" if dry else "")
    if not commit8:
        raise SystemExit("COMMIT8 env is required for live orders (mf1.<commit8>.<n> tags)")
    key = os.environ.get("CT_API_KEY", "")
    equity = 100000.0
    if key and not dry:
        status, account = call("GET", "/account", key)
        if status == 200:
            equity = float(account.get("equity") or account.get("cash") or equity)
    total = validate_plan(plan, equity)
    print(f"equity={equity:.2f} steps={len(plan['steps'])} "
          f"planned_notional={total:.0f} ({total / equity:.2%} of equity) dry={dry}")
    for step in plan["steps"]:
        body = order_body(step, commit8)
        if dry:
            print("DRY", body, f"~${step['notional_usd']}")
            continue
        if not key:
            raise SystemExit("CT_API_KEY env is required for live orders")
        status, resp = call("POST", "/orders", key, body)
        order = resp.get("order", {})
        print(step["n"], step["symbol"], step["side"], status,
              order.get("status"), "filled", order.get("filled_qty"),
              "avg", order.get("avg_fill_price") or order.get("fill_price"),
              resp.get("code", ""))


if __name__ == "__main__":
    main()
