# Lessons: what failed, and what each taught

Told generically. Every lesson happened in the campaigns that built DeepSeek-V4.1-Flash servers on Tesla V100 cards
(Volta sPLIt, Volta Max uPLIft and DeepSeek Megaspeed Honeypot V-8 on eight cards in two stages, DeepSeek Megaspeed Honeypot V-12 on twelve in
three), or in the build it names, unless it says UPSTREAM. Figures are MEASURED on those servers unless labelled. Read this before you design a
harness or a window; each lesson is already encoded in a rule (`standing-rules.md`) or a script.

## Contents
Kernels built that others had already · Checks that had never met a real log · Judges that passed what they should not · A cache wrong only at its edge · A
dozen builders at once · The same kernel, alone and in a layer · An idea that had already arrived by another way · The
workload's weights · A prediction halved, then confirmed · Right at two stages, wrong at three · Same bytes, different
answers on a small test bed · Microbenchmarks mislead in both directions · Other lessons, briefly · The road to the
builds

## Kernels built that others had already

A build of a dense 30B model on V100s, December 2026. It swept upstream once, at its start, took in three changes of
others and sent builders to write kernels. Upstream went on (pull requests of 1CatAI/1CatRT, times in UTC):

| What others had | Opened | What the build did |
|---|---|---|
| #2341: a sampled round multiplies by the output head once | 27 December, 18:54 | a builder made the same thing from 28 December, 02:58, on |
| #2289: one rotary table for target and drafter | 27 December, 06:21 | set aside as "memory only"; built again on 28 December, 04:39, when one card needed the room |
| #2261: long attention split along the keys, INT8 | 26 December, 10:44 | an FP16 version of our own, a day later (27 December, 21:50) |
| #2348, #2335, #2334, #2329 | 27 December, 16:29 to 22:14 | never looked at |
| #2204 | taken in at 29d30dd66f; its head went on to 590ccb7271 | nobody looked again |
| Issue #2177: the same model on the same four cards, ahead of ours with many chats | open all the while | nobody had read it |

"Upstream first" stood in this skill that day, and the session had read it. A sentence stops nobody. So now a tool keeps
a row for everything others have, at its commit, and no builder's place is made while a row is open or the sweep is
older than two hours (`phases/01-upstream.md`).

## Checks that had never met a real log

| # | What happened | What it cost | Rule now |
|---|---|---|---|
| 1 | The out-of-memory pattern matched the card limit's own start-up announcement ("... out of memory ...") and refused a good boot | a second boot in that window | every pattern runs on a real log first; `except` lines in `log_patterns.py` |
| 2 | A new engine kit printed a second "rank ready" line per worker; the driver counted ranks and found twice too many | the window stopped at its first boot | a new kit's new log lines go through every pattern of the driver before the window |
| 3 | The witness that proved a switch was set read each worker's `/proc/<pid>/environ`; the engine renames its worker processes (process titles), which blanks that file | an arm with no verdict | read the leader process's environment, or have the engine log the switch it read |
| 4 | A time-budget probe replayed earlier answers without their reasoning text, so the next turn's prompt did not begin with the stored prompt and every "turn" was read cold | a whole set of turn timings void | a probe's turns must reuse the exact rendered prompt, reasoning included; check prefix hits in the server log |
| 5 | The engine warns once about every environment variable it does not know ("Unknown ... environment variable"); a witness treated the warning as a failure | an arm stopped 2.5 minutes in, nothing measured | expect exactly that warning for each new unregistered switch; certify on real logs |

Five stops of this kind in one campaign. A CPU test with synthetic logs found none of them. Hence
`scripts/log_patterns.py certify` on real logs of the same kind of boot, every time a pattern or a kit changes.

## Judges that passed what they should not

- **The equality judge compared answers only through the shorter one.** An answer cut short of its reference counted
  as identical. An independent review removed one token from each of twelve real reference answers and the judge said
  "identical 12 of 12". The historical identity results were re-checked on whole sequences (they stood), and both
  judges were made strict: equal length, equal key set, a missing, extra or repeated key INCONCLUSIVE.
  `scripts/identity_judge.py` is that judge.
- **A set judge passed with cells missing.** One acceptance line passed with one of four required read sizes measured;
  a mixed-turn aggregate counted turns of unknown prefix status as hits; a repeat check compared text digests instead
  of token ids. Fixed by a full expected key set per variant and "unknown is INCONCLUSIVE".
- **A speed floor accepted one pass of two.** The floor must say which passes it needs.
- **A judge that has seen nothing is never a pass.** `suite.py`, as first published, read the names of the tests from
  what pytest prints. With a `-v` among a person's own pytest settings it read no name, ran no test and said that
  nothing new fails. So every tool here that judges was asked what it says when there is nothing to judge, and more
  than a dozen said that all is well: the privacy check of a folder that is not there, a window whose file held no
  acceptance line, a memory check of a single look at the cards, a count of card errors in a log that the user may not
  read. Now such a tool says INCONCLUSIVE and ends with 3, and says how much it has looked at; its own test asks it
  about nothing. Do the same with every check you write: hand it an empty file first.
- **A template that nobody has filled in and run is a guess.** Every tool here had passed its tests, and a test window
  made from the templates, as first published, still found no healthy server: it asked the wrong port. The operations
  page named scripts that did not exist, and the privacy page's commands looked at yesterday's commit messages when
  they were given a second time, and said clean. `tests/test_templates.py` now fills in every template that a program
  reads and runs it. Do that with each page of commands you hand on: as its reader would, from another folder, twice.
- **A test that could not see the part it judged** (UPSTREAM,
  [KernelBench](https://github.com/Infatoshi/kernelbench.com)). Attention moved the output of its decode problem by
  about 0.1 %, so kernels with wrong attention passed. Cases in which attention carries the output failed 11 of 40.
  `scripts/kernel_judge.py` asks for the broken kernels first.

## A cache that was wrong only at its edge

The API server re-tokenized the whole rendered prompt on every request: about 2 microseconds per token on the serving
host's CPU, a quarter of a second at 120,000 tokens before the scheduler even saw the request (MEASURED on CPU with
the build's own tokenizer). A prefix token cache reused the ids of the longest shared prefix up to the last special
token and tokenized only the rest. Its tests passed (209 of 209 cuts at special tokens, 80 of 80 continued requests).
An independent review then edited a message AT the delimiter: the cache hit, returned the right NUMBER of ids and the
wrong SEQUENCE. A line that compared `prompt_tokens` counts could never have seen it. The repair: a cut is usable only
if the whole special token lies in the text both prompts share, and the cache checks the tokenizer's premises at start
(added tokens matched on raw text first, none strips neighbours, empty normalizer) and refuses the switch otherwise.
Proof: a fuzz of 3,200 chained edits, most within a few characters of a delimiter, 0 sequences different from a full
encode. Lessons: test edits at the boundary, compare whole id sequences, and require real hits in the verify run (a
run of misses compares a full encode with itself).

## A dozen builders at once (the campaign of December 2026)

What went wrong in the first staged campaign, and what `staged-campaign.md` and the tools do about it now.

| What happened | What it cost | Now |
|---|---|---|
| A card with an error line nobody had looked at was handed out again and again | nine tests of three builders in half a minute, seven of them one builder's | the door closes on a new line, and one program's fault shuts out that program, not the card |
| One builder's stream of short tests held seven of twelve cards | the others waited | seats a builder |
| A four-card test waited beside a stream of one-card tests | 9 and 28 minutes | next in line for a board after ten seconds, and what comes free is kept for it |
| 47 tests that waited asked `nvidia-smi` for every card every second; stand-ins for four cards spun in loops, 160 threads at once | the processors were so full that every test and every compile took a multiple | only the first in line asks; waits sleep |
| Searches from the root of the machine | one core each for 22 and 39 minutes | the common orders say where things lie |
| A merge changed files under a running test suite | a red suite that meant nothing | the suite runs on a frozen copy |
| In a four-card test one card's part gave up; the other three waited for its packets until their trap | a card error line (Xid 43) | a part that fails goes on sending until the others are through; the door ends a test by freezing all of it, letting the cards finish, then ending it |
| A kernel broken on purpose read outside its memory, on a card | a card error line (Xid 31) | faults that make a wrong address or an endless wait stay on the processors |
| The launch with everything on would have refused its own start: every test had used a small invented value where the served profile has a large one | nothing, because somebody who built none of it read the joined engine first | the joined reading and the rehearsal with the served profile's own values, before the first launch |
| A switch that prepares itself from what the first run saw does nothing until the second start; its tests passed, for the answers were the same | times taken after the first start would have shown no gain | the order of launches: start, run every size once, start again, then time; every switch says in the log that it is on |
| The first launch with everything on loaded and warmed up, and then a *checking tool* stopped it: the tool knew only the old layout of the weights | one launch | the tools are rehearsed with the new form too, on the server's own words from a log |
| The next launch, the comparison arm, lacked a switch that another one on its list needs. The dry start check had passed: it never loads the model | one launch, refused by the engine before loading | every list a launch can use is made by one tool from one table of needs (`switches.py arms`) and tried without a card (`switches.py dry`), which also asks whether the check can refuse at all |
| A processor test of another build, started outside the door with the cards visible, read an address of the machine's memory on a card where a server was running | a card error line (Xid 31); the server went on | processor tests see no card: `suite.py` and `frozen_test.sh` hide them |
| A launch took its cards one by one; a four-card test held the one it missed and waited for one it held | 80 seconds in which neither moved, ended by hand | whoever needs several cards stands in line for the board first and takes cards only when it is their turn |
| A switch that lays all expert weights of a card in one piece gave 28 to 78 MiB a card back in its own test, with the experts alone on the card. In the server the dense weights come first and leave holes. The experts' small pieces had filled them, one large piece cannot: 84 MiB more on the first board | the launch with everything on ran out of card memory in its second long text; the first guess at the cause was another switch | memory is measured with everything on the card that the server loads before it, in the same order, on every board. The server's log says at fixed places what the allocator has given out, what it has taken and what the card has free: two logs side by side named the switch in five minutes |
| A switch put a smaller form of some weights on the cards and never let the old ones go: a second variable still held them, 117 to 131 MiB a card (read on the cards after the repair). All its tests compared answers, and those were right | two more launches out of card memory, the last with every place filled | the memory a switch promises is read from the card after a load, with the switch and without it, and not worked out from sizes |
| A switch threw away a step it had begun too early. The last board keeps nothing for such a step, and the call that cleared nothing was an error. That happens only when another chat comes in beside one that writes. Every launch so far had one chat, or several that only read; and the stand-in on processors had given the last board what the real one does not have | the server ended by itself at the twelfth launch with everything on | several chats writing at once belong into the first launch with everything on (`server_checks.py`); a stand-in lacks what the real thing lacks |
| Another build pinned its weights in host memory for its cards, up to 172 GB a process, while a server was loading. For six seconds the driver answered nobody, and a quarter of an hour later for 3.4 | a heat watcher that allowed five seconds of silence, and one above 65 C, ended two launches whose cards were well | memory is pinned in pieces of at most 1 GiB, and the other builds are told before. A watcher's patience hangs on the last reading: over 106 launches (hottest 66 C) our cards rose within 20 seconds by at most 19 C from below 40, 16 from 40 to 45, 14 from 45 to 50, 13 from 50 to 55, 10 from 55 to 60 and 6 from 60 to 65, so with the stop at 80 a card last seen at 65 or less may stay unread for 20 seconds, and one at 70 for ten |
| The queue of launches was to stand still while the frozen copy was changed, and got a stop signal. The terminal multiplexer woke it at once | the next launch's check before the start read half old, half new files and meant nothing; by luck the server itself started wholly from the new ones | a line `end` below the running launch holds `launch_queue.py`; the same command goes on later |
| The waiting threads of the server got the highest priority and never gave their turn away. A test with two processes had promised 64 microseconds of waiting in place of 2,657 | nothing on a quiet machine; beside other programs a round of 15.3 ms became 19.5, in four pairs of four | a change of the machine's scheduling is judged in the whole server, on a quiet machine and on a busy one |
| Two switches had passed every launch and had never run: they belong to the interface that the users' program speaks, and every check asked through another | nothing, because the log's list named them (`switches.py said`) | the checks ask the way the users' program asks, tools and growing chats included |
| The public package started for the first time, from a fresh copy with empty caches: a library was missing; before that a program list with a type that its reader did not know | one launch; it would have been every stranger's first start | a stranger's start comes before the bench (`phases/10-publish.md`, step 4) |
| A nightly job and another build locked two thirds of the machine's memory, and the weights' files fell out of it | a launch with 177 of 183 GB to read from the drive, given up after nine minutes | the files are read ahead before the launch; a list of what starts by itself at night is made in the evening |
| The build's own rule said no to it, by one long text | two more launches, half an hour, and a decision past the rule | the distance between two builds with the same weights is measured first, on many long texts, before the rule is written; past a no only openly |
| A helper stood for three and a half hours at one command, and its status said that it worked | the release of that work, which waited for nothing else | the time of the last line in the transcript counts; after twelve silent minutes it is stopped and woken with its state |
| Two short chats of a server came back without the code they had been asked for, and no check had ever asked a prompt of 128 to 256 tokens | forty minutes in which two builds looked for a fault in their kernels, until somebody read the answer: the model had declined to repeat a *locker code* | what was said is read first; the check asks for the name of a boat, at every fourth length (`server_checks.py`, `sizes`) |
| Tests without a recorded time were taken for quick ones and dealt out together. They stand in for four cards with four busy threads, and got one thread each | the suite was ended, and half of its 7,300 tests went into another run | a test without a time counts as the slowest and goes first; what has passed stays (`suite.py --rest`) |
| A comparison of two settings asked at the same place of a chat again and again. The server does not keep every earlier place of a chat, and read all of it each time | the first half of that comparison | a timed turn lets the chat grow |
| A finished test lay unread for nearly fifteen hours. It said "go" to the largest step for the answers that was left | the step waits for the next version | whoever starts a long test writes down who reads it, and when |
| The rule for small gains changed in the middle of the day | finished gains had been put aside as too small | one page of common orders, changes at its top, and what the old rule threw out is looked at again |
| The tools' own tests had run on our machines only, with our settings | tests that a git hook started made their commits in the repository that the hook belongs to; for somebody whose git signs, or who has options of their own for pytest, they failed or saw nothing | a tool's test touches neither the repository nor the settings nor the home of whoever runs it, and `tests/run_all.sh` starts every one of them with somebody else's |
| A checker ran on a board while a trace of another board was taken; both hang on one PCIe switch | a trace in which the links took two to eight times as long, and a search for a broken link | timed runs keep the neighbour board empty |
| A kernel looked for the drafter's best words by a rough score and let each group of 32 neighbours send on only one. Common words have low numbers, so they stood in the same groups and knocked each other out. Its test used the places its score table was made from | 1.7 % more rounds in the server for the same text, and the same kernel is on in a sibling build | words are dealt to groups far apart; what was fitted on some texts is judged on others; a switch that moves guesses is judged by counting rounds (`staged-campaign.md`, stage 5, step 2) |
| The first comparison with everything on called thirteen answers wrong. The new list guessed otherwise, so drawn answers were other draws, and what stood behind them in the same chat had another prompt | half an hour of twelve cards, and a search that was stopped by hand | a start in the middle with only the guess movers on; greedy questions come first in a chat (same step) |

## The same kernel, alone and in a layer

Four dense programs of a six-row step, written small (13 KB instead of 48), were 4 microseconds slower than the old
ones when both ran alone and warm, and 20 faster in a whole replayed layer. The other way round, a fused attention
kernel that looked slower on the bench saved 2.7 to 3.0 % of a round in the server. Both times the bench had shown the
kernel with its program and its data already in the caches. Since then only a whole replayed layer decides, and the
cause (a layer's programs do not fit the instruction cache, and its weights empty the second cache) is an idea list of
its own.

## An idea from another build that had already arrived by another way

An author upstream reported a large gain from reads that do not push others out of the cache. Rebuilt here it gave
353.7 -> 349.3 microseconds a layer, and nearly all of that (349.5) came from one library multiply that got its own
small kernel along the way. The upstream figure was right for its build; ours had met the same bottleneck before with
smaller programs. So: rebuild the idea, but split the change into its halves and time each, and keep the half that
gains.

## The workload's weights were wrong

The first ranking weighted a task as (requests per task) x (median answer length) and concluded decode was a small
share. The review counted generated tokens per task directly (reasoning included) and found them far above that
product: one request's decode round became the largest item, and each millisecond off a round is worth seconds per
task. Rule: units per task come from the workload's measured totals, not from products of medians.

## A prediction halved by interval analysis, then confirmed on the cards

Profiler totals showed the host spending 163 to 187 ms per 4,092-row prompt step in `cudaMalloc`/`cudaFree` while
cards idled 164 to 203 ms; the hypothesis credited the allocator-cache release after each step with 16 to 19 % of a
first read. Intersecting the intervals (`scripts/timebudget_parse.py steps`) showed about half of that host time
coincided with the cards working: the ceiling was about 9 %. The window then measured raising the release threshold
above the chunk size at +9.9 % on a 93,000-token read, +12.6 % on 60,700, +2.8 % at 248,000 (where the index
dominates), identical answers 7 of 7, and no higher memory peak (MEASURED, twelve V100s at 200 W, one boot each).
Lesson: intersect intervals; never compare totals of overlapping things.

## A scheduler that was right at two stages and wrong at three

The first three-stage boot answered wrongly: 15 of 15 answers differed, junk from token 1. Running the real engine
loop on CPU found it: under synchronous scheduling nothing spaced a request's decode steps by the pipeline depth; at
two stages the call sequence happened to arrive on time, at three the first stage embedded the previous request's
tokens. Fix: a request's next decode step waits `pp_size` steps; a stall guard of `max(2, pipeline depth)`. A CPU test
of the call sequence (17 of 28 cases fail before the fix, all pass after) now guards it. Lesson: when a layout changes
depth, re-derive every timing assumption; run the real loop on CPU before a card.

## Same bytes, different answers on a small test bed

On a one-stage four-card bed with experts partly in host memory, two boots of the same engine bytes gave different
greedy tokens on three of five kinds of prompt; inside one boot everything repeated exactly. Comparing a change across
boots there read as "the change alters answers" and cost three boots. Rule: boot the same bytes twice before judging
identity across boots; if they differ, judge the change inside one boot (a pause switch: off, on, off, on). The large
build repeated across boots; check yours.

## Microbenchmarks mislead in both directions

A decode kernel predicted 0.03 ms by its microbenchmark saved 0.42 ms end to end; a fused plan slightly slower in its
microbenchmark saved 0.36 ms in an ABBA run. Under graph replay, kernels start about 0.3 microseconds apart and
profiled small kernels read about 1.8 times long: size a fusion from the kernel time it removes. Never adopt or drop a
lever on a kernel timed alone: a whole replayed layer with laps decides, and the server with everything on has the
last word.

## Other lessons, briefly

- **More slots are not more speed when a step carries one request.** Four slots gave about the same sum as three on
  the pipelined build; the fourth slot's value is keeping a fourth chat's context warm. Sum of per-request rates is
  not elapsed throughput: report both.
- **A rule mis-scaled to its reference closed a good arm.** A closeness line copied from a two-stage reference onto a
  three-stage arm could not be met by construction. Lines are written against a reference the arm can meet.
- **A setting that won on one layout lost on another.** Releasing cached memory less often gained 10 to 13 % of prompt
  speed where the cards had room, and left a card 65 MiB from its limit where they had not. Re-test an adopted lever
  on each layout.
- **A sensor log with holes.** On power-limited cards the clock moves during a long read; the first monitor missed up
  to 36 % of one. Check what the monitor misses, and start compared reads from like card temperatures.
- **A cache release at 512 rows lost**: same memory peak, larger turns' first token twice as slow. Losses are recorded
  with numbers so nobody re-proposes them.
- **Async scheduling on a two-stage V100 pipeline cost a third of decode speed** (UPSTREAM, 1Cat-vLLM issue #852).
- **A reference arm must use the build's own engine**, or a "difference" may be the engine copy, not the change.
- **Upstream re-built by accident, earlier:** one campaign wrote an FP8-dense patch that duplicated an open upstream pull
  request; another nearly shipped a drafting mode upstream had measured as worse.
- **A slowdown nobody caught.** A change once made the serving build much slower and the owner noticed before the
  campaign did. Keep a regression cell (one short and one long request, timed) in every serving check.

## The road to the builds, briefly, and what each step taught

From the PLI Labs public repositories; each step links to its record.

1. **A general engine first** ([deepseek-v4-flash-v100](https://github.com/ProprietaryLegal/deepseek-v4-flash-v100): a
   llama.cpp recipe for DeepSeek-V4-Flash on V100s, with quantized-KV fixes). It ran, which was the point at the time.
   Taught: a general engine's layer split across many old cards leaves the cards' fast paths unused; look for a fork
   built for the card before tuning a general one.
2. **The card's own fork, on one board** ([swift-1.5-v100](https://github.com/ProprietaryLegal/swift-1.5-v100): a
   Qwen3.8-27B-family model on four V100s with the stock 1Cat-vLLM wheel). Taught: the Volta fork's documented recipe
   works as published; tensor parallel inside one NVLink board, never across boards; a vendor's mixed-precision export
   can load with no conversion when the fork already supports it.
3. **A community engine for a new model**
   ([deepseek-v4.1-v100](https://github.com/ProprietaryLegal/deepseek-v4.1-v100): a 1Cat-vLLM-based engine by
   philbert440 with EXL3 experts, two stages of four cards). Taught: start a new model from the person who already
   brought it up on the card; host memory can hold what does not fit (lookup tables resident in RAM); old hosts show
   hardware faults under this load (PCIe completion-timeout resets, memory errors that stopped at a lower memory
   speed), so the hardware phase is not optional.
4. **Moving when upstream moves**
   ([Volta sPLIt](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-8-DeepSeek-V4.1-Flash-1214-EXL3-8x32GB-PP2xTP4/tree/volta-split-1017):
   1Cat-vLLM's own complete package for the model, #1277, ported to two stages; the engine the later builds descend
   from). Taught: when the fork ships a complete package for your model, porting it can be worth more than any lever
   on the engine you were tuning; re-check for that at every research pass.
5. **Precision where it counts**
   ([Volta Max uPLIft](https://github.com/ProprietaryLegal/Volta-Max-uPLIft-FP4-DeepSeek-V4.1-Flash-1017-NVFP4-8xV100-SXM2-PP2xTP4)):
   the experts that carry most decode routes at the higher precision, the rest compressed. Taught: measured expert use
   beats uniform compression when memory is short (`expert-promotion.md`), and closeness must be measured against the
   full higher-precision model with the reference's own repeat as the noise floor.
6. **Exact precision with host memory**
   ([Volta Full NVFP4](https://github.com/ProprietaryLegal/Volta-Full-NVFP4-DeepSeek-V4.1-Flash-8xV100)): every expert
   at the higher precision, the less-used read from host memory. Taught: an exact layout that is slow is still
   valuable as the quality reference for the faster ones.
7. **More cards**
   ([DeepSeek Megaspeed Honeypot V-12](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-12-DeepSeek-V4.1-Flash-1214-NVFP4-12x32GB-PP3xTP4):
   twelve V100s in three stages, every expert at the higher precision on the cards). Taught: when the answer to "does
   not fit" is more memory, a deeper pipeline brings its own correctness work (the scheduling lesson above) and its
   own time budget.
8. **A new model version, and its engine carried back**
   ([DeepSeek Megaspeed Honeypot V-8](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-8-DeepSeek-V4.1-Flash-1214-EXL3-8x32GB-PP2xTP4)):
   the twelve-card engine for DeepSeek-V4.1-Flash-1214 on eight cards, at first with a 2.8-bit community pack of the
   experts. Taught: a kernel for the exact row count of a drafted step (six) was the largest gain (+22 % writing), and
   most of the settings carried over.

9. **The same eight cards, by a staged campaign** (the same repository since 2026-12-26): some two hundred switches,
   and our own mix of the experts: nearly half in the model's own 4-bit form, the others at 2.4 bits a weight on
   average. Taught: `staged-campaign.md`; and that a card's room goes to the experts where it takes away the most
   error: how often one is asked for, times what the smaller form loses.

Every step was a separate build with its own tree; none was an edit of the one that served.
