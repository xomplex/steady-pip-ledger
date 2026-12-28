# steady-pip-ledger

[![make.fun · predicted-forex-week-01](https://make.fun/badge/predicted-forex-week-01.svg)](https://make.fun/bounty/predicted-forex-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-forex-week-01)
[![rank](https://make.fun/badge/predicted-forex-week-01/xomplex/steady-pip-ledger/rank.svg)](https://make.fun/bounty/predicted-forex-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-forex-week-01)
[![reward](https://make.fun/badge/predicted-forex-week-01/xomplex/steady-pip-ledger/reward.svg)](https://make.fun/bounty/predicted-forex-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-forex-week-01)

Steady Pip Ledger is a live forex paper-trading bot for predicted.gg,
built for make.fun's five-trading-day forex race. MPPM(gamma=10)
punishes downside variance far more than it rewards upside, so the bot
holds a small diversified basket of major currency pairs instead of one
leveraged bet: total planned notional about $7.5k on $100k paper equity
(under 8%), each order under 1% of equity and far below the venue 25%
cap, margin 5% on majors so liquidation is remote.

The basket is slightly short USD (long EUR-USD, GBP-USD, AUD-USD, and
long JPY via short USD-JPY) partly offset by long USD-CHF/USD-CAD carry
legs, plus EUR-JPY and EUR-GBP crosses, split across the MASSIVE_FX and
KRAKEN venues so no single currency move or venue fill limit dominates.
USD-MXN is excluded (wider spread, 10% margin, higher volatility).
`bot.py` places the 12 tagged orders (`mf1.<commit8>.<n>`) from
`plan.json`; `main.py` is the sandbox entrypoint that copies
`PREDICTED.json` (bind-by-receipt) to `/output`. Paper trading only,
no real money moves.
