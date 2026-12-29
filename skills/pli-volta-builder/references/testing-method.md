# Testing method

How a change is judged on a serving build of old cards, where one card or one recorded pass cannot judge it: chunk size,
memory limits, scheduler, caches, and the whole list at the end. A kernel's answers: `kernel-tests.md`. A kernel's time:
`kernel-building.md`, "Timing it". The scripts are in `scripts/`, the failures that shaped the method in `lessons.md`.

## Contents
1. The rule before the data · 2. The checks every serving candidate passes · 3. Equality, closeness and what to compare
with · 4. Quality of the whole · 5. Speed · 6. Memory: the rehearsal · 7. Tests in the shape of the workload · 8. A
smaller test machine · 9. Before the public port

## 1. The rule before the data

A change that needs the whole server gets a stop of the test port: the arms start one at a time, each with **one change**,
and each is compared with the same session's own reference start (every new switch off), never with an earlier day's
figure. Before it, with `date -u`, one paragraph in the plan (`templates/PLAN.md`): why now and what it is worth; each
arm with its switches; for each line its number, its judge and what PASS, FAIL and INCONCLUSIVE mean (a missing cell is
INCONCLUSIVE); the prediction with its basis; every piece that has never met a real server, and what its failure stops.
After it the figures with their conditions, each line, each prediction held or wrong. The wrong ones stay.

## 2. The checks every serving candidate passes

- **Start:** healthy, no traceback, every worker's sizing line, everything where it was planned to lie, no fallback path
  taken (the drafter not switched off, for example).
- **Behaviour:** `server_checks.py`: a chat alone answers the same twice, and again as the tenth request after others;
  several together answer as each does alone; a caller who hangs up; stops; every length.
- **Equality** to the accepted answers for any change that should not move rounding: the long public prompts, token for
  token (`identity_judge.py`).
- **Memory:** section 6. **Speed:** one short and one long request beside the reference start.

## 3. Equality, closeness and what to compare with

**Each judge fails first.** Give it an answer spoiled on purpose (a token removed, the changed part switched off); one that
passes cannot see the change. Print how much was compared. A lossy change to attention or the cache also needs a planted
needle: random or easy text hides the loss. **Is the change really in it?** Two arms of equal speed and equal answers prove
nothing until the log shows the new path at work (`switches.py said`).

- **Equality** (`identity_judge.py`): equal length, equal ids, the same prompt digest and finish reason, the full set of
  keys. For every change that claims not to move arithmetic.
- **Closeness** (`closeness_judge.py`): the first divergence, the reference's margin at it, the mean |dlogprob| before it.
  For a change that moves rounding (another order of sums, another chunk cut, another split over cards). The thresholds are
  written before the data, and the reference itself must be able to reach them.
- **Which reference.** The build that served before answers "did we break anything users had?"; the accepted answers "has
  anything slipped?"; a reference in the best arithmetic there is "how true is it?". One in the OLD arithmetic cannot judge
  a change that moves arithmetic on purpose. Take one in the arm's own arithmetic on a layout that holds everything, or
  feed the same history to both and compare the next-token decisions (NLL, top-1, margin) at fixed positions across the
  whole answer.
- **Near-ties.** Where two words' scores differ by a rounding step, another word is no bug. Trace each divergence's margin
  before you call it one.

## 4. Quality of the whole

- **Two builds with the same weights lie apart too: measure that first.** Two of ours with the same experts and other
  kernels were 0.035 apart (mean KL of the next token), when the whole distance to the full model was 0.052 to 0.055
  (MEASURED): two thirds of what looked like the price of smaller weights was rounding. So compare on one commit, with that
  distance beside the result, on many texts, and by answers the model writes: a text it knows by heart jumps by whole nats
  from rounding alone.
- Scores on public question sets, against the original model with the same settings; the sets, the number of questions and
  the spread between two runs of one model are named.
- **A rule that says no to a finished build is neither bent nor repeated until it says yes.** One of ours refused a build
  because one long text of eight had come out farther from the full model; twelve long texts then showed a small and real
  loss, +0.0006 nat a token. It went in for the speed by the owner's decision, and the refusal, the loss and the decision
  stand on its page.

## 5. Speed

- **What a start can show** is the spread of the unchanged build between two starts: a round repeated within 0.6 % on
  twelve cards, two runs of a bench cell within 1 to 3 %. A difference inside it is no verdict in either direction. What is
  smaller is shown on a card or in a pass, by turns.
- **By turns also with whole servers:**
  `by_turns.py run --old 'bash measure.sh old.env' --new 'bash measure.sh new.env' --figures REGEX`, where your script
  starts the server, times it, prints its figures and stops it.
- **Milliseconds a round beside tokens a second:** with a drafter the tokens a round vary with the text. A change that
  moves the guesses is judged by the number of rounds for the same text too.
- One untimed request after each start. The same power limit and clocks for every arm. No builds, compiles or other jobs
  meanwhile; a foreign process on a card makes the arm INCONCLUSIVE.

## 6. Memory: the rehearsal

Grow one chat per slot to the length users reach (the long tail, not the average), send the turns they send, and sample
every card through the whole run (the command is in `at-the-cards.md`, "Whole launches"). The largest value of each card
stays under the line that was written before, and no worker reports that memory ran out. The stage that holds the head and
the drafter, or the most layers, is usually fullest. A rehearsal that stops at half the longest real length leaves the top
half untested: say so.

## 7. Tests in the shape of the workload

- **From the workload's measured shape** (aggregates only, phase 0): prompt lengths at the median, the 90th percentile and
  the maximum; new tokens a turn; generated tokens a task, reasoning included; how many write at once.
- **A cell for each:** a first read at the common size, turns of the common and the 90th-percentile size on a grown chat, a
  turn beside another chat's long read, writing at short and long context, all slots grown at once. Every turn is a prefix
  hit in the server's log; one that was read cold is not a turn.
- **Writing by kind of text** (code, structured output, prose, chat, the owner's field): how many guesses are accepted, and
  so the speed, depends on it.
- **Public text** of those lengths wherever prompts, answers or logs will be shared. The measurement that claims the owner's
  workload replays the owner's real requests on the owner's machines, through the client the owner uses, and its results
  stay there.

## 8. A smaller test machine

Fewer cards, or cards of another generation, are where a new piece first meets a server or a card: it starts, logs what the
checks read, is right or wrong. It never gives a verdict on speed for the big build. Keep it busy.

## 9. Before the public port

A full check runs on a port that nobody uses, never on the one that serves, and on exactly the files, settings, slot count
and memory limit that will serve; their sha256 stands in its report. Any change after it means the check again. So a user's
request never reaches a server that is still being judged.
