"""Load the active HF quality-pilot configuration."""

import tomllib
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[3] / "configs" / "hf_pilot.toml"


def load_pilot_config(path: Path) -> dict:
    """Reject historical split plans before reading the requested file."""
    resolved = path.resolve()
    if resolved.name != CONFIG.name or resolved.is_relative_to(CONFIG.parent / "archive"):
        raise ValueError("expected an active hf_pilot.toml configuration")
    return tomllib.loads(path.read_text())
