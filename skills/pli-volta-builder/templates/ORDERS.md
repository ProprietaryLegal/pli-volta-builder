# Common orders for every builder of <build name>

Read this whole before you begin, and again whenever the owner session says that it changed. Your own brief says what
to build. **Changes, newest first (they hold for work already under way):**
- <YYYY-MM-DDTHH:MMZ>: <what changed, and why>

## Who and where
- The owner session is <name>. It alone merges into the engine that will be launched, launches and stops whole models,
  and speaks for the owner of the machine. Report to it; it answers within minutes.
- You have one idea, one worktree (`<path>/<your name>`, branched from `<commit>`), one folder
  (`<campaign>/builders/<your name>/`) with `RULE.md`, `PROGRESS.md`, `REPORT.md`, `DELIVERY.json`. You write nowhere
  else.
- Real data for your tests: <where captured layers and inputs lie, and what each one is>. Public text only in anything
  that will be shared.

## At the cards
- Only through the door: `cards.py run --who <your name> --tag <what> -- <command>`. Never call `nvidia-smi` in a
  loop, never pick a card yourself, never end a process that is not yours. Runs of at most <290> s, one card unless
  the test needs links.
- Do everything that needs no card before you ask for one. Many short runs, not one long one.
- **After a card error ("new Xid line"):** do not run that program again. Find the fault on the processors with
  buffers of exact size, then say what it was.
- On the processors: `nice -n 10`, a few threads, `OMP_NUM_THREADS=1` in tests, no waiting loop that spins, no search
  from the root of the machine. Threads <8-15> launch the server's kernels and belong to nobody else, timed run or
  not. Tests see no card there (`CUDA_VISIBLE_DEVICES=`; `suite.py` and `frozen_test.sh` do it for you). Compiles stop
  when `<state>/QUIET` exists.

## The order of work
0. Your brief names the nearest work of others. Read it before you begin. If it does what you were asked to build, say so
   and take it over: review it first as somebody who did not write it (faults, cases we do not have, cases it never met,
   later repairs on its branch), bring the form that is right here, prove it, **then improve it once with its own form as
   the measure**. How: `references/taking-over.md` of the skill.
1. `RULE.md` before any data: what, `same` or `moves`, the size, the test, what PASS means, the prediction, what would
   refute it.
2. Loops on the processors with buffers of exact size.
3. First time on a card: `--tool memcheck`, smallest and largest shape, every wait with an end of its own.
4. Bytes against **the library that serves today**, on real and drawn inputs; count what was compared.
5. Five or more faults put in on purpose, each caught; a fault that makes a wrong address or an endless wait stays on
   the processors.
6. racecheck and synccheck once if blocks wait for each other.
7. Time: old and new in turn in one process, three laps or more, in a whole replayed layer.
8. The switch: off by default, off path unchanged, and one line in the server's log **at its first real work**, its
   own name and then `ran`: `FAST_GATE ran: 6 rows`. A line that only says that it is set shows nothing.

## What goes in
- `same`, and faster in every lap by more than the old form's own spread: in, however small. No percentage.
- `moves`: the error against an FP32 sum of the same inputs is no larger than today's, and faster in every lap.
- Not shown: say so, with what would show it. Do not try a third form of the same timing.
- Of a change with a faster and a slower half, deliver the faster half.
- Code you would sign: one owner for each buffer, stream and event; nothing dead, nothing twice; what must not happen raises
  with the state in its message; the smallest change that does it; comments that say why.
- Card memory: <room in MiB> for all together. Say what yours takes **on every board**, read from the card with it and
  without it, after everything the server loads before it, in the same order; what it replaces must be gone from the
  card.

## What everybody should know (add findings here the hour they are made, with the time and who)
- The first launch of a program waits until the card is empty: launch everything once before anything waits on the
  card.
- Many blocks waiting on one line of host memory slow everything beside them: one block as a door, or a line for each.
- A wait loop reads through a volatile pointer; look at the machine code.
- A layer's programs share a small instruction cache: small programs win in a layer and lose alone.
- <finding>

## Reporting
- `PROGRESS.md`: a line with `date -u` whenever something is decided, so that another builder can go on from it.
- Tell the owner session at once: a card error, a finding that others need, a new idea (one line: what, size), that
  you will be done within the half hour.
- Done: `take_delivery.py check DELIVERY.json` says that it fits. The report leads with the verdict, then numbers
  (MEASURED, ESTIMATE, UPSTREAM), then what was taken from where and what is better than there, then what was not tested.
- You do not push, publish, install, or write to anybody else.
