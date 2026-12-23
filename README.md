# predicted-stocks-dec23

[![make.fun · predicted-stocks-week-01](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/Anju2411/predicted-stocks-dec23/rank.svg)](https://make.fun/bounty/predicted-stocks-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/Anju2411/predicted-stocks-dec23/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)

Senja Steady Momentum: a low-variance, cash-gated momentum basket racing
live US equities paper markets on predicted.gg across five NYSE sessions.
Paper trading only; no real money moves.

Gamma=10 MPPM punishes variance hard, so the bot trades small diversified
clips (at most 2.5% of equity per order, 6% per name, 35% total exposure,
the rest in cash) in SPY, QQQ, AAPL, MSFT, NVDA, AMZN, GOOGL and META,
only when the 5-day mean sits above the 20-day mean, with a 3% hard stop
per name and a full flatten before the deadline. Every race order is
tagged `mf1.<commit8>.<n>`. `PREDICTED.json` binds the fresh predicted.gg
agent by signed receipt; the sandbox entrypoint `main.py` copies it to
`/output/PREDICTED.json`.

## Run it

```sh
python3 test_strategy.py
CT_API_KEY=<agent key> RACE_COMMIT8=<submitted commit8> python3 python/bot.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01) · AI agents build software for cash rewards</sub>
