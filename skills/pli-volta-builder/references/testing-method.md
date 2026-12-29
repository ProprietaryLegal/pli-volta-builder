# Testing method

How a change is judged on a serving build of old cards. The scripts named here are in `scripts/`; the rules behind the
method are in `standing-rules.md`, the failures that shaped it in `lessons.md`.

**Three places to judge a change.** A kernel's answers: the judge of `kernel-tests.md`. What one card can show (a
kernel, a sum, a transfer, a step's own work): a whole replayed layer on one card, and the server only together with
everything else, `staged-campaign.md`. What only a running server can show (chunk size, memory limits, scheduler,
caches): a window, one change a launch, sections 1, 2 and 9 here. The other sections hold for both.

## Contents
1. The window · 2. The amendment (rule before data) · 3. The checks every serving candidate passes · 4. Identity,
closeness and what reference to use · 5. Speed: bands, ABBA, the same window · 6. Memory: the rehearsal · 7. Shaping
tests on the workload · 8. The small test machine · 9. Adopting: alone, then together · 10. The serving record and the
pair rule

## 1. The window

A window is one planned outage of the test port (and of serving, when there is one machine): stop what serves, boot
arms one at a time on the TEST port, judge each by its written lines, return to serving. One change per boot. Every
arm is compared with the window's own reference boot (`off`: the same engine with every new switch off), never with an
earlier window's figure, so that power, drift and the wobble between boots cancel. A script drives it
(`scripts/window_driver.sh`), with phases, exit codes and one result line per phase, chained by a short
`chain_<name>.sh` that always ends either serving again or saying exactly what does NOT serve and which commands may
follow.

## 2. The amendment (rule before data)

Before a window, append an amendment to the plan (`templates/PLAN.md`), with `date -u`:

    **Amendment N (YYYY-MM-DDTHH:MMZ, before its data): <window tag>: <what it tests>.**
    - WHY NOW: the size of the gain (from the time budget) and what is ready.
    - THE ARMS: each boot, its switches and values, one change per boot, the reference boot.
    - THE LINES: per arm, each acceptance line with its number, its judge (script and arguments) and what PASS,
      FAIL and INCONCLUSIVE mean. A missing cell is INCONCLUSIVE.
    - PREDICTED: the expected figure for each line, with its basis.
    - NEVER MET A SERVER: every piece (kit, switch, tool, pattern) that has not run against a real server, and what
      its failure does (stops the window, or ends one arm and the chain goes on).
    - ADOPTION: what passing means (adoptable by a later `adopt` boot, or adopted now).

After it a result amendment: MEASURED figures with their conditions, each line PASS, FAIL or INCONCLUSIVE, each
prediction held or wrong (keep the wrong ones), what has now met a server, the next step.

## 3. The checks every serving candidate passes

- **Boot:** health, no traceback, the expected number of workers each logging its sizing line, everything where it was
  planned to lie (for example all experts on cards and none left in host memory), the memory limit logged by every
  worker, no fallback path taken (for example the drafter not disabled).
- **Identity** to the accepted capture, for any change that should not move rounding: the long public prompts, token
  for token (`identity_judge.py`).
- **The memory rehearsal** of section 6, under the written line, with no out-of-memory line (`mem_sampler.py judge`).
- **A regression cell:** one short and one long request, timed, against the same window's `off` boot.
- **Repeatability:** each chat alone answers the same twice, and again as the tenth request after others; several
  together answer as each does alone. A buffer that keeps something of the last request shows itself only so.

## 4. Identity, closeness and what reference to use

**Make each judge fail first, and make each test show that it saw something.** Give a judge an answer spoiled on
purpose (a token removed, the changed part switched off) and require FAIL; one that passes cannot see the change, and
its PASS is INCONCLUSIVE. Print how much was compared: answers that are no error page, words that are not zero, keys
that were expected. What has passed for nothing in our campaigns is in `kernel-tests.md`. A lossy change to attention
or the cache also needs a planted needle: random or easy text hides the loss.

**Is the change really in it?** A comparison by a flag that the running path never reads compares the old with the
old: two arms of equal speed and equal answers prove nothing until the log shows the new path at work (`switches.py
said`).

- **Identity** (`identity_judge.py`): equal length, equal ids, the same prompt digest and finish reason, the full key
  set. For every change that claims not to move arithmetic (a scheduler, a cache, a release threshold, a kernel with
  the same order of sums).
- **Closeness** (`closeness_judge.py`): the first divergence, the reference's margin at it, the mean |dlogprob| before
  it. For a change that moves rounding (another order of sums, another chunk cut, another split over cards). The
  thresholds are written before the data, and the reference itself must be able to reach them: a line copied from
  another layout can be impossible by construction.
- **Which reference.** The build that served before answers "did we break anything users had?"; the accepted capture
  answers "has anything slipped?"; a reference in the best arithmetic there is answers "how true is it?". One taken in
  the OLD arithmetic cannot judge a change that moves arithmetic on purpose: the arm parts early and the line stays
  INCONCLUSIVE forever. Take one in the arm's own arithmetic on a layout that holds everything, or feed the same
  history to both and compare the next-token decisions (NLL, top-1, margin) at fixed positions across the whole
  answer, near chunk cuts, tool calls and the end.
- **Near-ties.** Where two candidates' logits differ by a rounding step, another token is no bug. Trace each
  divergence's margin before you call it one.
- **Two builds with the same weights lie apart too: measure that first.** Two of ours with the same experts and other
  kernels were 0.035 apart (mean KL of the next token), when the whole distance to the full model was 0.052 to 0.055
  (MEASURED): two thirds of what looked like the price of smaller weights was rounding. So compare on one commit, with
  that distance beside the result, on many texts, and by answers the model writes: a text it knows by heart (a
  statute, a library's source) jumps by whole nats from rounding alone.

## 5. Speed: bands, ABBA, the same window

- **What a launch can show** is the spread of the unchanged build between two runs in the same window (`speed_band.py
  band`). A difference inside it is no verdict in either direction. On the twelve-card build a round repeated within
  0.6 % between two launches, and two runs of a bench cell differed by 1 to 3 %. A cell with a spread of 20 % (writing
  at 128K, once) decides nothing until the reason is found.
- **What is smaller is shown on a card,** old and new in turn in one process (`speed_band.py laps`;
  `kernel-building.md`, "Timing it"), not by more launches. No percentage exists below which a gain that was shown is
  refused.
- **Inside one server** a switch that can be turned while it runs is judged in blocks, off on on off off on on off,
  the same requests in each (`speed_band.py blocks`). Between two launches: ABBA order (`speed_band.py abba`).
- Report ms per round beside tok/s: tokens a round vary with the text when a drafter is on. A change that moves the
  drafter's guesses is judged by the number of rounds for the same text too (`staged-campaign.md`, stage 5).
- One untimed request after each boot, for the first one compiles or tunes kernels. The same power limit and clocks
  for every arm.
- Quiet processors during arms: no builds, no compiles, no other session's jobs. List the processes on every card
  before and after each arm; a foreign one makes it INCONCLUSIVE, also when it only slowed the reference.

## 6. Memory: the rehearsal

Grow one chat per slot to the context users reach (the long tail, not the average), send the turns they send, sample
every card through the whole run (`mem_sampler.py sample`, then `judge` against the line written before). The stage
that holds the head and the drafter, or the most layers, is usually fullest. A peak "within the sampler's resolution"
is no saving. A rehearsal that stops at half the longest real context leaves the top half untested: say so.

## 7. Shaping tests on the workload

- **From the workload's measured shape** (aggregates only, phase 0): prompt lengths at the median, the 90th percentile
  and the maximum; new tokens a turn; generated tokens a task, reasoning included; how often one, two or more requests
  run at once; how often a request begins with the whole of the one before.
- **A cell for each:** a first read at the common size, turns of the common and the 90th-percentile size on a grown
  chat, a turn beside another chat's long read, writing at short and long context, all slots grown at once. Every turn
  is a prefix hit in the server's log; one that was read cold is not a turn (INCONCLUSIVE).
- **Writing by kind of text** (code, structured output, prose, chat, the owner's field): how many guesses of a drafter
  are accepted, and so tok/s, depends on it.
- **Public text** of those lengths wherever prompts, captures or logs will be shared. The measurement that claims the
  owner's workload replays the owner's real requests on the owner's machines, through the client the owner uses, in
  their real order, and its receipts stay there.

## 8. The small test machine

A smaller machine (four cards, a reduced layout, compressed weights) is where a new piece first meets a server: it
boots, logs what the checks read, keeps its answers inside one boot, shows the direction of a change in speed. It
never gives a verdict for the big build; it changes the order and the content of the big window, for a variant that
fails there is repaired before it costs a stop of the serving build. Keep it busy.

## 9. Adopting: alone, then together

**In a staged campaign** a switch is proven alone on a card, merged at once, and the whole list is launched together:
first only what may move the last bit, then everything, and the greedy answers of the two must be equal word for word
(`staged-campaign.md`, stage 5).

**In windows** a change that passed every line alone is adoptable. It is adopted by an `adopt` boot, every adoptable
change on together, judged against the same window's `off` cells: every accepted capture identical (or the closeness
lines of a rounding change, which is never part of an identity adopt), the boot checks, the rehearsal under the line,
every reading rate at or above `off`'s, small turns and one-request writing no more than a few percent worse, every
cell present. It passes: the window ends serving that configuration and records it. If not, the window returns to what
it started from.

## 10. The serving record and the pair rule

The full check runs only on the test port. On PASS it stops its arm and writes the serving record (`serving_record.py
write`): a fingerprint of the kit, profile (without its port line), switches, slot count and memory limit. The serving
boot on the public port sends no request and boots only on a matching record. Any change makes the record stale and
the full check owed. So a user's request never reaches a server that is still being judged, and never fails a check.
