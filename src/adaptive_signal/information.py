"""Delayed-label information contract.

Rule (see docs/information_contract.md): responders for date d are revealed only
once processing of date d + LABEL_LAG has begun. A predictor working on date t may
use features of dates <= t and labels of dates <= t - LABEL_LAG, and nothing else.

``LabelStore`` enforces the rule at run time: any read of a label that is not yet
released raises, so leakage fails loudly instead of inflating scores.
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
from numpy.typing import NDArray

LABEL_LAG = 1
"""Labels of date d are available from date d + LABEL_LAG (one date_id, per the
competition's lag data). To be re-confirmed against the official documentation
before real-data ingestion."""


class LeakageError(RuntimeError):
    """Raised when code reads information that is not yet available."""


class LabelStore:
    """Holds true labels and releases them only as the replay clock advances."""

    def __init__(self, labels_by_date: dict[int, NDArray[np.float64]]) -> None:
        self._labels = labels_by_date
        self._now: int | None = None

    @property
    def now(self) -> int | None:
        """The date currently being predicted."""
        return self._now

    def advance(self, date_id: int) -> None:
        """Move the clock forward to ``date_id``. Time cannot go backwards."""
        if self._now is not None and date_id < self._now:
            raise LeakageError(f"clock cannot move backwards ({self._now} -> {date_id})")
        self._now = date_id

    def is_released(self, date_id: int) -> bool:
        """Return whether labels for ``date_id`` are visible at the current time."""
        return self._now is not None and date_id <= self._now - LABEL_LAG

    def get(self, date_id: int) -> NDArray[np.float64]:
        """Return labels for ``date_id`` or raise ``LeakageError`` if not released."""
        if not self.is_released(date_id):
            raise LeakageError(f"labels for date {date_id} not released at date {self._now}")
        return self._labels[date_id]

    def newly_released(self) -> Iterable[int]:
        """Dates whose labels became available exactly at the current time."""
        if self._now is None:
            return ()
        d = self._now - LABEL_LAG
        return (d,) if d in self._labels else ()
