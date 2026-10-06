"""Pure-rule tests. No window, no physics space, no audio: these are plain
functions over plain state, so they run in microseconds.
"""

import pytest

from racing_demo.cues import (
    COUNTDOWN_RELEASE_HZ,
    COUNTDOWN_TICK_HZ,
    CUE_MILLIS,
    LAP_HZ,
    countdown_hz,
)
from racing_demo.direction import DirectionMonitor
from racing_demo.input import Intent, apply_dead_zone, axis_from_keys, merge_axis, merge_intent
from racing_demo.ledger import GateOutcome, LapLedger
from racing_demo.motion import CarMotion, step, velocity_vector
from racing_demo.render import PAINT_ORDER
from racing_demo.track import GATE_COUNT, TrackGeometry
from racing_demo.track_art import spawn_track_art
from racing_demo.tuning import OutOfRange, ParseError, Tuning, TuningStore
from racing_demo.vec import Vec2
from racing_demo.view import NOMINAL_VIEWPORT, fit_scale, framing, spawn_camera

RECTANGLE = [Vec2(-300.0, -150.0), Vec2(300.0, -150.0), Vec2(300.0, 150.0), Vec2(-300.0, 150.0)]


def _document(**overrides) -> str:
    """A settings document, with any field replaced by the TOML text given."""
    fields = {
        "max_speed": "400.0",
        "acceleration": "200.0",
        "turn_rate": "3.0",
        "laps_to_win": "3",
        "player_colours": "[[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]",
    }
    fields.update(overrides)
    return "\n".join(f"{k} = {v}" for k, v in fields.items())


# @need:A lap is credited at the start line not the last checkpoint, TEST_LAP_CREDITED_AT_LINE, test, [REQ_LAP_CREDIT]
def test_a_lap_is_credited_at_the_start_line_not_the_last_checkpoint():
    ledger = LapLedger()
    # A race starts behind the line, so gate one is expected first.
    assert ledger.next_expected == 1

    # Clear every checkpoint up to the last one.
    for g in range(1, GATE_COUNT):
        assert ledger.on_gate_entry(g, GATE_COUNT) is GateOutcome.ADVANCED
    # Reaching the LAST checkpoint does not finish the lap: the line does.
    assert ledger.credited_laps == 0, "the last checkpoint must not end the lap"
    assert ledger.next_expected == 0, "the line is expected next"

    # Crossing the line completes it.
    assert ledger.on_gate_entry(0, GATE_COUNT) is GateOutcome.LAP_CREDITED
    assert ledger.credited_laps == 1
    assert ledger.next_expected == 1, "the next lap expects gate one again"
    assert ledger.cleared_this_lap == 0


# @need:A checkpoint out of sequence is ignored, TEST_CHECKPOINT_ORDER, test, [REQ_CHECKPOINT_SEQUENCE]
def test_a_checkpoint_out_of_sequence_is_ignored():
    ledger = LapLedger()
    assert ledger.on_gate_entry(1, GATE_COUNT) is GateOutcome.ADVANCED

    # A gate far ahead is simply not counted; no punishment either.
    assert ledger.on_gate_entry(7, GATE_COUNT) is GateOutcome.IGNORED
    assert ledger.next_expected == 2
    assert ledger.cleared_this_lap == 1

    # The line itself, reached early, is not a lap.
    assert ledger.on_gate_entry(0, GATE_COUNT) is GateOutcome.IGNORED
    assert ledger.credited_laps == 0, "the line only counts with every gate cleared"


# @need:Re-crossing a cleared checkpoint discards the lap, TEST_BACKWARD_CROSSING_RESETS, test, [REQ_BACKWARD_CROSSING]
def test_re_crossing_a_cleared_checkpoint_discards_the_lap():
    ledger = LapLedger()
    for g in range(1, 5):
        ledger.on_gate_entry(g, GATE_COUNT)
    assert ledger.next_expected == 5
    assert ledger.has_cleared(3)
    assert not ledger.has_cleared(6)

    assert ledger.on_gate_entry(3, GATE_COUNT) is GateOutcome.PROGRESS_RESET
    assert ledger.next_expected == 1, "progress returns to the start of a lap"
    assert ledger.cleared_this_lap == 0
    assert ledger.credited_laps == 0, "a discarded lap never costs a credited one"


# @need:The wrong-way flag follows the checkpoint order alone, TEST_WRONG_WAY_FLAG, test, [REQ_WRONG_WAY_DETECT]
def test_the_wrong_way_flag_follows_the_checkpoint_order_alone():
    ledger = LapLedger()
    monitor = DirectionMonitor()
    assert not monitor.wrong_way

    # Driving the right way never raises it.
    for g in range(1, 5):
        monitor.on_gate_outcome(ledger.on_gate_entry(g, GATE_COUNT))
        assert not monitor.wrong_way

    # Touching a gate that is neither expected nor cleared changes nothing.
    monitor.on_gate_outcome(ledger.on_gate_entry(9, GATE_COUNT))
    assert not monitor.wrong_way, "an unrelated gate is not a wrong way"

    # Going back over a cleared gate raises it.
    monitor.on_gate_outcome(ledger.on_gate_entry(2, GATE_COUNT))
    assert monitor.wrong_way, "re-crossing a cleared checkpoint is the wrong way"

    # It stays up until the expected gate is reached again.
    monitor.on_gate_outcome(ledger.on_gate_entry(6, GATE_COUNT))
    assert monitor.wrong_way, "an unrelated gate does not clear the warning"
    monitor.on_gate_outcome(ledger.on_gate_entry(1, GATE_COUNT))
    assert not monitor.wrong_way, "clearing the expected checkpoint clears the warning"


# @need:Motion clamps to the top speed in force, TEST_TOP_SPEED_CLAMP, test, [REQ_HANDLING_LIVE]
def test_motion_clamps_to_the_top_speed_in_force():
    t = Tuning(max_speed=100.0, acceleration=1000.0, turn_rate=2.0)
    m = CarMotion()
    for _ in range(60):
        m = step(m, Intent(steer=0.0, throttle=1.0), t, 1.0 / 60.0)
    assert abs(m.speed - t.max_speed) < 1e-3, f"speed {m.speed} should clamp"

    # An edited rate governs the very next step, with no respawn.
    faster = Tuning(max_speed=300.0, acceleration=1000.0, turn_rate=2.0)
    n = step(m, Intent(steer=0.0, throttle=1.0), faster, 1.0 / 60.0)
    assert n.speed > t.max_speed, "the new top speed applies at once"

    # Steering turns the heading, and velocity follows it.
    turned = step(CarMotion(), Intent(steer=1.0, throttle=0.0), t, 0.5)
    assert turned.heading > 0.0
    v = velocity_vector(CarMotion(heading=0.0, speed=10.0))
    assert (v - Vec2(10.0, 0.0)).length() < 1e-9


# @need:Input merges two live sources per slot, TEST_INPUT_MERGE, test, [REQ_INPUT_DEVICES, REQ_INPUT_ISOLATION]
def test_input_merges_two_live_sources_per_slot():
    # The larger magnitude wins, so either device can drive at any time.
    assert merge_axis(1.0, 0.3) == 1.0
    assert merge_axis(0.0, -0.8) == -0.8
    # Equal magnitude, opposite sign: they cancel rather than one winning.
    assert merge_axis(1.0, -1.0) == 0.0
    assert merge_axis(-0.5, -0.5) == -0.5

    # The dead zone suppresses stick drift.
    assert apply_dead_zone(0.10) == 0.0
    assert apply_dead_zone(-0.10) == 0.0
    assert apply_dead_zone(0.9) == pytest.approx(0.9)

    assert axis_from_keys(False, True) == 1.0
    assert axis_from_keys(True, True) == 0.0

    merged = merge_intent(Intent(steer=1.0, throttle=0.0), Intent(steer=0.05, throttle=0.9))
    assert merged.steer == 1.0
    assert merged.throttle == pytest.approx(0.9)


# @need:Each player's car answers to that player's devices alone, TEST_INPUT_SLOTS_ISOLATED, test, [REQ_INPUT_DEVICES, REQ_INPUT_ISOLATION]
def test_each_players_car_answers_to_that_players_devices_alone():
    import pygame

    from racing_demo.input import PadState, slot_intents

    # Player one holds W and A; player two touches nothing at all.
    held = {pygame.K_w, pygame.K_a}
    one, two = slot_intents(lambda key: key in held, [])
    assert one == Intent(steer=1.0, throttle=1.0)
    assert two == Intent(), "player two's car must not move on player one's keys"

    # Player two's gamepad drives player two, and nothing else.
    pads = [PadState(), PadState(stick_x=-1.0, stick_y=1.0)]
    one, two = slot_intents(lambda key: False, pads)
    assert one == Intent(), "player one's car must not move on player two's gamepad"
    assert two == Intent(steer=1.0, throttle=1.0)


# @need:An invalid document leaves the held record untouched, TEST_INVALID_SETTINGS_REJECTED, test, [REQ_SETTINGS_INVALID]
def test_an_invalid_document_leaves_the_held_record_untouched():
    store = TuningStore(Tuning())
    store.offer(_document())
    accepted = store.in_force()

    # Not well formed at all.
    with pytest.raises(ParseError):
        store.offer("this is not toml")
    assert store.in_force() == accepted, "a parse failure changes nothing"

    # Well formed, but a value is out of range — and no partial update lands.
    with pytest.raises(OutOfRange) as err:
        store.offer(_document(max_speed="-5.0", turn_rate="9.0"))
    assert err.value.field == "max_speed"
    assert store.in_force() == accepted, "an out-of-range value changes nothing"

    # Colour components outside 0..=1 are rejected too.
    with pytest.raises(OutOfRange) as err:
        store.offer(_document(player_colours="[[2.0, 0.0, 0.0], [0.0, 0.0, 1.0]]"))
    assert err.value.field == "player_colours"
    assert store.in_force() == accepted

    # So is a document with the wrong shape: three colours, or a missing value.
    with pytest.raises(ParseError):
        store.offer(_document(player_colours="[[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]]"))
    with pytest.raises(ParseError):
        store.offer(_document().replace("turn_rate = 3.0\n", ""))
    assert store.in_force() == accepted


# @need:An edited lap count waits for the next race, TEST_LAP_COUNT_DEFERRED, test, [REQ_HANDLING_LIVE, REQ_LAPS_DEFERRED]
def test_an_edited_lap_count_waits_for_the_next_race():
    store = TuningStore(Tuning())
    before = store.in_force().laps_to_win
    store.offer(_document(laps_to_win="5"))

    # Handling lands at once; the lap count does not.
    assert store.in_force().max_speed == 400.0
    assert store.in_force().laps_to_win == before, "the running race keeps its count"
    assert store.pending_laps() == 5

    store.promote_pending_laps()
    assert store.in_force().laps_to_win == 5, "the next race uses the new count"
    assert store.pending_laps() is None


# @need:The track envelope is exactly half a width either side, TEST_ENVELOPE_HALF_WIDTH, test, [REQ_TRACK_CONFINEMENT]
def test_the_track_envelope_is_exactly_half_a_width_either_side():
    width = 160.0
    t = TrackGeometry.build(RECTANGLE, width)

    assert len(t.gates) == GATE_COUNT, "twelve ordered gates"
    for i, g in enumerate(t.gates):
        assert g.index == i, "gates are numbered in order"
        assert abs(g.half_span - width / 2.0) < 1e-3

    assert len(t.inner) == len(t.centreline)
    assert len(t.outer) == len(t.centreline)
    for c, inner, outer in zip(t.centreline, t.inner, t.outer, strict=True):
        assert abs(c.distance(inner) - width / 2.0) < 1e-2
        assert abs(c.distance(outer) - width / 2.0) < 1e-2

    # Forward directions are unit length, so projections are true speeds.
    for f in t.forward:
        assert abs(f.length() - 1.0) < 1e-3


# @need:The framing contains every reachable position, TEST_FRAMING_CONTAINS_TRACK, test, [REQ_BOTH_VISIBLE]
def test_the_framing_contains_every_reachable_position():
    t = TrackGeometry.build(RECTANGLE, 160.0)
    centre, half = framing(*t.envelope_bounds())

    # Every point of the envelope a car can reach is inside the framed region.
    for p in t.outer + t.inner:
        d = (p - centre).abs()
        assert d.x <= half.x + 1e-3 and d.y <= half.y + 1e-3, f"{p} is off screen"
    assert fit_scale(half, NOMINAL_VIEWPORT) > 0.0

    # And the camera that is built from it puts every one of them in the window.
    camera = spawn_camera(t)
    for p in t.outer + t.inner:
        assert camera.is_visible(p), f"{p} is outside the window"


# @need:The lap tone is above every countdown tone, TEST_TONE_SEPARATION, test, [REQ_COUNTDOWN_CUE, REQ_LAP_CUE]
def test_the_lap_tone_is_above_every_countdown_tone():
    # The requirement is a separation from EVERY countdown tone, not just one.
    countdown = [countdown_hz(tick) for tick in range(4)]
    assert COUNTDOWN_TICK_HZ in countdown
    assert COUNTDOWN_RELEASE_HZ in countdown
    for hz in countdown:
        assert LAP_HZ - hz >= 100.0, f"lap tone {LAP_HZ} Hz must clear countdown tone {hz} Hz by 100 Hz"
    assert CUE_MILLIS >= 80, "every cue clears the 80 ms minimum"


# @need:Every draw layer is painted with the cars above the road, TEST_DRAW_LAYERS_VISIBLE, test, [REQ_BOTH_VISIBLE]
def test_every_draw_layer_is_painted_with_the_cars_above_the_road():
    """Regression guard: a layer that is built but never painted — or painted
    before the road — would leave part of the race invisible without any error.
    """
    built = spawn_track_art(TrackGeometry.build(RECTANGLE, 160.0))
    for layer, shapes in built.layers.items():
        assert layer in PAINT_ORDER, f"the {layer} layer is built but never painted"
        assert shapes, f"the {layer} layer is painted but empty"

    # Back-to-front ordering, so the surface never covers the cars.
    order = PAINT_ORDER.index
    assert order("surface") < order("boundary") < order("gate") < order("car")
    assert order("car") < order("panel") and order("car") < order("overlay")
