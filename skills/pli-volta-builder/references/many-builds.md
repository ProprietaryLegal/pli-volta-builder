# Several builds on one machine

One set of cards, two or three builds that want them: a build being finished, the next one being optimized, a third
being planned. The rule is short: **one build is first; whatever it does not need this minute works for the next;
during a bench nothing else runs.**

## The order

The settings name it: `"builds": ["eight", "four", "third"]`. `cards.py` then does the rest: a run of a later build
starts on a card only while nobody of an earlier one waits for such a card, later builds never hold cards to gather a
board, and each has its own longest run (`longest_s`), short for the guests, so that a card comes back soon.

| Build | What it does while it is not first |
|---|---|
| first | its stages 2 to 7 (`staged-campaign.md`). It decides when its launches and its bench are |
| second | its own stage 1 whole: ideas, sibling builds, upstream, sizes. Its builders work on cards that are idle. No whole launches: they need every card of its layout for long |
| third | reads, plans, writes rules and CPU tests; uses a card when both others leave one |

Six builders of the first build that need six cards leave six cards to the others: lend them at once, not when the
first is done. When the first build needs a board it gets it within one run's length of a guest. Do not kill a guest's
test for it, except for a launch the owner waits for.

## One session a build

Each build has its own owner session, repository, worktrees, state page, and `--build` name at the door. Sessions do
not write in each other's folders. What they share: the door's state folder, the machine, and findings: a trick that
worked in one build is told to the others the same hour, with its numbers, its conditions, and where the code is. The
other build proves it again at its own row counts before it goes in.

An idea of one build that fits a sibling better, or an upstream trick somebody asked about "for the other build too":
give it one builder with a card of its own (`cards.py give N second/name`), branched from the *sibling's* engine. It
delivers to the sibling's list.

## A bench pauses everybody

1. Tell the other sessions the hour.
2. `cards.py quiet on --build eight --why "the formal bench"`: nothing new of any other build starts on a card; it
   says what still runs.
3. Wait for that to end; see that compiles and CPU suites have stopped (`suite.py --yield`).
4. Launch and bench.
5. `cards.py quiet off`, and tell the others.

A bench beside guests is not published.

## The cards move on

When the first build is published: its server comes down, every card is seen empty, `cards.py healthy` compares with
the first day, the order in `builds` changes, the ledger gets a line, and the next session is told that it is first
now. It then does the same: stages 2 to 8, and lends its idle cards to the one after it. If the finished build must
serve again, that is an order of the owner, with a time.

A public post that covers two builds waits until both are benched; keep the first one's figures, pictures and
conditions together with its page until then.

## Handing a build to a new session

A session ends, a machine changes, or the owner wants a fresh one. The old session writes `HANDOVER.md`
(`templates/HANDOVER.md`) **before** it stops, and the new one can start from that page alone. What a good one holds,
in this order:

1. **The orders,** in the owner's words with their dates, and how they are understood. The latest wins.
2. **Where it stands:** what serves, what is measured (with conditions), what is a riddle, what is built and not
   joined, what is running this minute.
3. **What lies ready:** branches, libraries, test data, scripts, each with its path and what it is good for. Which of
   them are wrong or stale.
4. **Sources to read,** in order, with one line each on why.
5. **The plan that is expected** from the new session, and the first three steps.
6. **The shared machine:** who else is on it, what to leave alone, the door, the owner's gates, passwords' *places*,
   never passwords.
7. **How the owner wants to be told things.**

The new session reads it whole, checks it against the machine (is what it says running really running?), writes its
first log entry, says in two sentences what it understood, and goes on. It does not ask what the page answers, does
not start again, and does not measure again what is measured. The old session starts nothing new after writing it,
answers questions, and tells its builders whom they report to now. A session that takes over a build it did not know
sends readers to its sibling builds and upstream first (stage 1).

## A calendar for two builds

| Hours | First build | Second build |
|---|---|---|
| 0 to 2 | collects, briefs builders | its session reads the handover and collects |
| 2 to 10 | a dozen builders, all cards first come | builders on idle cards |
| 10 to 12 | joined reading, rehearsal, launches | cards that the launches do not need; else processor work |
| 12 to 14 | the bench | everything stands still |
| 14 on | publishes, server down | first now: all cards |

The hours are an example from one campaign, not a promise.
