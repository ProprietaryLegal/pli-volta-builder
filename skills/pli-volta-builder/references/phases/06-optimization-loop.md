# Phase 6: One change a launch

**Entry:** a ranked list (phase 5) and a working harness (phase 4).

**Only for settings that a whole server alone can judge:** chunk size, memory limits, cache release, scheduler, numbers of
slots. Kernels, sums, transfers and a step's own work go through `../staged-campaign.md`: a card or a recorded pass shows
0.3 % of them in a minute, and a pair of launches takes every card for half an hour and cannot see less than about one
percent.

## For each setting, in rank order

1. **What others measured** (`01-upstream.md`). On equivalent hardware and in use there: install it on correctness and
   stability, measure it for the record.
2. **Rule and prediction before the data** (`../testing-method.md`, section 1).
3. **One setting, a switch of its own,** off by default; the off path gives the accepted answers. Engine changes lie as
   commits in the build's own tree.
4. **By turns with the standing configuration,** on the test port:
   `by_turns.py run --old 'bash measure.sh old.env' --new 'bash measure.sh new.env' --figures REGEX --same REGEX` starts
   them in changing order; your script starts the server, runs the cells, prints the figures and stops it. Judge the
   answers (`identity_judge.py`, or `closeness_judge.py` for what moves rounding) and the memory beside the speed.
5. **What passed alone goes together into one launch,** for two changes that each win can lose together. Then the full check
   and the serving port.
6. **Write down wins and losses** with their figures. A loss that is recorded saves the next session from proposing it.

A setting that won on one layout can lose on another, and one that takes the last megabytes loses on the longest chat: fill
every slot before you adopt it.

## Pace

- Batch what is ready; do not hold it for one that is hours away.
- A failed or inconclusive round is the next hypothesis: name the cause and repair it, often the probe or the judge and not
  the change. No new gate for each failure.
- What is decided is not measured again. Outside such a test **nothing** changes in what serves.

**If the serving build becomes slower or wrong,** stop sending work to it until its owner reports it repaired *with a measured
speed*. Then find the change from the record of what was installed when.

**Writes:** the rule and its result, the rows of the table of switches, `BUILD-STATE.md` (what serves now).
**Gate:** none; it repeats. To phase 8 at the review points, to phase 9 when the list runs dry.
