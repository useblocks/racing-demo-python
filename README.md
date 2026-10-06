# TopDown Racing Showcase (Python)

A two-player local racing game in Python (pygame-ce + pymunk), specified end to
end with ubCode traceability. It is the Python twin of
[useblocks/racing-demo](https://github.com/useblocks/racing-demo): the same user
stories, the same requirements and the same trace, with the code and test layer
written in Python, plus an AI review gate that checks the quality of every user
story and requirement.

The game is the excuse. The point is the **trace**: every user story decomposes
into requirements, every requirement is provably implemented *and* verified, and
every story and requirement has been reviewed against written quality criteria.
The implementation and test needs live as one-line comments in the source
itself, so they cannot drift out of step with the code.

## Getting started

You need:

- [uv](https://docs.astral.sh/uv/getting-started/installation/), the Python
  package manager. It installs the right Python version for you.
- [VS Code](https://code.visualstudio.com/) with the ubCode extension

```bash
uv sync                 # install Python and every dependency into .venv
uv run racing-demo      # play the game
uv run pytest           # run the tests
uv run ruff check .     # lint
```

| | Player one | Player two |
|---|---|---|
| Drive | `W` `A` `S` `D` | arrow keys |
| Gamepad | first connected pad | second connected pad |

| Action | Keyboard | Gamepad |
|---|---|---|
| Start a round | `Space` | `A` |
| Pause / resume | `Esc` | `Start` |
| New race | `R` | `Select` / `Back` |

While the game runs, edit [assets/config/game.toml](assets/config/game.toml) and
save: top speed, acceleration, turn rate and the car colours change at once, the
lap count from the next race on. A file with a mistake in it is rejected whole,
and the game keeps the last good settings.

## The specification

The spec is a single stream authored in `specs/`, built by `ubc` into a needs
graph.

| Type | Prefix | Where it lives | Links up via |
|---|---|---|---|
| User story | `US_` | `specs/user_stories.rst` | — |
| Requirement | `REQ_` | `specs/requirements.rst` | `traces_to` a user story |
| Implementation | `IMPL_` | a comment in `src/racing_demo/*.py` | `implements` a requirement |
| Test | `TEST_` | a comment in `tests/*.py` | `verifies` a requirement |

Stories and requirements are ordinary RST directives. The lower two arms of the V
are different: **the comment *is* the need.**

```python
# @need:Decide what a gate entry does to a player's progress, IMPL_LEDGER_GATE_ENTRY, impl, [REQ_BACKWARD_CROSSING, REQ_CHECKPOINT_SEQUENCE, REQ_LAP_CREDIT]
def on_gate_entry(self, gate_index: int, gate_count: int) -> GateOutcome: ...
```

```python
# @need:The race ends the moment a player reaches the required laps, TEST_RACE_ENDS_ON_WIN, test, [REQ_WIN_DECLARED]
def test_the_race_ends_the_moment_a_player_reaches_the_required_laps(): ...
```

`specs/implementations.rst` and `specs/tests.rst` contain nothing but a
`.. src-trace::` directive that harvests those markers. There is no hand-written
directive anywhere that can go stale.

House rules:

- Ids match `^[A-Z]+_[A-Z][A-Z0-9_]*$`.
- One `impl` / `test` need per coherent unit of code, listing **every**
  requirement it covers. Not one per requirement.
- Every requirement must have at least one incoming `implements` **and** one
  incoming `verifies`, or the coverage gate fails.
- Every user story and requirement must carry a fresh, passing review verdict,
  or the quality gate fails.

All of this — types, links, codelinks, stages, gates and quality criteria — is
configured in `ubproject.toml`.

## Quality analysis

The trace gates check that the links **exist**. The quality gate checks the
**substance**: is each user story and requirement actually well written?

Each reviewed type has a criteria pack under `quality/`. A reviewer scores every
criterion 0 (fails), 1 (partly) or 2 (fully meets), with a reason, and a
suggestion whenever the score is below 2.

| Requirements — [quality/requirement.toml](quality/requirement.toml) | User stories — [quality/feat.toml](quality/feat.toml) |
|---|---|
| **parent_fit** — really addresses the user story it traces to | **parent_fit** — really addresses its parent (a root story passes by default) |
| **atomicity** — exactly one obligation, not several joined by "and" | **single_user_capability** — exactly one thing a user can do |
| **verifiability** — a concrete test could confirm it, no vague adjectives | **user_observable** — a user sees it without reading code or logs |
| **unambiguity** — exactly one valid reading | **no_mechanism_leak** — names no class, module or technology |
| **comprehensibility** — understandable on its own | **naming_clarity** — words a non-programmer could confirm |
| **feasibility** — buildable, contradicts nothing else | |

`parent_fit` has a floor of 1 (`[quality.required]` in `ubproject.toml`): a
need that does not address its parent fails the gate whatever its other scores.
The other criteria are recorded, shown and discussed, but do not block.

Reviews are run by an AI agent through the `review-requirement` and
`review-feat` skills, and submitted with `ubc agent verdict-submit`. That
command stamps two fingerprints into the verdict: one of the need as it was
reviewed, one of the criteria pack it was judged against. Change either and the
verdict reads **outdated** until the need is reviewed again. Verdicts live in
`.pharaoh/verdicts/` — read them, they are where the suggestions are, but never
write there by hand: a hand-written verdict counts as outdated forever. Run a
review in a context separate from the one that authored the need, so no author
grades its own work.

```bash
ubc agent verdict-check -p .                   # which needs lack a fresh, passing review
ubc agent review-brief req -p .                # what a reviewer of requirements is given
ubc agent release-check --with-verdicts -p .   # trace gaps and quality in one gate
```

## Building the spec

```bash
ubc build             # regenerate needs.json
ubc check             # lint the needs graph
ubc agent gaps -p .   # every open trace or review gap
ubc build html        # build the HTML site into _build/html
```

## The ubCode extension

Open this folder in VS Code with the ubCode extension installed. It reads
`ubproject.toml` and gives you live diagnostics on needs, id completion,
go-to-definition and find-references across trace links — including into the
one-line markers in the Python source. `ubc check` is the same lint from the
terminal.

## Working with Pharaoh

Pharaoh is part of the ubCode extension. It adds two views:

- **Pharaoh Gaps** — shows the gaps in the trace: the objects that are still
  missing, such as a requirement with no implementation, no test or no review.
- **Pharaoh Workflows** — lets a guided AI agent build those missing objects, or
  take a completely new intent all the way down the V, with an independent
  review of every story and requirement it writes.

You pick the next step — the engine picks the correct skills, from the state of
the graph and your working tree.

### Try it

Open the Pharaoh Workflows view, capture the intent

> I want a race timer on the top of the screen

and just go with the flow. The agent walks you from user story to requirements,
implementation and tests, one step at a time, and has each new story and
requirement reviewed before it moves on.

Recommended model for good results and a fast flow: **Opus 5.5 Mid (200k)**.

## Ideas to try

- Capture your own intent: a best-lap readout, a boost pad, a lap timer per
  player. Read the review verdicts the agent produces and rework a requirement
  until it scores 2 on every criterion.
- Weaken a requirement on purpose (add "quickly" or "where appropriate") and
  have it re-reviewed. Watch `verifiability` and `unambiguity` drop.
- Make the gate stricter: add `verifiability = 2` under `[quality.required]` and
  run `ubc agent verdict-check -p .`. Which requirements would no longer pass?
- Break a test, or delete a `# @need:` marker, and see which gate notices.

## Layout

```
specs/              the specification (stories, requirements, trace aggregators)
src/racing_demo/    game source — carries the IMPL_ markers
tests/              tests — carry the TEST_ markers
quality/            review criteria, one pack per reviewed need type
.pharaoh/verdicts/  the recorded review verdicts, one per story and requirement
assets/config/      game.toml, the live-tunable settings document
ubproject.toml      ubCode project: need types, links, codelinks, workflow, quality
pyproject.toml      Python project: dependencies, entry point, pytest and ruff
```

Inside `src/racing_demo/`, every rule is a plain function over plain state —
`ledger.py` for laps, `director.py` for the race states, `tuning.py` for the
settings — so the tests run without a window. `session.py` runs those rules in
one fixed order on every simulation step, and `app.py` is the thin pygame shell
around it.
