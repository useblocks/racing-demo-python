"""Regression cover for the settings document the game actually ships."""

from pathlib import Path

from racing_demo.reload import SETTINGS_PATH
from racing_demo.tuning import PLAYER_COUNT, Tuning

ROOT = Path(__file__).resolve().parent.parent


# @need:Shipped settings document parses and is in range, TEST_SHIPPED_SETTINGS_VALID, test, [REQ_COLOUR_SOURCE, REQ_HANDLING_SOURCE, REQ_LAPS_SOURCE]
def test_the_shipped_settings_document_parses_and_is_in_range():
    """The shipped document is the one a presenter edits.

    Were it to fail to parse, the store would silently keep its bootstrap
    defaults and every edit a presenter made would be ignored.
    """
    text = (ROOT / SETTINGS_PATH).read_text(encoding="utf-8")
    tuning = Tuning.parse(text)

    assert len(tuning.player_colours) == PLAYER_COUNT
    assert tuning.laps_to_win >= 1
    tuning.validate()
