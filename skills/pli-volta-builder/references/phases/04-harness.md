# Phase 4: The harness

**Entry:** first light (a server that answers correctly, a baseline, real start logs kept).

**Goal:** a change can be judged honestly, and nobody tests on the port that serves. Build it once.

## The pieces

| Piece | What it does | From |
|---|---|---|
| Start, stop, health | Your own scripts: start with a settings file on a test port and on the serving port, stop as an operator does, see that every card is empty and no process is left. A time limit measured from real starts; when it is over, that is a failure and no value to raise | write them, `templates/OPERATIONS.md` names them |
| Accepted answers | Long public prompts of several sizes, greedy, whole answers with ids, log-probabilities, finish reason, digest of the prompt | `scripts/server_checks.py --keep`; with log-probabilities, for closeness, a script of yours (`logprobs`, `top_logprobs`) |
| Equal? Close? | Strict equality of tokens; for what moves rounding, closeness with thresholds written before the data | `scripts/identity_judge.py`, `closeness_judge.py` |
| Does it behave | Alone and beside others, streamed and whole, forced form, a caller that hangs up, limits, every length of a short prompt | `scripts/server_checks.py` |
| Speed | Cold reads at the workload's sizes, turns on a grown chat, writing by kind of text, several chats at once | `scripts/bench.py`; old against new `by_turns.py` |
| Memory rehearsal | One grown chat per slot at the workload's long tail, cards sampled throughout | a request script of yours, `../testing-method.md`, section 6 |
| Memory lines in the log | After each part of loading, the warm-up and each long text: what the allocator has given out, what it has taken, what the card has free. Two logs side by side then show what a change took. And a limit on the allocator that counts every chat as full from the first minute | a few lines in the engine's workers |
| Patterns | Every pattern that a check applies to a log, run on real logs first | `scripts/log_patterns.py certify` |
| Data boundary | Before every commit | `scripts/boundary_check.py` |

## Do

1. Write the start, stop and health scripts, and try the way there and back with a stand-in server that only answers the
   health command, before a real one is stopped for it.
2. Take the accepted answers of the standing configuration twice in one start and check that they are identical; if not,
   find out why before anything else. On a new layout also start twice: do two starts of the same bytes give the same
   answers?
3. Run the rehearsal once: its largest value a card is the reference for every later memory line.
4. Run the unchanged build against itself (`by_turns.py`): the spread of each figure is what a start cannot show.
5. Run every judge on these real answers, and on spoiled ones, which it must fail.
6. The full check on the test port, on exactly the files and settings that will serve; then start the serving port. From
   now on nothing is tested there.

**Writes:** the scripts and tests in the build's repository, `docs/OPERATIONS.md`, where the accepted answers lie and
their digest, the spreads.

**Gate to phase 5:** the build serves; every judge and pattern has met real answers and logs and has failed a spoiled one;
OPERATIONS.md names every command and who may run it.
