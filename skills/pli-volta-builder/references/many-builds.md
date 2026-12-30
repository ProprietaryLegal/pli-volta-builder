# Several builds on one machine

One set of cards, two or three builds that want them. The rule is short: **one build is first; whatever it does not need this
minute works for the next; during a bench nothing else runs.**

## The order

The settings name it: `"builds": ["eight", "four", "third"]`. `cards.py` does the rest: a run of a later build starts on a card
only while nobody of an earlier one waits for such a card, later builds never hold cards to gather a board, and each has its own
longest run (`longest_s`), short for the guests, so that a card comes back soon.

| Build | What it does while it is not first |
|---|---|
| first | its stages 2 to 6 (`staged-campaign.md`). It decides when its launches and its bench are |
| second | its own stage 1 whole: ideas, sibling builds, upstream, sizes. Its agents work on cards that are idle. No whole launches |
| third | reads, plans, writes rules and processor tests; uses a card when both others leave one |

The last in line starts today as well. If it has no session yet, tell the owner that it can be opened now, not when the cards
are free, and give the line to paste: which skill to load, which build it is, which pages to read first. Six agents of the first
build that need six cards leave six to the others: lend them at once. When the first build needs a board it gets it within one
run's length of a guest; a guest's test is not ended for it, except for a launch the owner waits for.

## One session a build

Each build has its own owner session, repository, worktrees, state page, and `--build` name at the door. Sessions do not write in
each other's folders. What they share: the door, the machine, and findings: a trick that worked in one build is told to the others
the same hour, with its figures, its conditions, and where the code is. The other build proves it again at its own row counts.

An idea that fits a sibling better: give it one agent with a card of its own (`cards.py give N second/name`), begun from a second
settings file: the same `state`, so the same door, and as `lanes.engine` a clone of the *sibling's* engine. At the door it says
`--build second`. It delivers to the sibling's list.

## What reaches the others although nobody touched their cards

- **Pinning host memory** for a hundred GB in one piece: the driver answers nobody until it is done, in our case for six seconds.
  Pin in pieces of at most 1 GiB, and tell the others before a server starts or stops.
- **Host memory that a build locks or keeps in `/dev/shm`** is gone for everybody's file pages: loading the experts took 4.5 and 5.7
  minutes in place of 2.0 (MEASURED). A build that waits takes its store out of memory while another one launches.
- **Boards on one PCIe switch:** a checker on one made the links of the other take two to eight times as long.
- **Processors:** compiles, test suites, helpers that sit on a core and wait ("Quiet processors" in `at-the-cards.md`).

So a figure that looks wrong is first laid beside what the other sessions did in that minute: the ledger has the times.

## A bench pauses everybody

1. Tell the other sessions the hour and the latest end, ten minutes ahead or more: tests, compiles, and copies over the network
   from this machine's drives.
2. `cards.py quiet on --build eight --why "the formal bench"`; it says what still runs. Wait for that to end; no program but the
   server above a fifth of a hardware thread.
3. Launch and bench (`at-the-cards.md`, "The bench").
4. When the last cell is in, `cards.py quiet off` in the same minute, and tell the others.

## The cards move on

If no build waits, the finished one goes on serving. If one does, and nobody but the owner uses the server (else gate 2 in
`SKILL.md`): once the first build is published, or at the hour the owner names (often: when it is benched), its server comes
down, every card is seen empty, `cards.py share N` frees each card that was given to its launches, `cards.py healthy` compares
with the first day, the order in `builds` changes and `longest_s` with it, and the next session is told that it is first now. If
the finished build must serve again, that is an order of the owner, with a time. A public post that covers two builds waits
until both are benched.

## Handing a build to a new session

The old session writes two pages **before** it stops, and the new one can start from them alone: `BUILD-STATE.md`, brought up to
this hour (what serves, what is measured, the commands), and `HANDOVER.md` (`templates/HANDOVER.md`: the orders, the story, the
plan). Nothing stands in both.

- The latest order wins. A date that is today or has passed is said as what it means on the day the new session starts.
- In the plan, what brings a working server back or meets a date the owner gave comes before work with an open end, and what is
  finished gets its launch before what is half built goes on.
- A password's *place*, never the password; if one lies open in a note, tell the owner.

The new session reads both, checks them against the machine (is what it says running really running?), and goes on. The old one
starts nothing new, answers questions, and tells its agents whom they report to now.
