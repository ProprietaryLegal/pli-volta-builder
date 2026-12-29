# Phase 6: One change a launch

**Entry:** a ranked list (phase 5) and a working harness (phase 4).

**First choose the way.** More than a handful of ideas, or ideas that one card can judge (kernels, sums, transfers, a
step's own work): the staged campaign, `../staged-campaign.md`, not this page. This page is for the few settings that
only a whole server can judge: chunk size, memory limits, cache release, scheduler. One step is two to four
launches (old, new, new, old), about half an hour to an hour with every card, and it cannot see less than about one
percent.

## For each candidate, in rank order

1. **Upstream row.** Sweep (`01-upstream.md`), then name the rows it touches. If upstream measured it on equivalent
   hardware and documents it in use: install it on correctness and stability, measure it for the record (go to step
   6).
2. **Rule and prediction before data.** Write the amendment (`../testing-method.md`, section 2): arms, lines,
   predictions with their basis, the list of what has never met a server.
3. **A switch that is off by default,** the off path proven unchanged against the accepted answers. An engine change
   lives as a kit (`kit/<NAME>/`: `apply.sh`, `rollback.sh`, `MANIFEST` with old and new sha256 of every file),
   applied only to the build's own tree while nothing serves from it, and to both the installed packages and the
   source tree if the engine imports one and the build keeps the other.
4. **Processor tests through the real entry point:** the scheduler's real loop, the loader the engine calls, the API
   server's renderer, not a helper beside it. Expected values from arithmetic, a specification or a real observation.
   Run the kit's new log lines through every pattern of the driver.
5. **A rehearsal on a small machine,** if there is one: does it boot, does it log what the checks read, does it keep
   its answers inside one boot. It reorders the big window; it proves nothing.
6. **The window.** `off` first (this window's reference), then one boot for each candidate on the test port, judged
   against `off`'s same cells. A failed boot is stopped and the chain goes on; the way back by the pair rule.
7. **Adopt.** What passed alone goes together into one boot, against a reference of the same run, for two changes that
   each win can lose together. It passes: the window ends serving that configuration, the record is written anew, and
   the documents follow in one commit. Changes that move rounding are judged by their closeness lines and never as
   equal answers.
8. **Record wins and losses** with numbers. A loss recorded saves the next session from proposing it again.

## The loop: `scripts/hill_climb.py`

It does steps 2 and 6 to 8 and can be stopped and resumed at any moment; its page lists its gates and the format of
its settings. Steps 1, 3, 4 and 5 are yours, before a candidate enters its list.

1. Write `climb.json`: the standing configuration, the metrics with their units a task (`../workload-weighting.md`),
   the keys that are the owner's, the candidates in rank order, each with one setting, a reason and a prediction.
2. Write the command that measures one arm on your server: it boots the arm on the **test port**, runs the cells,
   judges the answers with `identity_judge.py` (or `closeness_judge.py` for a candidate marked `"exact": false`),
   samples memory, stops the arm and prints one JSON line. Where a boot is dear use `"order": "AB"`, both passes
   inside one boot, and `bands` from phase 4's two equal runs.
3. `hill_climb.py init DIR climb.json`; then `rule DIR` and `step DIR` in turn, until EXHAUSTED or WAITING-OWNER; then
   `adopt DIR`. If that ends INCONCLUSIVE (somebody else's traffic, an arm that would not stop), run it again.
4. After ADOPTED update the serving record by the full check on the test port, and the build's documents. The loop
   does not touch what serves.

It is a search and no service for measuring again: a candidate runs once on a base, and a decided one comes back only
with a `retry_reason`. Whether a change that moves rounding is acceptable at all, whether to stop a server that others
use, which power limit to run, whether to download something: those stay with the owner.

## Pace

- Batch what is ready into one window; do not hold it for one that is hours away. Changes to the same files are built
  on the base they will install over, and the one that replaces most files goes last.
- A failed or inconclusive round is the next hypothesis: name the cause and repair it (often the probe or the judge,
  not the change). No limit of rounds, and no new gate for each failure.
- A test exists to decide something. Once a setting is decided, look for the next one (phase 9) rather than for more
  decimal places.
- Another precision, layout, engine or an extra card is its own build in its own tree, with its own launch option.
- Outside a window **nothing** changes in what serves: a change of kit, profile, switch, slots or memory limit is a
  new amendment and makes the serving record stale.

**If the serving build becomes slower or wrong,** stop sending work to it until its owner reports it repaired *with a
measured speed*; that a window closed is no such report. Then find the change from the record of what was installed
when.

**Writes:** the amendment before the data and the one with the result, the rows of the table of switches,
`BUILD-STATE.md` (what serves now, from which record), the changelog.

**Gate:** none; it repeats. Go to the staged campaign when the candidates are kernels or many, to phase 8 at the
review points, to phase 9 when what is left can be shown neither in a server nor on one card.
