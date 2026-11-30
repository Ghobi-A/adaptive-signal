"""Exact-maturity ordering for simultaneous intraday decisions."""

from collections.abc import Iterator

import numpy as np
from numpy.typing import NDArray


def timed_batches(
    decision: NDArray[np.int64], maturity: NDArray[np.int64]
) -> Iterator[tuple[int, NDArray[np.intp], NDArray[np.intp]]]:
    """Yield clock buckets, to be processed as predict all, then release all.

    Clock units can be absolute UTC minutes or synthetic five-minute slots.
    Unlabelled decisions use a maturity of -1 and are never released.
    """
    if decision.ndim != 1 or decision.shape != maturity.shape:
        raise ValueError("decision and maturity must be equally sized vectors")
    labelled = maturity != -1
    if (decision < 0).any() or (maturity[labelled] <= decision[labelled]).any():
        raise ValueError("a label must mature strictly after its decision")
    decisions = np.argsort(decision, kind="stable")
    labels = np.flatnonzero(labelled)
    labels = labels[np.argsort(maturity[labels], kind="stable")]
    clock = np.union1d(decision, maturity[labels])
    decision_ends = np.searchsorted(decision[decisions], clock, side="right")
    label_ends = np.searchsorted(maturity[labels], clock, side="right")
    d_start = l_start = 0
    for t, d_end, l_end in zip(clock, decision_ends, label_ends, strict=True):
        yield int(t), decisions[d_start:d_end], labels[l_start:l_end]
        d_start, l_start = d_end, l_end
