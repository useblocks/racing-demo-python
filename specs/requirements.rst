Requirements
============

.. req:: The game shall place exactly two cars on the track at the start of every race
   :id: REQ_TWO_CARS
   :status: draft
   :traces_to: US_HEAD_TO_HEAD

   The game shall create exactly two car entities when a race begins, one
   bound to player one and one bound to player two, and shall create no
   further car entity while that race lasts.

.. req:: The game shall apply each player's control inputs to that player's car only
   :id: REQ_INPUT_ISOLATION
   :status: draft
   :traces_to: US_HEAD_TO_HEAD

   The game shall leave a car's steering and throttle unchanged by any input
   device bound to the other player, so that the velocity of one player's car
   is a function of that player's own devices alone.

.. req:: The game shall accept input for a player from that player's keyboard keys and gamepad alike
   :id: REQ_INPUT_DEVICES
   :status: draft
   :traces_to: US_HEAD_TO_HEAD

   The game shall derive a player's steering and throttle from both that
   player's four bound keyboard keys and that player's bound gamepad at every
   moment of a race, with no step required beforehand to choose between the
   two sources.

.. req:: The game shall keep every reachable track position inside the visible area of the screen
   :id: REQ_BOTH_VISIBLE
   :status: draft
   :traces_to: US_HEAD_TO_HEAD

   The game shall present a view whose visible area contains every position a
   car is permitted to occupy, so that neither car can reach a position that
   is off screen.

.. req:: The game shall hold both cars stationary until three seconds have elapsed from the start of a race
   :id: REQ_EQUAL_START
   :status: draft
   :traces_to: US_HEAD_TO_HEAD

   The game shall keep both cars' velocity at zero, disregarding all control
   input, until three seconds have elapsed since the race entered its running
   state.

.. req:: The game shall separate the two cars so that neither occupies the space of the other
   :id: REQ_CAR_CONTACT
   :status: draft
   :traces_to: US_HEAD_TO_HEAD

   The game shall hold the distance between the two cars' body centres at or
   above the sum of their body radii at the end of every simulation step.

.. req:: The game shall keep every car inside the drivable surface of the track
   :id: REQ_TRACK_CONFINEMENT
   :status: draft
   :traces_to: US_FAIR_LAPS

   The game shall hold every car body centre within half a track width of the
   track centreline at the end of every simulation step, so that no car
   reaches the interior or the exterior of the circuit.

.. req:: The game shall clear a checkpoint only when it is the next one that player has yet to clear
   :id: REQ_CHECKPOINT_SEQUENCE
   :status: draft
   :traces_to: US_FAIR_LAPS

   The game shall advance a player's next-expected-checkpoint index by one
   when that player enters the checkpoint gate carrying that index, and shall
   leave that index unchanged when the player enters any other gate.

.. req:: The game shall credit a lap only on crossing the start line with every checkpoint cleared
   :id: REQ_LAP_CREDIT
   :status: draft
   :traces_to: US_FAIR_LAPS

   The game shall increase a player's credited lap count by one at the moment
   that player crosses the start line, having cleared every other checkpoint
   gate in ascending order since their previous crossing of it. The lap is
   completed by returning to the line the race started from, not by reaching
   the last checkpoint before it.

.. req:: The game shall reset a player's checkpoint progress when they cross a cleared checkpoint backwards
   :id: REQ_BACKWARD_CROSSING
   :status: draft
   :traces_to: US_FAIR_LAPS

   The game shall set a player's next-expected-checkpoint index to zero when
   that player enters a gate they have already cleared during the current lap
   while their direction of travel opposes the track's forward direction at
   that gate.

.. req:: The game shall end the race and name the winner when a player reaches the required lap count
   :id: REQ_WIN_DECLARED
   :status: draft
   :traces_to: US_FAIR_LAPS

   The game shall leave the running state and display the identity of the
   winning player at the moment either player's credited lap count first
   equals the required lap count for that race.

.. req:: The game shall classify a player as travelling the wrong way on re-crossing a cleared checkpoint
   :id: REQ_WRONG_WAY_DETECT
   :status: draft
   :traces_to: US_WRONG_WAY_ALERT

   The game shall classify a player as travelling the wrong way at the moment
   that player crosses a checkpoint gate they have already cleared during the
   current lap, and shall end that classification at the moment they next clear
   the checkpoint gate they are expected to reach. Travelling the wrong way is
   therefore an event of the checkpoint order alone: no measurement of a car's
   heading or speed takes any part in it, so a car reversing on the spot or
   sliding sideways is never classified while it has crossed no gate.

.. req:: The game shall display a wrong-way warning naming the affected player while that classification holds
   :id: REQ_WRONG_WAY_DISPLAY
   :status: draft
   :traces_to: US_WRONG_WAY_ALERT

   The game shall show an on-screen warning that names which player is
   travelling the wrong way, from the moment that player is so classified
   until the moment they cease to be.

.. req:: The game shall suspend all car movement and race timing when either player requests a pause
   :id: REQ_PAUSE_REQUEST
   :status: draft
   :traces_to: US_PAUSE_RESUME

   The game shall leave the running state, hold every car's velocity at zero
   and stop advancing every race timer, in response to a pause request issued
   from either player's own devices.

.. req:: The game shall resume a suspended race with the listed race values unchanged
   :id: REQ_RESUME_STATE
   :status: draft
   :traces_to: US_PAUSE_RESUME

   The game shall restore, on leaving the suspended state, exactly these
   values as they stood at the moment of suspension and no others: each car's
   position, orientation and velocity, each player's credited lap count, and
   each player's next-expected-checkpoint index.

.. req:: The game shall begin a fresh race on a restart request from either player, whatever is on screen
   :id: REQ_RESTART_ANY_STATE
   :status: draft
   :traces_to: US_QUICK_RESTART

   The game shall enter the start of a fresh race in response to a restart
   request issued from either player's own devices, from each of the menu,
   running, suspended and finished states alike.

.. req:: The game shall reset both cars to the starting grid and clear all race progress on a fresh race
   :id: REQ_RESTART_CLEARS
   :status: draft
   :traces_to: US_QUICK_RESTART

   The game shall set both cars to their starting-grid positions and
   orientations, and set both players' credited lap counts and
   next-expected-checkpoint indices to zero, whenever a fresh race begins.

.. req:: The game shall emit an audible tone as each whole second of the start countdown elapses
   :id: REQ_COUNTDOWN_CUE
   :status: draft
   :traces_to: US_AUDIBLE_FEEDBACK

   The game shall play one tone of at least eighty milliseconds' duration
   within fifty milliseconds of each whole-second boundary of the start
   countdown.

.. req:: The game shall emit a higher-pitched audible tone when a player is credited a lap
   :id: REQ_LAP_CUE
   :status: draft
   :traces_to: US_AUDIBLE_FEEDBACK

   The game shall play one tone of at least eighty milliseconds' duration,
   whose fundamental frequency exceeds that of every tone the start countdown
   uses by at least one hundred hertz, within fifty milliseconds of a player's
   credited lap count increasing.

.. req:: The game shall draw a forward marker over the front third of each car body
   :id: REQ_CAR_NOSE
   :status: draft
   :traces_to: US_CAR_ORIENTATION

   The game shall give every car body one single uniform colour, and shall
   render over the forward third of that body, measured along the body's own
   long axis, a marker of one single uniform colour standing at a contrast
   ratio of at least 3.0 to 1 against that body colour, with no part of that
   marker colour appearing on the rear two thirds, a contrast ratio being the WCAG 2.1 quantity ``(L1 + 0.05) / (L2 +
   0.05)`` over the two relative luminances, greater over lesser.

.. req:: The game shall give each car's forward marker the same absolute orientation as that car's body
   :id: REQ_NOSE_ALIGNED
   :status: draft
   :traces_to: US_CAR_ORIENTATION

   The game shall hold every car's forward marker at the same absolute
   orientation as that car's body at every moment of a race, so the marker
   always lies over the front of the body. The marker follows the body's own
   facing and never the car's direction of travel, so a car sliding sideways or
   reversing still shows which way it is pointed rather than which way it
   moves.

.. req:: The game shall give each car's forward marker a minimum length along that car's long axis
   :id: REQ_NOSE_LEGIBLE
   :status: draft
   :traces_to: US_CAR_ORIENTATION

   The game shall give the forward marker of a given car a span, measured
   along that same car's long axis and nowhere extending beyond the body's own
   outline, of at least one third of that same car's body length along that
   axis. The bound is a proportion of the body rather than an absolute length,
   so it stays satisfiable for a car body of any size.

.. req:: The game shall separate the drivable surface, the ground beside it and the boundary by contrast ratio
   :id: REQ_SURFACE_CONTRAST
   :status: draft
   :traces_to: US_ARCADE_PRESENTATION

   The game shall give the drivable surface one single uniform base colour,
   the ground outside the circuit one single uniform colour, and the boundary
   drawn between them one single uniform colour, with each of the three pairs
   among those colours standing at a contrast ratio of at least 3.0 to 1. The
   base colour of a region is the colour it carries where nothing is drawn over
   it. Anything laid over a region — kerbs, lane lips, chevrons and the start
   line over the road, scatter and decoration over the ground — is not part of
   that region's base colour and is governed by its own requirements. The
   boundary is drawn; this requirement is what obliges it to exist. A contrast ratio is the WCAG 2.1 quantity ``(L1 + 0.05) / (L2
   + 0.05)`` over the two relative luminances, greater over lesser.

.. req:: The game shall draw the start line as a chequered band no other checkpoint uses
   :id: REQ_START_LINE_DISTINCT
   :status: draft
   :traces_to: US_ARCADE_PRESENTATION

   The game shall draw the checkpoint that begins a lap as a band of two
   alternating uniform colours, a pattern given to no other checkpoint, with
   each of those two colours standing at a contrast ratio of at least 3.0 to 1
   against the uniform colour of the drivable surface, a contrast ratio being the WCAG 2.1 quantity ``(L1 + 0.05) / (L2 +
   0.05)`` over the two relative luminances, greater over lesser.

.. req:: The game shall outline every car body against the drivable surface
   :id: REQ_CAR_SEPARATION
   :status: draft
   :traces_to: US_ARCADE_PRESENTATION

   The game shall draw around every car body a border at least one and a half
   world units wide in one single uniform colour, standing at a contrast ratio
   of at least 2.0 to 1 against the uniform colour of the drivable surface, a contrast ratio being the WCAG 2.1 quantity ``(L1 + 0.05) / (L2 +
   0.05)`` over the two relative luminances, greater over lesser,
   so a car of any chosen body colour stays separate from the surface beneath
   it. Every car's border carries that same one colour.

.. req:: The game shall draw an alternating kerb along both edges of the drivable surface
   :id: REQ_KERBS
   :status: draft
   :traces_to: US_ARCADE_PRESENTATION

   The game shall draw along each of the two edges of the drivable surface a
   band at least five world units wide running the whole way round the
   circuit, whose colour alternates between two uniform values every twenty to
   forty world units of arc length, where those two values stand at a contrast
   ratio of at least 3.0 to 1 against each other and each of them stands at a
   contrast ratio of at least 3.0 to 1 against the uniform colour of the
   drivable surface. No contrast is required between a kerb colour and the
   ground outside the circuit: demanding 3.0 to 1 from the kerb to both regions
   at once, while the two kerb colours also stand 3.0 to 1 apart, admits no
   solution at all, because the WCAG ratio is bounded above by 21 to 1 and
   those four constraints together force the track and the ground closer
   together than their own 3.0 to 1 floor allows. A contrast ratio is the WCAG
   2.1 quantity ``(L1 + 0.05) / (L2 + 0.05)`` over the two relative
   luminances, greater over lesser.

.. req:: The game shall advance the simulation in fixed steps independent of the rendering rate
   :id: REQ_FIXED_TIMESTEP
   :status: draft
   :traces_to: US_CONSISTENT_SPEED

   The game shall advance every part of the simulation that moves a car — the
   reading of control input, the motion model, the physics step, the checkpoint
   tests and the race clock — on a fixed step of one sixtieth of a second,
   taken independently of how often a frame is drawn, so that the ground a car
   covers in a given number of seconds does not vary with the rendering rate.

.. req:: The game shall display what to press to begin while no race is running
   :id: REQ_START_PROMPT
   :status: draft
   :traces_to: US_ROUND_PROMPTS

   The game shall show on screen, for as long as it is waiting to begin a race,
   a message naming both the keyboard key and the gamepad button that start
   one.

.. req:: The game shall name the winning player on screen once a race has ended
   :id: REQ_WINNER_ANNOUNCE
   :status: draft
   :traces_to: US_ROUND_PROMPTS

   The game shall show on screen, for as long as a finished race remains on
   screen, a message naming which of the two players won it together with what
   to press to begin another.

.. req:: The game shall separate every centre-screen message from the plate it is drawn on
   :id: REQ_OVERLAY_BLACK
   :status: draft
   :traces_to: US_ROUND_PROMPTS

   The game shall hold the text of every centre-screen message and the plate
   drawn behind that text at a contrast ratio of at least 7.0 to 1 against each
   other, a contrast ratio being the WCAG 2.1 quantity ``(L1 + 0.05) / (L2 +
   0.05)`` over the two relative luminances, greater over lesser. The plate may
   be partly transparent, so the floor binds the colour the plate composites to
   rather than the colour it is given, and holds wherever on the circuit the
   message happens to fall. The plate shall be the darker of the two, so that a
   message drawn over the mark on the ground reads as a panel laid across it
   rather than merging into it.

.. req:: The game shall draw each player's readout on a plate that contrasts with the readout text
   :id: REQ_PANEL_PLATE
   :status: draft
   :traces_to: US_ARCADE_PRESENTATION

   The game shall draw behind each player's lap and checkpoint readout a plate
   of one single uniform colour standing at a contrast ratio of at least 4.5 to
   1 against that readout's own text colour, for every colour a presenter may
   give that player, a contrast ratio being the WCAG 2.1 quantity ``(L1 + 0.05)
   / (L2 + 0.05)`` over the two relative luminances, greater over lesser. The
   plate is opaque: a partly transparent plate takes on the colour of whatever
   part of the circuit lies beneath it, and no such plate can hold a floor
   against a text colour that is itself unconstrained.

.. req:: The game shall place both cars on the starting grid before the countdown begins
   :id: REQ_RESET_BEFORE_COUNTDOWN
   :status: draft
   :traces_to: US_HEAD_TO_HEAD

   The game shall have returned both cars to their starting-grid positions and
   orientations, and their velocities to zero, before the first instant of the
   start countdown of a fresh race, so that no part of that countdown is spent
   with a car still standing or moving where the previous race left it.

.. req:: The game shall name the restart control in the message shown while a race is suspended
   :id: REQ_RESTART_LABELLED
   :status: draft
   :traces_to: US_ROUND_PROMPTS

   The game shall include, in the message shown while a race is suspended, both
   the keyboard key and the gamepad button that begin a fresh race, so a player
   holding only a gamepad can discover how to restart without reaching for the
   keyboard.

.. req:: The game shall obtain each car handling quantity from user-editable settings
   :id: REQ_HANDLING_SOURCE
   :status: draft
   :traces_to: US_TUNE_HANDLING

   The game shall read the value of top speed, of acceleration rate and of
   turn rate from the settings document, and shall use no value for those
   three quantities that was fixed when the game was built.

.. req:: The game shall apply an edited handling value to both cars within one second of it being saved
   :id: REQ_HANDLING_LIVE
   :status: draft
   :traces_to: US_TUNE_HANDLING

   The game shall use the newly saved value of top speed, of acceleration rate
   or of turn rate when computing both cars' motion no later than one second
   after that value is written to the settings document on disk.

.. req:: The game shall preserve all race progress across a settings reload
   :id: REQ_RELOAD_UNINTERRUPTED
   :status: draft
   :traces_to: US_TUNE_HANDLING

   The game shall leave each car's position, each car's orientation, each
   player's credited lap count and each player's next expected checkpoint
   index at the values they held immediately before it applies an edited
   setting to a race in progress.

.. req:: The game shall keep the last accepted settings when a saved settings document is invalid
   :id: REQ_SETTINGS_INVALID
   :status: draft
   :traces_to: US_TUNE_HANDLING

   The game shall continue to use every value of the most recently accepted
   settings record whenever a newly saved settings document cannot be parsed
   or carries any value outside the permitted range declared for that value.

.. req:: The game shall obtain the number of laps required to win from user-editable settings
   :id: REQ_LAPS_SOURCE
   :status: draft
   :traces_to: US_RACE_LENGTH

   The game shall read from the settings document the whole number of credited
   laps a player must reach in order to win, and shall accept only values of
   one or greater.

.. req:: The game shall apply an edited required-lap count only from the next race onwards
   :id: REQ_LAPS_DEFERRED
   :status: draft
   :traces_to: US_RACE_LENGTH

   The game shall continue to use, for the whole of a race already in
   progress, the required-lap count that was in force when that race started,
   and shall use an edited required-lap count from the next race that starts.

.. req:: The game shall obtain one car body colour per player from user-editable settings
   :id: REQ_COLOUR_SOURCE
   :status: draft
   :traces_to: US_CAR_COLOURS

   The game shall read from the settings document exactly two car body colour
   values, one bound to player one and one bound to player two, each expressed
   as three components in the range 0.0 to 1.0 inclusive.

.. req:: The game shall apply an edited car colour to that player's car within one second of it being saved
   :id: REQ_COLOUR_LIVE
   :status: draft
   :traces_to: US_CAR_COLOURS

   The game shall render a given player's car body in that player's newly
   saved colour value no later than one second after that value is written to
   the settings document on disk.

.. req:: The game shall draw each player's lap and checkpoint readout in that player's car colour
   :id: REQ_COLOUR_HUD
   :status: draft
   :traces_to: US_CAR_COLOURS

   The game shall render the text of the readout that shows a player's
   credited lap count and cleared checkpoint count using a colour value equal,
   component for component, to that player's car body colour value.

.. req:: The game shall draw the circuit in the two ubCode brand colours
   :id: REQ_BRAND_PALETTE
   :status: draft
   :traces_to: US_BRAND_PRESENCE

   The game shall give the drivable surface the ubCode brand ink, sRGB
   (0.110, 0.110, 0.110), and the boundary drawn between that surface and the
   ground the ubCode brand lime, sRGB (0.894, 1.000, 0.243). Those two values
   are the ink and the lime of the published ubCode product mark and are not
   free to drift. Every contrast floor the other presentation requirements set
   continues to bind, so this requirement constrains which colours are used, not
   whether those floors are met.

.. req:: The game shall draw the useblocks mark on the ground inside the circuit
   :id: REQ_BRAND_LOGO
   :status: draft
   :traces_to: US_BRAND_PRESENCE

   The game shall draw, on the ground enclosed by the circuit and for the whole
   of every race, the useblocks mark: four blocks set around an empty centre
   like the blades of a pinwheel, an upright block on the left and on the right
   and a level block above and below, each block touching the two beside it at
   one corner only, with the mark's top-left and bottom-right corners cut away
   on a slant so that a half turn leaves the mark unchanged, in the proportions
   of the published useblocks mark, all four in the brand lime at a contrast
   ratio of at least 3.0 to 1 against the ground they are drawn on. The mark
   takes no part in collision and no car is ever obstructed by it.
