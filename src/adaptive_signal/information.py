"""One-step label delay for the synthetic leakage tests.

Synthetic rule: responders for date d are revealed only
once processing of date d + SYNTHETIC_DELAY has begun. A predictor working on date t may
use features of dates <= t and labels of dates <= t - SYNTHETIC_DELAY, and nothing else.

``LabelStore`` enforces the rule at run time: any read of a label that is not yet
released raises, so leakage fails loudly instead of inflating scores.
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
from numpy.typing import NDArray

SYNTHETIC_DELAY = 1
"""Delay measured in synthetic steps."""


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

    def advance(self, step_id: int) -> None:
        """Move the clock forward to ``step_id``. Time cannot go backwards."""
        if self._now is not None and step_id < self._now:
            raise LeakageError(f"clock cannot move backwards ({self._now} -> {step_id})")
        self._now = step_id

    def is_released(self, step_id: int) -> bool:
        """Return whether labels for ``step_id`` are visible at the current time."""
        return self._now is not None and step_id <= self._now - SYNTHETIC_DELAY

    def get(self, step_id: int) -> NDArray[np.float64]:
        """Return labels for ``step_id`` or raise ``LeakageError`` if not released."""
        if not self.is_released(step_id):
            raise LeakageError(f"labels for date {step_id} not released at date {self._now}")
        return self._labels[step_id]

    def newly_released(self) -> Iterable[int]:
        """Dates whose labels became available exactly at the current time."""
        if self._now is None:
            return ()
        d = self._now - SYNTHETIC_DELAY
        return (d,) if d in self._labels else ()
