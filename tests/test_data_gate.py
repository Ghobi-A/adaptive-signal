from pathlib import Path

import pytest

from adaptive_signal.data.gate import (
    IngestionBlockedError,
    ingestion_status,
    require_ingestion_approved,
)
from adaptive_signal.data.pilot_config import CONFIG, load_pilot_config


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


def test_archived_config_is_rejected_before_read(monkeypatch):
    archive = CONFIG.parent / "archive" / "splits_janestreet.toml"
    assert archive.is_file()

    def reject_archive_read(self, *args, **kwargs):
        pytest.fail(f"unexpected archived config read: {self}")

    monkeypatch.setattr(Path, "read_text", reject_archive_read)
    with pytest.raises(ValueError, match="active hf_pilot"):
        load_pilot_config(archive)


def test_runtime_sources_do_not_reference_archived_splits():
    root = CONFIG.parents[1]
    names = ("splits_janestreet.toml", "splits.toml", "adaptive_signal.splits")
    for directory in ("src", "scripts"):
        for source in (root / directory).rglob("*.py"):
            assert not any(name in source.read_text() for name in names), source
