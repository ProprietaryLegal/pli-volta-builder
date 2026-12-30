# At the cards: the door, and what the machine does to a figure

Commands, and what to do when something goes wrong. Every tool prints its own page without arguments. They read **one
settings file**, `campaign.json`: by `--campaign FILE`, or the variable `VOLTA_CAMPAIGN`, or in the folder you stand in.

## Contents
Set up · Run a test · Who gets which card · When a test ends badly · Whole launches · Tests on the processors · The
bench · A time that counts · Quiet processors · One card, or twelve · Exit codes

## Set up (five minutes)

**One door for a machine, for every session and every build.** If a door, a lock or a ledger is in use already, use that
one. A line "free" in a text file is no door: in one campaign of ours the cards had seven locks of their own and a
ledger by hand; a builder ran on after the line said free, and another session's server died of it.

```bash
cd /path/of/the/campaign
S=/path/of/the/skill/scripts                              # on the machine with the cards: install it there too
python3 $S/cards.py setup campaign.json --state state     # boards from `nvidia-smi topo -m`, every card's health today
python3 $S/cards.py run -- bash -c 'echo my card: $CARDS'  # the first run through the door
```

Then correct `campaign.json` (`templates/campaign.json` explains each field): `fast` = cards that read memory faster,
`builds` = who goes first, `longest_s` = the longest one run may take, and the time of a run that names no `--seconds`
(about 300 for agents; raise it for whole launches once your agents' last runs are over), `heat_stop_c`, and
`owner_word_on_program_faults`: the owner's words with their date, or `""`. The door reads the kernel's log for card
errors (`journalctl -k`). If you may not read it, setup says so and no run starts: join the group `systemd-journal`, or
name a command that may read it in `kernel_log`. `"kernel_log": null` goes on without it; then every run says that
faults go unseen, and the owner should know that.

## Run a test

```bash
cards.py run --who gate --tag bytes -- python3 test_gate.py             # one card, whichever is free
cards.py run --who gate --cards 8/9/10 -- ./gate_test                   # one of these three
cards.py run --who gate --tag check --tool memcheck -- ./gate_test       # under a checker
cards.py run --who gate --cards fastboard --seconds 200 -- bash four.sh {}      # four linked cards; {} = their numbers
cards.py run --who gate --timed --cards fast -- python3 laps.py          # a time that counts: everything else stands still
```

It waits in line, runs the command with only its cards visible, watches time and heat, and frees them. The whole output
is in `STATE/out/`, its end on the screen. **All cards of a run stand in one request:** two builders that each took two
locks, in different order, stopped a whole machine for twenty minutes.

When your terminal or your shell is gone the run goes on: look in `cards.py status` before you start it a second time.
`kill`, Ctrl-C and an agent's tool whose time is over stop it, by way of the door. So an agent starts it in the
background with the longest time its tool allows, for the wait in line counts too. (Claude Code stops a background
command of a `claude -p` session after ten minutes, or after the `timeout` it was given, two hours at most; its
documentation, December 2026.) Start no `tmux` inside a run: the door ends everything the run has begun, and the first
`tmux` of a machine holds everybody's sessions.

## Who gets which card

- `cards.py status`: who is on which card, who waits for what, what is out and why. `STATE/ledger.tsv` has a line for
  everything that ever happened there. `cards.py watch` says when cards stand idle.
- An agent has at most `seats` one-card tests at the cards. Before there were seats one held seven of twelve (MEASURED).
- A run for a board is next in line for it after ten seconds, and what comes free there is kept for it.
- `cards.py give 5 main/scores` gives one agent a card of its own; `cards.py share 5` takes it back. A run that finds every
  card it could take given away is refused (exit 9) and does not wait: tell the other builds beforehand.
- **A server that stays up** is not a run of the door, for every run ends. The door gives nobody a card with more than
  `empty_mib` on it; `cards.py give 0 main/server`, for each of its cards, keeps them for it while it is down.
- Later builds get what nobody of an earlier build waits for: `many-builds.md`.

## When a test ends badly

| What you see | What it was | What you do |
|---|---|---|
| exit 124 | its time was over; the door froze it, let the cards finish, ended it | shorter work, or find the wait that never ends. Never just a longer limit |
| exit 125 | a card reached `heat_stop_c`, or its health changed | tell the owner; look at the cooling before anything else runs there |
| exit 9, "new Xid line" | a kernel of this program made a card error. The program is shut out until its fault is found | find it on the processors (exact-size buffers), then `cards.py back program NAME`, as the door printed it |
| "the door is closed" | an error line that no standing word of the owner covers | **stop nothing, start nothing on the cards** (processor work goes on); **tell the owner** what ran, the code, the cards, their health now, and what you recommend. After the owner's word: `cards.py open "the owner's words"`, then `cards.py back card N` for each card still out; the program itself stays out until its fault is found. Never delete the file `CLOSED` by hand |
| "left 1 process(es) on the cards, ended now" | something your program had started stayed on a card | nothing: the door ended it. Let your test end its own children |
| a card is "out" | an error line on it that no standing word covers, or a process stayed on it that your run did not start | a person looks at the card. `cards.py back card N` after that; if the card has changed for good and the owner accepts it, `cards.py healthy --take` first |

Codes 13 (illegal address or instruction), 31 (memory page fault) and 43 (a kernel was stopped) come from programs; 48,
63, 64, 74, 79, 92, 94, 95 and others can be the card, its memory or its link. An owner may give a standing word for the
first kind, on condition that every card is as healthy as on the first day (`cards.py healthy` compares). Write it into
the settings as the owner said it. After any other code, or with a card that is ill, the door closes all the same.

**Most card errors of one campaign were made on purpose:** a broken form of a kernel with a wrong address or stride,
to see whether its test finds it. On a card only values are wrong on purpose; the rest is tried on the processors
(`make_broken.py`, `where`). And never end one process of a program on several cards: the others still read its memory,
and that is Xid 31.

## Whole launches

```bash
switches.py check switches.json                      # could everything be launched together now?
switches.py arms  switches.json arms/                # base.env, all-on-moves.env, all-on.env
switches.py dry   switches.json arms/ -- bash my_start_check.sh   # would each of them start? no card; can the check refuse at all?
switches.py said  switches.json arms/all-on.env server.log        # after it: which switches does the log not show at work?
switches.py halve switches.json halving.json same    # the pair's answers differ: which switch? names the next launch
switches.py halve switches.json halving.json FAIL    # its result, and so on until the culprit is named
```

Your launcher reads an `.env` file and starts the server with it; that script is yours. Several launches one after
another are a script of `cards.py run` lines joined by `&&`, so that none follows on one that failed. It takes longer
than an agent's tool allows, like a bench, and a tool that ends it ends the launch under way: start it in a terminal
that stays, `tmux new -d -s launches "bash $PWD/launches.sh > $PWD/launches.log 2>&1"`.

A launch that does not go through `cards.py run` (its driver starts the server itself) shuts the door first:
`cards.py quiet on --nobody --why "launch 2"` lets nothing in and comes back when every card is free; `quiet off` behind
it, however the launch ends.

Then `server_checks.py --url ... --keep answers/moves.json`: does it behave, and what does it answer.
`identity_judge.py` lays the answers of two launches side by side; `closeness_judge.py` wants log-probabilities with
them, by a script for your engine.

Card memory while you fill every chat, the largest value a card being the one that counts:
`nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits -lms 500 > memory.csv`.

## Tests on the processors

```bash
frozen_test.sh ENGINE HEAD -- python3 -m pytest -q tests/test_gate.py      # on a copy that no merge can change
make_broken.py FAULTS.json broken/                                         # does the kernel's test see its faults?
```

- **A test without a recorded time is not a quick one.** Tests of ours that stand in for four cards with four busy
  threads never came to their end on one thread each.
- **A test that fails on another machine only** runs once more on the one that serves, before anybody looks for a fault:
  over there a job may see no card driver, and a network drive may lack a way of reading.
- What the untouched engine fails too is written down once; a run is judged by what is new.

## The bench

One bench, on the finished build, once. Four steps: say it ten minutes ahead, with its latest end; stop everything of
your own, compiles and copies too; look, until no other program takes more than a fifth of a hardware thread; then time.

```bash
cards.py quiet on --why "the formal bench"        # tells what still runs; wait for it
cards.py run --who launch --cards all --timed --seconds 14400 --tag bench-server -- bash serve.sh &   # your launcher
until curl -sf http://127.0.0.1:8000/health || ! kill -0 $!; do sleep 5; done     # it answers, or it has ended
bench.py run --url http://127.0.0.1:8000 --out bench/2026-01-31 --quiet-file state/QUIET --words "8 x V100-SXM2-32GB, 200 W"
cards.py quiet off
```

`bench.py` resumes where it stopped and writes `SUMMARY.md` (for people) and `results.json` (for `fill_page.py`). Every
text begins with a line that no request had before, so a read is cold also on a server that was asked the same length
before. vLLM tells what came from its cache only with `--enable-prompt-tokens-details`. Choose lengths from the users'
real requests. Every cell is planned twice, and a disturbed one is judged by its repeat (ours agreed within 1 to 3 %).

## A time that counts

`by_turns.py` runs the old and the new form in changing order and gives the word; how a kernel is timed is in
`kernel-building.md` ("Timing it"). What the machine adds:

- **The rows are like the server's.** Ours all had the same word at first: ten experts for all of them, and every program
  with many rows looked far too cheap, for most of a campaign.
- The first run of each kernel does not count (its program is loaded then). Load the data once.
- Short bursts with rests keep a card at full clock. In one continuous loop a heavy kernel met the power limit and the
  card fell to 1,337 MHz; in bursts it stayed at 1,530 (MEASURED, V100-SXM2-32GB). Print the clock beside the time.
- **A slow rank may be a slow card:** 1,264 MHz beside 1,301 at the same power limit (MEASURED). Change the cards round
  once before you look for the fault in its program.
- **A recorder or a trace costs time and can show a wait that is not there.** Lay it beside a plain run first
  (`whole_pass.py --unrecorded`).
- **Linux moves pages between two processors' memories** and takes them out of a program's map to see who asks: 2.2 ms a
  round for one lookup table in host memory that had cost 0.09 (MEASURED). `numactl --membind=all PROGRAM` switches it
  off for that program alone. When the cards stand still, look at the host first.
- Beside other tests a card still computes at its own speed, but launches take longer and links are shared. Times of
  links, launches or a whole step: `--timed`. A checker on a board behind the same PCIe switch made another board's
  transfers two to eight times slower (MEASURED).
- A timed turn lets the chat grow: a server need not keep an earlier place of a chat. Two repeats that differ: read the
  server's own lines of those seconds before you blame heat.

## Quiet processors

A dozen agents can starve the cards from the processor side. What it was, and the cure (MEASURED on a 24-thread host):

- **Tests that stand in for four cards with threads that spin:** 160 runnable threads. They wait on an event, one thread
  a process (`OMP_NUM_THREADS=1`), at `nice -n 10`, on half of the processors.
- **Waiting tests that poll:** 47 of them asked `nvidia-smi` every second. Only the first in line asks; the door does
  it so.
- **Waits with `sched_yield` in a loop:** 2.5 million context switches a second, 87,000 after the cure.
- **A search from the root of the machine,** or through a folder with years of logs.
- **A test suite on the threads of two of the server's workers:** their cards got launches 3 to 24 ms late, and a trace
  of the new build looked as if it had gained nothing. Those threads belong to nobody else, and their numbers stand in
  the common orders.

A driver that is busy for somebody else answers late; `cards.py` waits for its answer and does not take silence for
heat. Look at `vmstat 1` once an hour: the first column (runnable) should stay under the number of threads, `cs` under
about 100,000.

**Before the bench** say which hardware thread belongs to whom:
`cat /sys/devices/system/cpu/cpu*/topology/thread_siblings_list | sort -u` shows which two are one core. The thread that
launches a worker's kernels gets a core of its own. Another build's helper that is pinned there must be gone, not only
idle: ask the session it belongs to, or the owner, to end it; never end it yourself. `systemctl list-timers` shows what
starts by itself. Just before the first cell nothing but the server takes more than a fifth of a thread:

```bash
top -b -n 2 -d 5 | awk '/^top/ {n++} n == 2 && $1 ~ /^[0-9]+$/ && $9 > 20'
```

## One card, or twelve

- **One card:** `boards: {"A": [0]}`, `seats: 1`. If it also shows your screen, raise `empty_mib` to what the desktop
  uses.
- **Several boards:** a board is a set of cards with fast links to each other (`nvidia-smi topo -m`: NV1, NV2 ...). On
  PCIe only: one board.
- **Another generation** (Turing, Pascal, newer): the tools are the same; what differs is in `volta-facts.md` and in the
  build command of your kernels.

## Exit codes

`cards.py run`: the program's own; 9 refused or a new card error; 75 not now; 124 time; 125 heat or health; 2 usage. The
judges: 0 decided or passed, 1 failed, 3 INCONCLUSIVE, 2 usage. A tool that could not decide, or had nothing to judge,
never answers 0.
