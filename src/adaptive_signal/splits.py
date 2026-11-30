"""Chronological splits with a locked final holdout.

Folds come from configs/splits.toml. The final holdout cannot be requested unless
the caller passes the protocol's freeze token, recorded in docs/decision_log.md
when the H1/H2 pipeline is frozen. This makes accidental holdout use a hard error.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import ArrayLike, NDArray

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "configs" / "splits.toml"


class HoldoutLockedError(PermissionError):
    """Raised when the final holdout is requested without the freeze token."""


@dataclass(frozen=True)
class Fold:
    """One chronological fold. Day ranges are inclusive date_id bounds."""

    name: str
    train_start: int
    train_end: int
    eval_start: int
    eval_end: int
    embargo: int = 0

    def __post_init__(self) -> None:
        if not self.train_start <= self.train_end:
            raise ValueError(f"{self.name}: empty training range")
        if not self.eval_start <= self.eval_end:
            raise ValueError(f"{self.name}: empty evaluation range")
        if self.eval_start <= self.train_end + self.embargo:
            raise ValueError(f"{self.name}: evaluation must start after train_end + embargo")

    def train_mask(self, date_id: ArrayLike) -> NDArray[np.bool_]:
        d = np.asarray(date_id)
        return (d >= self.train_start) & (d <= self.train_end)

    def eval_mask(self, date_id: ArrayLike) -> NDArray[np.bool_]:
        d = np.asarray(date_id)
        return (d >= self.eval_start) & (d <= self.eval_end)


@dataclass(frozen=True)
class SplitPlan:
    """Development folds plus the locked final holdout."""

    development: tuple[Fold, ...]
    _holdout: Fold
    _freeze_token: str

    def holdout(self, token: str) -> Fold:
        """Return the final holdout only if ``token`` matches the frozen protocol."""
        if not self._freeze_token or token != self._freeze_token:
            raise HoldoutLockedError("final holdout is locked until the protocol is frozen")
        return self._holdout

    @property
    def holdout_start(self) -> int:
        """First holdout day, exposed so tooling can refuse to read beyond it."""
        return self._holdout.eval_start


def _fold(name: str, raw: dict[str, int], embargo: int) -> Fold:
    return Fold(
        name, raw["train_start"], raw["train_end"], raw["eval_start"], raw["eval_end"], embargo
    )


def load_plan(path: Path = DEFAULT_CONFIG) -> SplitPlan:
    """Load and validate the split plan."""
    cfg = tomllib.loads(path.read_text())
    embargo = int(cfg.get("embargo", 0))
    dev = tuple(_fold(n, f, embargo) for n, f in cfg["development"].items())
    hold = _fold("holdout", cfg["holdout"], embargo)
    for f in dev:
        if f.eval_end >= hold.eval_start - embargo:
            raise ValueError(f"{f.name}: development evaluation overlaps the holdout")
    ends = [f.eval_end for f in dev]
    if ends != sorted(ends):
        raise ValueError("development folds must be in chronological order")
    return SplitPlan(dev, hold, str(cfg.get("freeze_token", "")))
