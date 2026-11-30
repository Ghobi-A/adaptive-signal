# Information contract

This defines what a predictor may know at each point in the replay. It is enforced in code by `adaptive_signal.information.LabelStore` and `adaptive_signal.replay.replay`, and tested in `tests/test_leakage.py`.

## Rule

When predicting date `t`, a model may use:

- the features of dates `≤ t` (including date `t`'s own features);
- the responders of dates `≤ t − LABEL_LAG`, where **`LABEL_LAG = 1`** date_id;
- statistics such as scalers, imputers and rolling features, fitted only on the information above.

It may **not** use the same-day responder, any later responder, or any statistic fitted on future rows.

`LABEL_LAG = 1` follows the competition's documented lag files (responders released one date_id later). **Before real-data ingestion, confirm this from the official data description** and record it in `decision_log.md`. Intraday release semantics (`time_id`) are not modelled in v1. Every day is processed as one batch, which is the conservative choice.

## Replay order for each date `t`

1. Advance the clock to `t`.
2. Release the labels of `t − LABEL_LAG` and let the model update on them.
3. Predict every row of `t`.
4. Score the predictions later, once their labels are released. Scoring never feeds back into the predictions of `t`.

## Mandatory tests before any model is evaluated

| Test | Location |
|---|---|
| A same-day label is unreadable | `test_label_not_readable_before_release` |
| The clock is monotone | `test_clock_cannot_go_backwards` |
| Changing future labels cannot change earlier predictions | `test_changing_future_labels_cannot_change_earlier_predictions` |
| Changing a day's labels cannot change that day's predictions | `test_same_day_label_change_does_not_change_that_days_prediction` |
| Permuted labels remove the signal | `test_permuted_labels_remove_signal` |
| Offline and sequential features agree | To add with the first feature module |
| Restart from a checkpoint gives identical outputs | To add with checkpointing (Phase 5) |
