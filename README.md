# PLI Volta Builder

![PLI Volta Builder: new models on old cards. An agent skill for Claude Code and Codex](https://raw.githubusercontent.com/ProprietaryLegal/ProprietaryLegal/main/assets/builder.png)

**An agent skill that puts a large language model on old NVIDIA cards and then makes it fast.** You own the cards; an
agent (Claude Code, Codex, or another one that reads `SKILL.md`) does the engineering: what fits, how to split it, the
first launch, tests that catch a wrong answer, kernels for the card, a campaign with many builders at once, one honest
bench, and the pages for GitHub and Hugging Face.

It comes from PLI Labs' servers for DeepSeek-V4.1-Flash on eight and twelve Tesla V100 cards: their method, the tools
that carried it, and what went wrong on the way. How it builds a single kernel also follows what NVIDIA published in
December 2026 about agents that write kernels, as far as that holds on a V100.

**For whom:** somebody with one to a dozen V100s (Turing and Pascal with care, newer cards for the method alone) who
wants a bigger model or more tokens a second out of them. You need not be an engineer: the agent asks what only you
can decide and tells you the rest in plain words.

Contents: [Install](#install) · [What to say](#what-to-say) · [The campaign](#the-campaign) ·
[One kernel](#one-kernel) · [The tools alone](#the-tools-without-an-agent) · [What is where](#what-is-where) ·
[What it will not do on its own](#what-it-will-not-do-on-its-own) · [How far to trust it](#how-far-to-trust-it) ·
[Tests, evals, changes](#tests-evals-changes)

## Install

```bash
git clone https://github.com/ProprietaryLegal/pli-volta-builder && cd pli-volta-builder
./install.sh --both          # Claude Code and Codex; or --claude, or --codex
```

| Later | Command |
|---|---|
| bring every installed copy up to date | `git pull && ./install.sh --update` |
| is my copy the same as this clone, and as the one on another machine? | `./install.sh --check` prints a fingerprint: equal fingerprints are equal copies |
| see what would be written | `./install.sh --both --dry-run` |
| test what is installed (no card needed, about five minutes) | `./install.sh --test` |
| remove it | delete `~/.claude/skills/pli-volta-builder` and `~/.codex/skills/pli-volta-builder` |

A copy that you changed by hand, or a folder of the same name that this script did not write, is overwritten only with
`--force`, and is then kept in `~/.local/state/pli-volta-builder/`.

As a Claude Code plugin instead:

```text
/plugin marketplace add ProprietaryLegal/pli-volta-builder
/plugin install pli-volta-builder@pli-volta-builder
```

Any other agent: point it at `skills/pli-volta-builder/SKILL.md`; it opens the other pages when it needs them.

The scripts need Linux, Python 3.10 or later and bash. `campaign.py builder`, `take_delivery.py`, `frozen_test.sh`,
`suite.py --rest` and the walk-through need git, `upstream.py` needs [`gh`](https://cli.github.com) with a login (it
only reads), `suite.py` needs pytest. Nothing runs on a card until you
or your agent start it there.

## What to say

Start a new session in the folder of your build and write as you would to a colleague. In Claude Code the skill loads
by itself, or say `/pli-volta-builder`; in Codex `$pli-volta-builder`.

| You write | It does |
|---|---|
| "I have eight V100s on two boards and 512 GB of memory. Get DeepSeek-V4.1-Flash running on them. I read long documents, one at a time." | takes stock, reads what others have built for these cards, works out what fits, launches the nearest proven recipe, keeps a first set of figures and answers |
| "Make it faster, kernel by kernel." | first takes in and measures what others have built for your model on these cards, and improves on it; then sees where the time of *your* task goes, sizes the ideas that are left in seconds, builds the largest |
| "Is this kernel at its limit?" | works out the least time the card could need, says how near the kernel is, what holds it up and what to try next |
| "Stop testing, put ten agents on it, use every card." | one builder an idea, one door to the cards, nothing launched as a whole until everything is in |
| "What is done, what is left, did it help?" | three short lists, and the gains in seconds of your task, promised and measured kept apart |
| "Is it benched?" | yes or no first, then the figures with their conditions |
| "What did the other build try that this one never had?" | goes through that list row by row |
| "Finish this one, then the others get the cards." | the order in the settings, idle cards lent now, everybody paused during the bench |
| "Take over this build." / "Write the handover." | goes on from the state files alone, or writes the page from which another session can |
| "Publish it, with a model card. Keep the old version in there." | complete pages, every figure from the bench's file, a check for private names; the push waits for your word |

All of them, each with what a good answer is:
[`references/requests.md`](skills/pli-volta-builder/references/requests.md).

## The campaign

Many small exact improvements, each proven alone on one card, all launched together once. A launch of a whole model
takes many minutes and cannot show half a percent; a card can, in seconds.

```mermaid
flowchart LR
  A["1 Take in what others have,<br/>then ideas with sizes"] --> B["2 Fan out:<br/>one builder an idea"]
  B --> C["3 Prove alone,<br/>on one card"]
  C -- "delivered, or closed:<br/>sweep again" --> B
  C -- "exact and faster" --> D["4 Merge<br/>into one list"]
  D --> E["5 Launch everything,<br/>twice"]
  E -- "answers differ" --> H["halve down<br/>to the culprit"] --> C
  E -- "answers equal" --> F["6 One bench,<br/>all else still"] --> G["7 Publish"] --> I["8 Cards to the<br/>next build"]
```

**What goes in:** whatever is exact and shown to be faster, however small. "Shown" means faster in every lap, old and
new in turn, by more than the old form's own spread. Thirty times 0.3 % is 9 %. What is not shown, makes answers
worse, or takes card memory you have not given stays out. One person with one card keeps the order and drops the
crowd.

**See it run, without a card, in half a minute:** `python3 examples/walkthrough.py` plays all stages with the real
tools on a pretended machine. A few of its lines:

```text
$ campaign.py builder gate rope tiles hop sums
  REFUSED: no builder before what others have is swept and judged
$ python3 builders/gate/test_gate.py builders/gate/broken/last-row/gate.py
  DIFFERENT at 1 rows                                   <- the test sees a kernel broken on purpose
$ speed_band.py laps --old 341.0,342.4,340.6,341.9 --new 340.1,341.0,341.2,340.0
  NOT SHOWN: ... shorter in 3 of 4 laps                 <- out for now, and not because it is small
$ switches.py halve switches.json halving.json same
  DECIDED after 3 launches: leave out KEY_TILES. The other 4 passed together.
$ fill_page.py fill pages/README.template.md bench/results.json facts.json --out release/README.md
  NOT WRITTEN: line 4: no file gives a figure named licence
```

## One kernel

It is held against what the card allows, not against its last version.

1. **The limit first.** `probes/volta_probe.cu` measures what your card gives; from that comes the least time the work
   could take, and `speed_band.py laps ... --floor` says how near a kernel is to it.
2. **The judge before the kernel, and frozen.** Real, extreme and overwritten inputs against a reference that is not
   the kernel. It counts only if it also catches kernels broken on purpose (`make_broken.py`, `kernel_judge.py`).
3. **Then hours, in rounds.** `rounds.py` starts a fresh session for each round; it reads the order and the page that
   says where the work stands.
4. **It ends** at 95 % of the limit, or when each missing part is explained and measured. Not at the first version
   that passes.

## The tools without an agent

They are plain programs; each prints its own page when started without arguments.

```bash
cd my-campaign; S=/path/to/pli-volta-builder/skills/pli-volta-builder/scripts
$S/upstream.py sweep                                               # what is new for my model and my cards, everywhere on my list
$S/cards.py setup campaign.json --state state                      # one settings file, from what the machine shows
$S/cards.py run --who me --tag try --tool memcheck -- ./my_test    # waits for a card, watches heat, time and card errors, frees it
$S/speed_band.py laps --old 341.2,341.0,341.4 --new 337.0,336.8,337.1
$S/bench.py run --url http://127.0.0.1:8000 --out bench/today      # reading, turns, writing, several chats; twice
```

The door (`cards.py`) lets a dozen programs share the cards: it queues them, keeps a board free for tests that need
linked cards, stops a test without hurting the others, compares the kernel's log before and after, and lets nobody
start while something is being timed.

## What is where

`skills/pli-volta-builder/` is the skill; the rest of the repository is about it.

| Page | What it is for |
|---|---|
| [`SKILL.md`](skills/pli-volta-builder/SKILL.md) | the entry: what was asked → where to go, the phases, the campaign, the owner's four gates, the rules |
| [`requests.md`](skills/pli-volta-builder/references/requests.md) | what an owner writes in the middle of the work, and what to do |
| [`phases/`](skills/pli-volta-builder/references/phases) | one page a phase: intake, hardware, upstream, layout, first launch, tests, time budget, one change after the other, review, research, publishing |
| [`staged-campaign.md`](skills/pli-volta-builder/references/staged-campaign.md), [`many-builds.md`](skills/pli-volta-builder/references/many-builds.md) | the stages in full; several builds on one machine |
| [`at-the-cards.md`](skills/pli-volta-builder/references/at-the-cards.md) | the commands of all tools, card errors, times that count |
| [`kernel-building.md`](skills/pli-volta-builder/references/kernel-building.md), [`kernel-tests.md`](skills/pli-volta-builder/references/kernel-tests.md), [`volta-facts.md`](skills/pli-volta-builder/references/volta-facts.md) | one kernel: its limit, how it is written and timed; its judge; what the V100 has and lacks |
| [`porting-a-kernel.md`](skills/pli-volta-builder/references/porting-a-kernel.md), [`KERNEL-ENTRY.md`](skills/pli-volta-builder/templates/KERNEL-ENTRY.md) | one of our kernels on another card |
| [`upstream-sources.md`](skills/pli-volta-builder/references/upstream-sources.md), [`taking-over.md`](skills/pli-volta-builder/references/taking-over.md), [`engine-gains.md`](skills/pli-volta-builder/references/engine-gains.md) | whom to read before building, with licences; how to take over their work and leave it better; what paid in other engines |
| [`testing-method.md`](skills/pli-volta-builder/references/testing-method.md), [`decision-table.md`](skills/pli-volta-builder/references/decision-table.md), [`lessons.md`](skills/pli-volta-builder/references/lessons.md), [`standing-rules.md`](skills/pli-volta-builder/references/standing-rules.md) | tests that can fail; what to do at a fork; what went wrong and what it cost; every rule with its reason |
| [`workload-weighting.md`](skills/pli-volta-builder/references/workload-weighting.md), [`expert-promotion.md`](skills/pli-volta-builder/references/expert-promotion.md) | ranking by the users' real task; which experts get the better format |

| Scripts for | |
|---|---|
| what others have | `upstream.py` (pull requests, branches, commits and issues of every repository on your list, a verdict for each at its commit) |
| the cards | `cards.py`, `campaign.py` (the settings; a worktree and a folder for each builder), `launch_queue.py`, `probes/volta_probe.cu` |
| the switches | `switches.py` (the list, its launches, halving), `take_delivery.py`, `hill_climb.py` |
| is it right? | `make_broken.py`, `kernel_judge.py`, `identity_judge.py`, `closeness_judge.py`, `server_checks.py` |
| is it faster? | `speed_band.py`, `bench.py`, `timebudget_parse.py` |
| a long job | `rounds.py` |
| the processors | `frozen_test.sh`, `suite.py` |
| serving and pages | `window_driver.sh`, `serving_record.py`, `log_patterns.py`, `mem_sampler.py`, `fill_page.py`, `boundary_check.py` |

`templates/` has the pages a build and a campaign need, `tests/` the tests of tools, pages and templates,
`agents/openai.yaml` the words Codex shows. In the repository: `examples/` the walk-through, `evals/` requests the
skill was tried on, [CHANGELOG.md](CHANGELOG.md), [CREDITS.md](CREDITS.md), [NOTICE](NOTICE).

The research behind it, the architecture of the card and every optimization of the builds with its fate:
**https://github.com/ProprietaryLegal/volta-v100-research**.

## What it will not do on its own

Four things wait for your word unless you have ordered them by name or given a standing permission: power, clocks and
other hardware settings; stopping a server that others use; publishing; spending money or downloading what you did not
name. On a new card error (an Xid line in the kernel's log) it starts nothing and tells you; you may allow work to go
on after a program's own mistake on healthy cards. It writes no password, card identifier or private name into a page.

## How far to trust it

- **Measured:** figures marked MEASURED come from V100-SXM2-32GB cards on one host, most of them with one
  mixture-of-experts model in an engine of the vLLM family. Each says its conditions. UPSTREAM figures are other
  people's, many from newer cards; ESTIMATE is arithmetic.
- **Experience:** the order of the stages, the size of the crowd, the hours. It worked in our campaigns; we have not
  compared it with another order.
- **The tools** are general versions of the scripts we used, tested without a card (stand-ins for `nvidia-smi`, the
  kernel's log and the server). In this general form they have not carried a campaign yet: start with one small test
  through `cards.py`. `probes/volta_probe.cu` has run on one V100.
- **Not covered:** training; image or speech models; kernels for cards newer than Volta (the method carries over, the
  numbers do not); Windows. AMD and other makers' cards: the campaign and its judges only, the door reads `nvidia-smi`.
- It does not know your engine. The script that starts your server is yours; the templates show the form.

## Tests, evals, changes

```bash
./check.sh quick          # a minute: every tool's own test, the installer, links, open marks, private names
./check.sh                # six minutes: also the door with several builds at once, a test window, the bench, the walk-through
```

[`evals/`](evals/README.md) holds realistic requests with what a good answer must contain, and how the skill did on
them. To change the skill: edit in a clone, run `./check.sh`, try the requests your change touches in a fresh session
with the old and the new version, note it in the changelog. A lesson belongs into the page where somebody will need
it, with its number and its conditions.

## The builds it comes from

- [Volta sPLIt](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-8-DeepSeek-V4.1-Flash-1214-EXL3-8x32GB-PP2xTP4/tree/volta-split-1017): eight V100s, two stages. Superseded in December 2026, kept as a record.
- [Volta Max uPLIft](https://github.com/ProprietaryLegal/Volta-Max-uPLIft-FP4-DeepSeek-V4.1-Flash-1017-NVFP4-8xV100-SXM2-PP2xTP4): eight V100s, as much routed work as fits at NVFP4. Superseded, kept as a record.
- [Volta Full NVFP4](https://github.com/ProprietaryLegal/Volta-Full-NVFP4-DeepSeek-V4.1-Flash-8xV100): eight V100s, every routed expert at NVFP4, the less-used from host memory. Superseded, kept as a record.
- [DeepSeek Megaspeed Honeypot V-12](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-12-DeepSeek-V4.1-Flash-1214-NVFP4-12x32GB-PP3xTP4): twelve V100s, three stages, every routed expert at NVFP4 on the cards. Since December 29, 2026 it runs on [our own engine](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-Engine).
- [DeepSeek Megaspeed Honeypot V-8](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-8-DeepSeek-V4.1-Flash-1214-EXL3-8x32GB-PP2xTP4): eight V100s, two stages, all routed experts on the cards: nearly half in the model's own 4-bit form, the others in EXL3 at 2.4 bits a weight on average. The build of the staged campaign.

Credits: [CREDITS.md](CREDITS.md). Licence: Apache-2.0 ([LICENSE](LICENSE)).

Built by **Nick Mermiges, Esq.**, founder of [PLI Labs](https://proprietarylegal.ai/labs.html) · [proprietarylegal.ai](https://proprietarylegal.ai)
