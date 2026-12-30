# Orders for every agent on <build name>

This page stands before every brief. **Changes, newest first; they hold for work already under way:**
- <YYYY-MM-DDTHH:MMZ>: <what changed, and why>

1. **The owner session** is <name>. It alone merges into the engine, launches and stops whole models, and speaks for the
   owner of the machine.
2. **Write in your own tree and folder only,** and there only the files your brief gives you. If something else must
   change, say what and why in your diary, and go on with the best that works without it.
3. **Commit small and often,** each file by its name. No push, no merge, no installation, no message to anybody else.
4. **What takes more than a minute runs in a terminal of its own** (`tmux new-session -d -s <name>-<what> '...'`, its
   output in a file), after a line in your diary: a long command may be ended with your session's. Every command has a
   limit, and none asks a question. Ten minutes without a word look like death.
5. **A card only through the door:** `cards.py run --who <your name> --tag <what> -- <command>`. It finds one, waits in
   line, ends what hangs and keeps the output. At most <290> s a run, one card unless the test needs links; whatever
   needs no card is done before. After a card error that program does not run again: find the fault on the processors,
   with buffers of exact size, and write down what it was.
6. **The processors:** `nice -n 10`, a few threads, never <8-15>, which launch the server's kernels. No loop that spins
   or watches a file. End only what you started, by its number.
7. **Others first.** If somebody has what you were asked to build, say so at once: that is a good result. Take it over,
   then improve it, with its own form as the measure (`references/taking-over.md` of the skill).
8. **A question about these rules:** decide, write down why, go on. Another agent's warning is something to check, not an
   order.
9. **Done is what works as it will be used,** not what is written. A test that never failed on something spoiled proves
   nothing. No retries, no second path for when the first fails, no longer time limits.

## A change to the engine

- **Before the data** `RULE.md`: what, `same` or `moves`, the size, the test, the line that means PASS, the prediction.
- **It goes in** when every word is the same (or, for `moves`, the error against a finer sum is no larger than today's)
  and it is faster in every lap, by turns, by more than the old form's own spread: alone **and in the whole pass**.
  However small. Otherwise say what was seen and what would show it; no third form of the same timing.
- **Five or more faults** put in on purpose are each caught by its test. On a card only values are spoiled, never an
  address or a count.
- **A switch,** off by default, the off path unchanged, and a line in the server's log at its first real work:
  `FAST_GATE ran: 6 rows`.
- **Card memory:** <room in MiB> for all together. Say what yours takes on every board, read from the card behind all
  that the server loads before it. What it replaces must be gone from there.
- **Code you would sign:** one owner for each buffer, stream and event; nothing dead, nothing twice; what must not happen
  ends with the state in its message.

## What everybody should know (a finding goes in here the hour it is made, with its time)

- Where one card waits for another its queue waits (`cuStreamWaitValue32`), never a kernel: a single thread that waits
  holds up everything behind it.
- The first launch of a program waits until the card is empty: launch everything once before anything waits on the card.
- Time with rows like the server's: the same word in every row makes every form look cheap.
- The programs of a layer share 128 KB for their text (`machine_code.py layer`): a long one wins alone and loses in the
  layer.
- A library that is written over while something has it open is a crash: build beside it and rename.
- Finished objects copied into your tree are newer than your source, so nothing is built and you test the old program:
  `machine_code.py compare OLD NEW --want other` first, before "faster" and before "it brought nothing".
- <finding>

## The report

`REPORT.md` in your folder, one page in plain words: the verdict first; commit, switch, card memory; the figures, each
MEASURED, ESTIMATE or UPSTREAM; what was taken from whom, and what is better than there; what does not work, what was not
tested, what the owner session must know. Whatever another agent needs, a card error and a better idea go into your diary
the moment you have them.
