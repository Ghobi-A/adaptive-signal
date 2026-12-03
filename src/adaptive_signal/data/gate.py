"""Ingestion gate.

Any reader of real data must call ``require_ingestion_approved()`` first.
The scoped HF quality pilot has separate approval from other real-data reads.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

LICENSING_DOC = Path(__file__).resolve().parents[3] / "docs" / "data_licensing.md"
_STATUS = re.compile(r"^INGESTION_STATUS:\s*(\w+)\s*$", re.MULTILINE)


class IngestionBlockedError(PermissionError):
    """Raised when real data is requested before licensing is approved."""


def ingestion_status(doc: Path = LICENSING_DOC) -> str:
    """Return the status recorded in the licensing register."""
    m = _STATUS.search(doc.read_text(encoding="utf-8"))
    if m is None:
        raise IngestionBlockedError(f"no INGESTION_STATUS line in {doc}")
    return m.group(1)


def require_ingestion_approved(
    doc: Path = LICENSING_DOC,
    *,
    scope: Literal["general", "hf_pilot", "hf_development"] = "general",
) -> None:
    """Raise unless the licensing register approves ingestion."""
    status = ingestion_status(doc)
    permitted = {
        "general": {"APPROVED"},
        "hf_pilot": {"HF_PILOT_ONLY", "HF_DEVELOPMENT_APPROVED"},
        "hf_development": {"HF_DEVELOPMENT_APPROVED"},
    }
    if status not in permitted[scope]:
        raise IngestionBlockedError(f"real-data ingestion for {scope} is {status}; see {doc.name}")
