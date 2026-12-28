# Phase 6: The optimization loop

**Entry:** a ranked candidate list (phase 5) and a working harness (phase 4).

**First choose the way.** More than a handful of ideas, or ideas that one card can judge (kernels, sums, transfers, a
step's own work): the staged campaign, `../staged-campaign.md`, not this page. This page is for the few settings that
only a whole server can judge (chunk size, memory limits, cache release, scheduler), one change per boot.

**Goal:** turn candidates into proven, serving improvements, fast, without trading away quality: the largest gains
first, and what is proven is switched on.

## For each candidate, in rank order

1. **Upstream row.** Sweep (`01-upstream.md`), then name the overlap-table rows it touches. If upstream measured it on equivalent hardware and
   documents it in use: install on correctness and stability, measure for the record (skip to step 6).
2. **Rule and prediction before data.** Write the amendment (`../testing-method.md` section 2): arms, lines,
   predictions with their basis, the "never met a server" list.
3. **Default-off switch.** The new path behind an environment switch, off by default; the off path proven unchanged
   (identity against the accepted capture with the switch off). The engine change lives as a kit (`kit/<NAME>/`:
   `apply.sh`, `rollback.sh`, `MANIFEST` with base and new sha256 of every file), applied only to the build's own tree
   while nothing serves from it, and to BOTH the installed site-packages and the source tree if the engine imports one
   and the build keeps the other.
4. **CPU tests through the real entry point.** Test the code path the server runs (the scheduler's real loop, the
   loader the engine calls, the API server's renderer), not a helper beside it. Expected values from arithmetic, a
   specification or a real observation, never recorded from the code under test. Certify the kit's new log lines
   against every pattern of the driver.
5. **Small-machine rehearsal** if one exists: does it boot, does it log what the checks read, does it keep identity
   inside one boot, which way does speed move. It reorders the big window; it proves nothing.
6. **The window.** `off` (this window's reference), then one boot per variant on the test port, each judged against
   `off`'s same cells; a failed boot is stopped and the chain goes on; the way back by the pair rule.
7. **Adopt.** A variant that passed alone joins an `adopt` boot with every other passing variant; adopt passes -> the
   window ends serving that configuration, the record is rewritten, the docs updated in one commit (README figures,
   measurements, changelog, lever table, AGENTS section 0). Rounding-moving variants are judged by their closeness
   lines and are never part of an identity adopt.
8. **Record wins and losses** with numbers in the lever table and the result amendment. A loss recorded saves the next
   session from re-proposing it.

## Automation

`scripts/hill_climb.py` runs steps 2 and 6 to 8 as a loop: it writes each candidate's amendment before its data
(`rule`), runs one change against a same-run reference (`step`), and adopts the passing set together (`adopt`). Steps
1, 3, 4 and 5 (the upstream row, the switch and kit, the CPU tests, the small-machine rehearsal) are still yours for
each candidate before it enters the ladder. Its design and gates: `../hill-climb-loop.md`.

## Pace

- Batch variants that are ready into one window; do not hold a ready variant for one that is hours away.
- Use the small test machine and CPU helpers in parallel (within the owner's number), the big machine for windows.
- A failed or inconclusive round is the next hypothesis: name the cause, fix the cause (often the probe or the judge,
  not the change), run again next window. No round limit. No new gate for each failure.
- A test exists to decide something. Do not re-prove a known result window after window; once a lever is decided,
  record it and move to the next. Search for the next lever (phase 9) rather than re-measuring the last one more
  precisely.
- With a standing install permission, install what passes in the order that avoids redoing work: changes that touch
  the same files are built on the base they will install over, and the change that replaces most files goes last.
- A variant that is not a change of the serving build (another precision, layout, engine, an extra card) is its own
  build in its own tree or repository, with its own launch option; production is checkpointed before any install.
- Mid-campaign, NOTHING changes in what serves outside a window: a change of kit, profile, switch, slots or memory
  limit is a new amendment and makes the serving record stale.

## Regression watch

If the serving build becomes slower or wrong (a user notices, or the regression cell fails), stop routing work to it
until its owner reports it fixed WITH a measured speed; a message that a window closed is not that report. Then find
which change did it from the record of what was installed when.

## Writes

Per window: the before-data amendment, the result amendment, the lever table rows, `BUILD-STATE.md` (what serves now,
from which record), the changelog.

## Gate

There is no gate out of this phase: it repeats. Go to the staged campaign when the candidates are kernels or many, to
phase 8 at the review points, to phase 9 when what is left on the ranked list cannot be shown in a server and one card
cannot judge it either.
