"""Session-level tests. Where a rule is pure it is called directly; where it only
exists as wiring, the pieces are put together and inspected.
"""

from racing_demo import art
from racing_demo.appearance import attach_car_art, refresh_car_colours
from racing_demo.direction import DirectionMonitor
from racing_demo.director import COUNTDOWN_SECONDS, RaceDirector, RaceState
from racing_demo.grid import Car, starting_slot
from racing_demo.input import Intent
from racing_demo.ledger import LapLedger
from racing_demo.overlay import Alert, AlertKind, alert_text, resolve
from racing_demo.panel import refresh_panels, spawn_panels
from racing_demo.physics import make_space, spawn_car_body
from racing_demo.track import TrackGeometry
from racing_demo.tuning import PLAYER_COUNT, TuningStore
from racing_demo.vec import Vec2


def _test_track() -> TrackGeometry:
    return TrackGeometry.build(
        [Vec2(-300.0, -150.0), Vec2(300.0, -150.0), Vec2(300.0, 150.0), Vec2(-300.0, 150.0)],
        160.0,
    )


def _document(laps: int, colours: str) -> str:
    return (
        f"max_speed = 400.0\nacceleration = 200.0\nturn_rate = 3.0\nlaps_to_win = {laps}\nplayer_colours = {colours}\n"
    )


# @need:A suspended race resumes on the velocity it held, TEST_SUSPEND_RESUME_STATE, test, [REQ_EQUAL_START, REQ_PAUSE_REQUEST, REQ_RESUME_STATE]
def test_a_suspended_race_resumes_on_the_velocity_it_held():
    d = RaceDirector()
    d.start_race(3)

    # Both cars are held for the whole countdown, so neither gets a head start.
    assert d.movement_held(), "held at the moment the race starts"
    d.tick(COUNTDOWN_SECONDS - 0.01)
    assert d.movement_held(), "still held just before the countdown ends"
    d.tick(0.02)
    assert not d.movement_held(), "released once three seconds have elapsed"

    # Suspending must not destroy the velocity it is required to restore.
    moving = [Vec2(120.0, -45.0), Vec2(-30.0, 90.0)]
    assert d.suspend(moving)
    assert d.state is RaceState.SUSPENDED
    assert d.movement_held(), "nothing moves while suspended"

    # The race clock stops while suspended.
    stopped_at = d.elapsed
    d.tick(1.0)
    assert d.elapsed == stopped_at, "the clock must not advance while suspended"

    restored = d.resume()
    assert restored == moving, "velocity survives the hold exactly"
    assert d.state is RaceState.RUNNING


# @need:The race ends the moment a player reaches the required laps, TEST_RACE_ENDS_ON_WIN, test, [REQ_WIN_DECLARED]
def test_the_race_ends_the_moment_a_player_reaches_the_required_laps():
    d = RaceDirector()
    d.start_race(3)
    d.tick(COUNTDOWN_SECONDS + 0.1)

    assert not d.finish_if_won([2, 1]), "two laps of three is not a win"
    assert d.state is RaceState.RUNNING

    assert d.finish_if_won([3, 1]), "the third lap ends it"
    assert d.state is RaceState.FINISHED
    assert d.winner == 0

    # A finished race stops counting.
    assert not d.finish_if_won([3, 3])
    assert d.winner == 0

    # The count is fixed at the start, so a mid-race edit cannot end it early.
    e = RaceDirector()
    e.start_race(5)
    assert not e.finish_if_won([3, 0])


# @need:Exactly one centre message is drawn by strict precedence, TEST_OVERLAY_PRECEDENCE, test, [REQ_OVERLAY_BLACK, REQ_WRONG_WAY_DISPLAY]
def test_exactly_one_centre_message_is_drawn_by_strict_precedence():
    both_wrong = [DirectionMonitor(wrong_way=True), DirectionMonitor(wrong_way=True)]
    quiet = [DirectionMonitor() for _ in range(PLAYER_COUNT)]

    # Winner outranks everything else.
    assert resolve(RaceState.FINISHED, 1, 9.0, both_wrong) == Alert(AlertKind.WINNER, 1)
    # Countdown outranks a wrong-way warning.
    assert resolve(RaceState.RUNNING, None, 0.5, both_wrong) == Alert(AlertKind.COUNTDOWN, 3)
    # Pause outranks a wrong-way warning too.
    assert resolve(RaceState.SUSPENDED, None, 9.0, both_wrong) == Alert(AlertKind.PAUSED)
    # With both players offending, the choice is deterministic.
    assert resolve(RaceState.RUNNING, None, 9.0, both_wrong) == Alert(AlertKind.WRONG_WAY, 0)
    # Nothing to say during a clean race.
    assert resolve(RaceState.RUNNING, None, 9.0, quiet) == Alert(AlertKind.NONE)

    # Every message is legible: light text on a darker plate.
    assert art.relative_luminance(art.OVERLAY_PLATE) < art.relative_luminance(art.OVERLAY_TEXT), (
        "the plate is the darker of the two, so a message over the mark reads across it"
    )
    assert art.contrast_ratio(art.OVERLAY_PLATE, art.OVERLAY_TEXT) >= 7.0, (
        "the plate must carry its own text at 7.0:1 or better"
    )


# @need:The screen says how to start and who won, TEST_SCREEN_PROMPTS, test, [REQ_RESTART_LABELLED, REQ_START_PROMPT, REQ_WINNER_ANNOUNCE]
def test_the_screen_says_how_to_start_and_who_won():
    quiet = [DirectionMonitor() for _ in range(PLAYER_COUNT)]

    # Before anything has happened, the screen invites you in.
    menu = resolve(RaceState.MENU, None, 0.0, quiet)
    assert menu == Alert(AlertKind.PRESS_TO_START)
    prompt = alert_text(menu)
    assert "SPACE" in prompt, f"the prompt names the key: {prompt}"
    assert "(A)" in prompt, f"the prompt names the gamepad button: {prompt}"

    # Once it is over, it names the winner and how to go again.
    banner = alert_text(resolve(RaceState.FINISHED, 1, 30.0, quiet))
    assert "PLAYER 2 WINS" in banner, f"names the winner: {banner}"
    assert "SPACE" in banner, f"says how to race again: {banner}"

    # Paused says how to resume AND how to abandon the round, so a player
    # holding only a gamepad can do both without reaching for the keyboard.
    paused = alert_text(Alert(AlertKind.PAUSED))
    assert "PAUSED" in paused
    assert "ESC" in paused and "START" in paused, f"how to resume: {paused}"
    assert "R " in paused or "R\n" in paused, f"the pause message must name the keyboard restart: {paused}"
    assert "SELECT" in paused, f"the pause message must name the gamepad restart: {paused}"

    # A wrong-way warning names which player it is aimed at.
    assert alert_text(Alert(AlertKind.WRONG_WAY, 0)) == "WRONG WAY  (P1)"
    # Nothing on screen means nothing on screen.
    assert alert_text(Alert(AlertKind.NONE)) == ""


# @need:The two cars start apart and face the right way, TEST_TWO_CARS_ON_GRID, test, [REQ_TWO_CARS]
def test_the_two_cars_start_apart_and_face_the_right_way():
    from racing_demo.session import Session

    t = _test_track()
    p1, h1 = starting_slot(t, 0)
    p2, h2 = starting_slot(t, 1)

    assert p1.distance(p2) > 1.0, "the cars do not start on top of each other"
    assert abs(h1 - h2) < 1e-6, "both face the same way, so neither is favoured"

    # Both slots are inside the drivable surface.
    for p in (p1, p2):
        nearest = t.centreline[t.nearest_index(p)]
        assert p.distance(nearest) <= t.half_width, "a starting slot must be on the track"

    # The grid sits BEHIND the start line, so gate zero is the first gate
    # crossed rather than one already overlapped at spawn.
    gate = t.gates[0]
    mid = (p1 + p2) * 0.5
    assert mid.distance(gate.centre) > t.half_width * 0.25, "the grid must not sit on top of the start line"
    towards_line = (gate.centre - mid).normalize_or_zero()
    assert Vec2.from_angle(h1).dot(towards_line) > 0.5, "the cars must face towards the start line"

    # The game itself builds exactly two cars, one per player, and a whole
    # race leaves it at two.
    session = Session.build()
    assert sorted(car.player for car in session.cars) == [0, 1]
    session.pending.restart = True
    for _ in range(300):
        session.fixed_step([Intent(throttle=1.0), Intent(throttle=1.0)])
    assert len(session.cars) == 2, "no third car is ever created"
    assert len(session.space.bodies) == 2, "the physics space holds exactly two moving bodies"


# @need:An edited colour re-tints the existing car, TEST_COLOUR_RETINT_LIVE, test, [REQ_COLOUR_LIVE, REQ_RELOAD_UNINTERRUPTED]
def test_an_edited_colour_retints_the_existing_car():
    store = TuningStore()
    store.offer(_document(3, "[[0.0, 1.0, 0.0], [1.0, 0.0, 1.0]]"))
    wanted = store.in_force().player_colours[0]

    # A real car: a physics body with its drawn parts, mid-race somewhere.
    space, log = make_space()
    body, disc = spawn_car_body(space, log, 0, Vec2(37.0, -12.0), 0.7)
    car = Car(0, body, disc, attach_car_art((1.0, 1.0, 1.0)))
    art_before = car.art
    pose_before = (car.position(), car.heading())

    refresh_car_colours([car], store.in_force())

    # The hull takes the edited colour, and front and back stay tellable apart.
    assert car.art.hull == wanted
    assert car.art.nose == art.nose_colour(wanted), "the marker must follow the body colour it has to contrast with"
    assert car.art.tail == art.tail_colour(wanted)

    # The car is re-tinted in place, never replaced, and has not moved.
    assert car.art is art_before, "the same drawn parts survive"
    assert (car.position(), car.heading()) == pose_before, "a re-tint never moves the car"


# @need:Each panel carries its own player's car colour, TEST_PANEL_PLAYER_COLOUR, test, [REQ_COLOUR_HUD]
def test_each_panel_carries_its_own_players_car_colour():
    store = TuningStore()
    store.offer(_document(4, "[[0.10, 0.20, 0.30], [0.40, 0.50, 0.60]]"))
    wanted = store.in_force().player_colours

    ledgers = [LapLedger(), LapLedger(credited_laps=2)]
    panels = spawn_panels()
    refresh_panels(panels, store.in_force(), ledgers, RaceDirector())

    assert len(panels) == PLAYER_COUNT, "one panel per player"
    for panel in panels:
        assert panel.text_colour == wanted[panel.player], f"panel {panel.player} must use its own player's car colour"
        assert f"P{panel.player + 1}" in panel.text
    assert "Lap 2/" in panels[1].text, f"the panel shows credited laps: {panels[1].text}"


# @need:A saved settings edit is in force within one second, TEST_RELOAD_WITHIN_A_SECOND, test, [REQ_COLOUR_LIVE, REQ_HANDLING_LIVE, REQ_SETTINGS_INVALID]
def test_a_saved_settings_edit_is_in_force_within_one_second(tmp_path):
    import os

    from racing_demo.reload import POLL_INTERVAL, SettingsWatch, poll_settings

    path = tmp_path / "game.toml"
    path.write_text(_document(3, "[[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]"), encoding="utf-8")
    store = TuningStore()
    watch = SettingsWatch(path=path)
    poll_settings(watch, store, 0.0)
    assert store.in_force().player_colours[0] == (1.0, 0.0, 0.0), "the document on disk is read at once"

    def save(text: str, stamp: int) -> None:
        path.write_text(text, encoding="utf-8")
        os.utime(path, ns=(stamp, stamp))  # a distinct modification time, however fast the disk

    # A presenter saves a new colour and a new top speed mid-race.
    save(_document(3, "[[0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]").replace("400.0", "512.0"), 10**18)
    seconds = 0.0
    frame = 1.0 / 60.0
    while store.in_force().max_speed != 512.0:
        poll_settings(watch, store, frame)
        seconds += frame
        assert seconds <= 1.0, "the edit was not in force within one second"
    assert seconds <= POLL_INTERVAL + frame
    assert store.in_force().player_colours[0] == (0.0, 1.0, 0.0)

    # A broken save is reported and changes nothing.
    accepted = store.in_force()
    save("max_speed = ", 2 * 10**18)
    for _ in range(60):
        poll_settings(watch, store, frame)
    assert store.in_force() == accepted, "a broken document leaves the last good settings in force"
    assert watch.last_error is not None, "the rejection is visible, not silent"
