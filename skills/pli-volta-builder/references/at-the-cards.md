# At the cards: the door and the other tools of a campaign

Commands and what to do when something goes wrong. Every tool is Python 3.10 or bash without extra packages, prints
its own page without arguments, and has a test that needs no card (`tests/run_all.sh`). They read **one settings
file**, `campaign.json`: by `--campaign FILE`, or the variable `VOLTA_CAMPAIGN`, or in the folder you stand in.

## Contents
Set up · Run a test · Who gets which card · When a test ends badly · The list and its launches · Tests on the
processors · The bench · A time that counts · Quiet processors · One card, or twelve · Exit codes

## Set up (five minutes)

```bash
cd /path/of/the/campaign
S=/path/of/the/skill/scripts
python3 $S/cards.py setup campaign.json --state state     # boards from `nvidia-smi topo -m`, every card's health today
python3 $S/cards.py run -- bash -c 'echo my card: $CARDS'  # the first run through the door
```

Then read `campaign.json` and correct it (`templates/campaign.json` explains each field): `fast` = cards that read
memory faster, `builds` = who goes first, `longest_s` = the longest one run may take (about 300 for builders; raise it
for your own build before whole launches), `heat_stop_c`, and `owner_word_on_program_faults`: the owner's words with
their date, or `""`. The door reads the kernel's log for card errors (`journalctl -k`). If you may not read it, setup
says so and exits with 9, and no run starts: join the group `systemd-journal`, or name a command that may read it in
`kernel_log`. `"kernel_log": null` (or `setup --kernel-log none`) goes on without it; then every run says that faults
go unseen, and the owner should know that.

## Run a test

```bash
cards.py run --who gate --tag bytes -- python3 test_gate.py             # one card, whichever is free
cards.py run --who gate --tag check --tool memcheck -- ./gate_test       # under a checker
cards.py run --who gate --cards fastboard --seconds 200 -- bash four.sh {}      # four linked cards; {} = their numbers
cards.py run --who gate --timed --cards fast -- python3 laps.py          # a time that counts: everything else stands still
```

It waits in line, runs the command with only its cards visible, watches time and heat, and frees them. The whole
output is in `STATE/out/`, its end on the screen. The run does not die with your shell: if your tool cuts you off,
look in `cards.py status` and `STATE/out/`, and do not start it a second time. So start no `tmux` inside a run: when its
time is over the door ends everything the run has begun, and the first `tmux` of a machine holds everybody's sessions.

Many builders: give each its own `--who`. Write short tests (a card is kept busy by many small ones, not by one long
one), ask for one card unless the test needs links, and do everything that needs no card before.

## Who gets which card

- `cards.py status`: who is on which card, who waits for what, what is out and why. `STATE/ledger.tsv` has one line
  for everything that ever happened there.
- A builder has at most `seats` one-card tests at the cards. MEASURED on twelve cards before there were seats: one
  eager builder held seven of them.
- A run for a board is next in line for it after ten seconds, and what comes free there is kept for it. Without that a
  four-card test stood 9 and 28 minutes beside a stream of one-card tests.
- `cards.py give 5 main/scores` gives one builder a card of its own (a long run of scores); `cards.py share 5` takes
  it back.
- Later builds get what nobody of an earlier build waits for: `many-builds.md`.
- `cards.py watch` says when cards stand idle. Run it where the owner session sees it.

## When a test ends badly

| What you see | What it was | What you do |
|---|---|---|
| exit 124 | its time was over; the door froze it, let the cards finish, ended it | shorter work, or find the wait that never ends. Never just a longer limit |
| exit 125 | a card reached `heat_stop_c`, or its health changed | tell the owner; look at the cooling before anything else runs there |
| exit 9, "new Xid line" | a kernel of this program made a card error. The program is shut out until its fault is found | find it on the processors (exact-size buffers), then `cards.py back program NAME` |
| "the door is closed" | an error line, and the owner has not said that work may go on after a program's own fault | **stop nothing, start nothing; tell the owner** what ran, the code, the cards, their health now, and what you recommend. After the owner's word: `cards.py open "the owner's words"`, then `cards.py back card N` for each card still out (it looks at the card first); the program itself stays out. Never delete the file `CLOSED` by hand: the ledger would not show who opened |
| "left 1 process(es) on the cards, ended now" | your program was over, but something it had started stayed on a card, perhaps in the background | nothing: the door ended it by its number. Let your test end its own children, for the card is busy until the last one is gone |
| a card is "out" | another code than 13, 31, 43; new memory errors, retired pages, a narrower link; or a process that your run did not start stayed on it (the door ends only its own) | a person looks at the card. `cards.py back card N` after that; if the card has changed for good and the owner accepts it, `cards.py healthy --take` first |

Codes 13 (illegal address or instruction), 31 (memory page fault) and 43 (a kernel was stopped) come from programs;
48, 63, 64, 74, 79, 92, 94, 95 and others can be the card, its memory or its link. An owner may give a standing word
for the first kind, during a campaign, on condition that every card is as healthy as on the first day
(`cards.py setup` wrote that down; `cards.py healthy` compares, and changes nothing). Write it into the settings as
the owner said it. Do not end a program on several cards by killing one process: the others may still read its memory,
and that is Xid 31. Let the door do it (`cards.py run` ends a run by freezing all of it first).

## The list and its launches

```bash
take_delivery.py check DELIVERY.json                 # the builder, before reporting
take_delivery.py take  DELIVERY.json                 # the owner: merge, freeze the libraries, add to the list, or nothing at all
switches.py check switches.json                      # could everything be launched together now?
switches.py arms  switches.json arms/                # base.env, all-on-moves.env, all-on.env
switches.py dry   switches.json arms/ -- bash my_start_check.sh   # would each of them start? no card; can the check refuse at all?
launch_queue.py launches.txt                         # launches one after another; a launch whose ground failed is skipped, loudly
switches.py halve switches.json halving.json same    # the pair's answers differ: which switch? names the next launch
switches.py halve switches.json halving.json FAIL    # its result, and so on until the culprit is named
```

`take_delivery.py` needs the `engine` part of the settings. Your launcher reads an `.env` file and starts the server
with it; the skill does not know your engine, so that script is yours (`templates/chain.sh`, `window.conf` show one).
A launch that does not go through `cards.py run` (its driver starts the server itself) shuts the door first: `cards.py
quiet on --nobody --why "launch 2"` lets nothing in, also no `--timed` run of its own build, and comes back when every
card is free; `quiet off` behind it, however the launch ends.

After a launch: `switches.py said switches.json arms/all-on.env server.log` (which switches does the log not show at
work?), `server_checks.py --url ...` (does it behave), then `identity_judge.py` or `closeness_judge.py` on captures of
the two arms (is it right).

## Tests on the processors

```bash
frozen_test.sh ENGINE HEAD -- python3 -m pytest -q tests/test_gate.py                          # on a copy that no merge can change
suite.py --parts 6 --out suite --base base.failed --yield state/QUIET -- tests/                # everything, against what fails on the untouched engine too
make_broken.py FAULTS.json broken/                                                             # kernels broken on purpose
kernel_judge.py CASES.json --bitwise                                                           # no PASS until the broken ones have failed
```

`frozen_test.sh` needs git. `suite.py` needs pytest, and git only to go on with `--rest`: what has passed counts for one
commit alone, so the tests must lie in one, with nothing changed since and no file beside them that git does not know.
A run from which it will not be able to go on says so, and is as good as any other. Which tests there are and what
became of each is written down by a small plugin of its own that it gives to pytest; what pytest prints is not read,
for your settings and other plugins change it. It ends with 0 when nothing new fails, with 1 when something new does,
with 3 when it could not tell (no list of the tests, none ran, or one has no result: a process that died is no pass),
with 75 when it gave way. What pytest printed lies in the `--out` folder, in `collect.log` and `chunk-N.log`.

What a suite of some seven thousand tests on two machines taught us:

- **A test without a recorded time is not a quick one.** Ours were the ones that had never come to their end: they
  stand in for four cards with four busy threads, and got one processor thread each. Such a test needs four; run fewer
  parts beside it. `suite.py` puts tests without a time first.
- **What has passed stays passed** as long as no file changes: `suite.py --rest` goes on where an ended suite stopped.
- **One list for all:** each process takes the next whole file when it is free. `suite.py` does it on one machine; two
  machines share a list when each claims a piece by renaming its file.
- **A test that fails on another machine only** runs once more on the one that serves, before anybody looks for a
  fault. Over there a job may see no card driver, and a network drive may lack a way of reading that the local one
  has. Seven pieces of our suite failed there and passed at home.

## The bench

```bash
cards.py quiet on --why "the formal bench"        # tells what still runs; wait for it
cards.py run --cards all --timed --seconds 14400 --tag bench-server -- bash serve.sh &         # your launcher
bench.py run --url http://127.0.0.1:8000 --out bench/2026-01-31 --quiet-file state/QUIET --words "8 x V100-SXM2-32GB, 200 W"
cards.py quiet off
```

`bench.py` resumes where it stopped and writes `SUMMARY.md` (for people) and `results.json` (for `fill_page.py`).
Every text begins with a line that no request had before, so a read is cold also on a server that has been asked the
same length before; one that was partly in the cache all the same is thrown away. vLLM tells what came from its cache
only with `--enable-prompt-tokens-details`: start the server with it. Choose lengths from the users' real requests.

## A time that counts

- Old and new in turn, in one process, three or more laps; then `speed_band.py laps`. Two runs at different times
  compare the times, not the kernels.
- Load the data once; the first run of each kernel does not count (its program is loaded then, `kernel-building.md`).
- Short bursts with rests between them keep a card at full clock. In one continuous loop a heavy kernel met the power
  limit and the card fell to 1,337 MHz; in bursts it stayed at 1,530 (MEASURED, V100-SXM2-32GB). Print the clock
  beside the time.
- Beside other tests a card still computes at its own speed, but launches from the processor take longer and links are
  shared. For kernels: laps beside others are fine, the old form's spread shows whether they were. For times of links,
  launches or a whole step: `--timed`, or at least an empty neighbour board. A checker on a board behind the same PCIe
  switch made another board's transfers two to eight times slower (MEASURED).
- A timed turn lets the chat grow. A server need not keep an earlier place of a chat: ours read 433 tokens for the
  first question at a place, and for the second one there all 21,265 (MEASURED).
- Two repeats that differ: read the server's own lines of those seconds before you blame heat. The same long read took
  11.3 seconds alone and 13.4 beside three very long chats, because the second board helps only while it has room.
- At the power limit a kernel for long reads is judged by energy as well: fewer joules a layer is a higher clock for
  everything after it.

## Quiet processors

A dozen builders can starve the cards from the processor side; then every test takes longer and nobody sees why. What
it was in our campaign, and the cure (MEASURED on one 24-thread host):

- tests that stand in for four cards with threads that spin: 160 runnable threads at once. Cure: they wait on an
  event, one thread a process (`OMP_NUM_THREADS=1`), at `nice -n 10`, on half of the processors;
- waiting tests that poll: 47 of them, each starting `nvidia-smi` for every card every second, made 500 small programs
  a second. Cure: only the first in line asks. `cards.py` does it so;
- waits with `sched_yield` in a loop: 2.5 million context switches a second, 87,000 after the cure;
- a search from the root of the machine, or through a folder with years of logs. Say where to look, in the common
  orders;
- a test suite on the threads of two of the server's workers: their cards got launches 3 to 24 ms late, and a trace of
  the new build looked as if it had gained nothing: the cards' own work in a round had fallen by a quarter, the round
  had not. So read the cards' own time and the wait before each launch apart. Cure: those threads belong to nobody
  else, whether something is being timed or not, and their numbers stand in the common orders;
- compiles during a timed run. `suite.py --yield state/QUIET` ends itself; tell the compilers too.

A driver that is busy for somebody else answers late. `cards.py` then waits for its answer and does not take silence
for heat; a watcher of your own should know how fast your cards warm up before it ends a server for a reading that did
not come (`lessons.md` has our figures).

Look at `vmstat 1` once an hour: the first column (runnable) should stay under the number of threads, `cs` under about
100,000.

**Before the bench** make a small table: which hardware thread belongs to whom.

- `cat /sys/devices/system/cpu/cpu*/topology/thread_siblings_list | sort -u` shows which two threads are one core. The
  thread that launches a worker's kernels gets a core of its own and its sibling stays empty: what runs there slows
  it.
- Another build's helper that is pinned to processors is **ended, not left idle**. In our case a server that waited
  for nothing held six of the eight cores from which this one launches.
- `systemctl list-timers` shows what starts by itself in those hours (updates, backups, indexers).
- just before the first cell nothing but the server takes more than a fifth of a hardware thread; `uptime` is near 0
  before the server starts:
  ```bash
  top -b -n 2 -d 5 | awk '/^top/ {n++} n == 2 && $1 ~ /^[0-9]+$/ && $9 > 20'
  ```
- a script of your own that says QUIET knows this build's helpers by name, and one that reads another's last line is
  tried once against its real output. Ours took our own tool for a stranger, and then read the line behind the
  verdict.

## One card, or twelve

- **One card:** `boards: {"A": [0]}`, `seats: 1`. The door still ends tests rightly, keeps the ledger and catches card
  errors. If the card also shows your screen, raise `empty_mib` to what the desktop uses.
- **Two to four cards on one board or on PCIe only:** one board. Tests of a sum over several cards need them all;
  everything else asks for one.
- **Several boards:** a board is a set of cards with fast links to each other (`nvidia-smi topo -m`: NV1, NV2 ...).
  Let the build keep a whole board free for its four-card tests at certain hours rather than all day.
- **Another generation** (Turing, Pascal, newer): the tools are the same. What differs is in `volta-facts.md` and the
  build command of your kernels.

## Exit codes

`cards.py run`: the program's own; 9 refused or a new card error; 75 not now; 124 time; 125 heat or health; 2 usage.
The judges: 0 decided or passed, 1 failed, 3 INCONCLUSIVE, 2 usage. 75 from any tool means "not now, nothing was
measured", never "failed". A tool that could not decide never answers 0, nor does one that had nothing to judge: an
empty list, a folder that is not there and a file that it cannot read are 3.
