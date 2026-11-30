# Information contract · US equity amendment

Each feature row is a ticker and a five-minute decision time. Construct core-session schedules in New York time, then use UTC timestamps for replay. Use only observations whose bars are complete by the decision time. Rolling features and fitted preprocessing follow the same clock. A historical file provides bar-time evidence. It does not contain feed-delivery timestamps, so replay assumes completed bars are observed at their right endpoints. Describe this assumption when reporting results.

At time `t`:

1. Freeze the as-of model and predict all eligible tickers at `t` in one batch. Include their features observed up to `t`.
2. Release and score all labels whose endpoint bars have completed at `t`. For a valid decision at `s`, maturity is the closing timestamp of the bin ending at `s+30m`. If an endpoint is missing, the label is never released. A closure ends that session's target horizon.
3. Apply allowed model updates using newly matured labels. They affect predictions strictly after `t`. A periodic refit performed before step 1 can use maturities strictly before `t`. Common-time labels never alter that time's predictions for any ticker.

Maturity is attached to each row and handled independently of row order, ticker, missing decisions and missing outcomes. Session and split ends never accelerate label availability. Purge training examples whose complete target interval is unavailable when evaluation starts. Use only the same as-of data for every model. Archive provider hashes and local validation choices because historical corrections, trade breaks and back-adjustment can alter retrospective files. Avoid price-level and share-volume predictor inputs whose values can be changed by future splits. The provider Clean series uses a centred outlier filter, so this experiment uses validated Raw bars.

[`intraday.timed_batches`](../src/adaptive_signal/intraday.py) exercises the exact-maturity release ordering in synthetic scenarios. The original `information.LabelStore` and `replay.replay` retain the legacy one-session lag for existing synthetic tests. Before empirical evaluation add checks for purged split boundaries, identical offline and sequential features, missing targets, session close and early close, and invariance of earlier predictions when future labels change. Confirm deterministic replay of the final experiment configuration before the holdout is unlocked.
