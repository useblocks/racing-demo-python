"""Watches the settings document on disk and offers each version to the store."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from racing_demo.tuning import OutOfRange, TuningError, TuningStore

#: Longest gap between two checks of the settings document, in seconds.
POLL_INTERVAL = 0.25

#: Where the settings document lives, relative to the working directory.
SETTINGS_PATH = Path("assets/config/game.toml")


@dataclass
class SettingsWatch:
    """Poll bookkeeping for the settings document."""

    path: Path = field(default_factory=lambda: SETTINGS_PATH)
    #: Seconds since the last check.
    since_check: float = POLL_INTERVAL
    last_modified: int | None = None
    #: Last rejection, kept so a bad edit is visible rather than silent.
    last_error: str | None = None


# Decide whether a newly seen modification time means the file should be read.
# @need:Decide when the settings document is re-read, IMPL_RELOAD_SHOULD_RELOAD, impl, [REQ_COLOUR_LIVE, REQ_HANDLING_LIVE]
def should_reload(previous: int | None, current: int) -> bool:
    return previous != current


# Polls the settings document, offering each newly written version to the store.
#
# Writes tunable values only: it constructs no car and touches no car position,
# orientation, velocity, lap count or checkpoint index, so a race in progress
# carries all of its state across a reload unchanged. The first call checks at
# once, so the shipped document is in force from the very first frame.
# @need:Poll the settings document and offer it to the store, IMPL_RELOAD_POLL, impl, [REQ_COLOUR_LIVE, REQ_HANDLING_LIVE, REQ_RELOAD_UNINTERRUPTED]
def poll_settings(watch: SettingsWatch, store: TuningStore, dt: float) -> None:
    watch.since_check += dt
    if watch.since_check < POLL_INTERVAL:
        return
    watch.since_check = 0.0

    try:
        modified = os.stat(watch.path).st_mtime_ns
    except OSError:
        return
    if not should_reload(watch.last_modified, modified):
        return
    watch.last_modified = modified

    try:
        text = watch.path.read_text(encoding="utf-8")
    except OSError:
        return
    try:
        store.offer(text)
        watch.last_error = None
    except OutOfRange as e:
        watch.last_error = f"settings out of range: {e.field}"
    except TuningError as e:
        watch.last_error = f"settings parse: {e}"
