"""TopDown Racing Showcase — a two-player local racing game.

Every rule that decides anything lives in a plain function that takes state
and returns state, with no window, no audio device and no game loop needed to
exercise it. `session.py` strings those rules together into one fixed
simulation step, and `app.py` is the thin pygame shell around it that reads the
devices, runs the steps and paints the result.
"""

import os

# pygame greets every import with a banner; the game and its tests do not need it.
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

#: The simulation advances in steps of this length, whatever the frame rate.
SIM_HZ = 60.0

#: Radius of a car's collision disc, in world units.
CAR_RADIUS = 14.0

#: Car body dimensions, in world units.
CAR_LENGTH = 34.0
CAR_WIDTH = 21.0
