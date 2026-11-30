from pathlib import Path

import numpy as np
import pytest

from adaptive_signal.data.gate import (
    IngestionBlockedError,
    ingestion_status,
    require_ingestion_approved,
)
from adaptive_signal.splits import Fold, HoldoutLockedError, load_plan


def test_default_plan_is_chronological_and_holdout_locked():
    plan = load_plan()
    assert len(plan.development) == 3
    for f in plan.development:
        assert f.train_end < f.eval_start
        assert f.eval_end < plan.holdout_start
    with pytest.raises(HoldoutLockedError):
        plan.holdout("")
    with pytest.raises(HoldoutLockedError):
        plan.holdout("guess")


def test_masks_are_disjoint():
    f = load_plan().development[0]
    d = np.arange(0, 1699)
    assert not (f.train_mask(d) & f.eval_mask(d)).any()


def test_fold_rejects_overlap_and_embargo_violation():
    with pytest.raises(ValueError):
        Fold("x", 0, 100, 100, 200)
    with pytest.raises(ValueError):
        Fold("x", 0, 100, 102, 200, embargo=2)


def test_plan_rejects_dev_overlapping_holdout(tmp_path: Path):
    cfg = tmp_path / "s.toml"
    cfg.write_text(
        "[development.a]\ntrain_start=0\ntrain_end=10\neval_start=11\neval_end=30\n"
        "[holdout]\ntrain_start=0\ntrain_end=20\neval_start=25\neval_end=40\n"
    )
    with pytest.raises(ValueError):
        load_plan(cfg)


def test_ingestion_is_blocked_by_default():
    assert ingestion_status() != "APPROVED"
    with pytest.raises(IngestionBlockedError):
        require_ingestion_approved()


def test_gate_opens_only_on_exact_approval(tmp_path: Path):
    doc = tmp_path / "lic.md"
    doc.write_text("INGESTION_STATUS: APPROVED\n")
    require_ingestion_approved(doc)
    doc.write_text("no status here\n")
    with pytest.raises(IngestionBlockedError):
        require_ingestion_approved(doc)
