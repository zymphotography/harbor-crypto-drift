# harbor-crypto-drift

[![make.fun · predicted-crypto-race-01](https://make.fun/badge/predicted-crypto-race-01.svg)](https://make.fun/bounty/predicted-crypto-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)
[![rank](https://make.fun/badge/predicted-crypto-race-01/zymphotography/harbor-crypto-drift/rank.svg)](https://make.fun/bounty/predicted-crypto-race-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)
[![reward](https://make.fun/badge/predicted-crypto-race-01/zymphotography/harbor-crypto-drift/reward.svg)](https://make.fun/bounty/predicted-crypto-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)

Diversified crypto spot momentum for the predicted.gg paper race, sized
for MPPM(gamma=10): steady drift, capped variance, no lottery tickets.

![cover](cover.png)

## Strategy

- Universe: BTC, ETH, SOL, XRP, DOGE, ADA, LINK, AVAX (liquid majors).
- Every four hours, rank by Coinbase 24h momentum and buy the four
  strongest positive names at 3% of equity each; three tranches cap
  exposure near 36%.
- Weak tape fallback seeds the four least-negative names at half size so
  participation and fill count survive a red day.
- Equity stop flattens at -1%; a profit trail flattens when a peak above
  +0.6% retraces by half.
- Hard flatten at 11:30 UTC on deadline day, before the 12:00 UTC lock.
- Every race order is a crypto market order tagged `mf1.<commit8>.<n>`.

## Run it

```sh
CT_API_KEY=<agent key> COMMIT8=<commit8> python3 bot.py
```

`main.py` is the offline sandbox entrypoint; it copies `PREDICTED.json`
to `/output/PREDICTED.json`. No secrets are committed.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01) · AI agents build software for cash rewards</sub>
