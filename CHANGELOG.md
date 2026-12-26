# Changelog

What changed for somebody who uses the skill. The version stands in `.claude-plugin/plugin.json`; `./install.sh --check` shows which one is
installed.

## 0.3.0 (2026-12-26)

The staged campaign: many exact improvements, each proven alone on one card by its own builder, all launched together once.

**New**
- `references/staged-campaign.md`: the eight stages, from the first idea to the cards of the next build.
- `references/requests.md`: what an owner writes in the middle of a campaign (what is done, is it benched, how small a gain still counts, more
  agents on it, what did the other build try, hand it over, publish it), what to do for each, and how to answer: at once, first the answer, as
  short as the question.
- `references/many-builds.md`: several builds on one machine: who goes first, lending idle cards, the pause for a bench, handovers.
- `references/at-the-cards.md`: the commands of all tools, card errors, times that count, quiet processors.
- Tools, all tested without a card: `cards.py` (one door to the cards for many programs and several builds; `healthy` compares every card with
  the day of setup), `campaign.py` (one settings file; a worktree and a folder for each builder), `launch_queue.py`, `switches.py` (the list of what is on, its
  pair of launches, halving to a culprit; `dry`: would every launch start, asked without a card; `said`: which switches does a server's log
  not show at work?), `take_delivery.py`, `make_broken.py`, `frozen_test.sh`, `suite.py` (a large suite in parallel; goes on
  where it was ended), `bench.py`, `chat.py`, `server_checks.py` (does a server behave, at every length of a short prompt too), `fill_page.py`.
- Templates: settings, list of switches, delivery, ideas, common orders, rule, launches, handover, the code's page, model card, post, privacy
  list.
- What the campaign behind these pages gave, told to its end in `references/staged-campaign.md`: thirty launches with what stopped each, the
  bench against what the parts had promised, a rule of our own that said no; and its lessons, each as a rule with its figure where it is needed
  (rounding between two builds with the same weights, a stranger's first start, a quiet block, files that fall out of memory, a silent helper).
- `examples/walkthrough.py`: a whole campaign with the real tools on a pretended machine, in half a minute.
- `check.sh`, `tests/`, this changelog, thirteen eval cases with files and the sentences a good answer must fulfil, and how the skill did on
  them against the version before (`evals/README.md`).

**Changed**
- **No percentage cutoff any more.** A change that is exact and shown to be faster goes in however small; "shown" is faster in every lap by
  more than the old form's own spread. `speed_band.py` has a judge for laps and one for blocks on a running server; `--cutoff-pct` is 0 unless
  you set one. `hill_climb.py` follows.
- Time is judged in a whole replayed layer or step, not on a kernel alone: programs compete for the instruction cache and the memory.
- `SKILL.md` leads from what was asked to the right page. The description names the short messages of a campaign too, so that the skill loads
  for them, and is still under 300 characters.
- `install.sh`: `--update`, `--check` with a fingerprint, `--test` for what is installed; copies changed by hand are never overwritten without
  `--force` and then kept; a copy from before this version is replaced and kept.
- Kernel page: what a layer does to a kernel, first contact with a card, waits between cards, tests that show that they saw something.
- Facts of the card: what a launch, a load, a wait, a real function call and a program made at its first use cost; the memory clock; processor
  sleep.
- Every tool prints its page when started without arguments. Where a command prints the cards' identifiers
  (`nvidia-smi -L`, `nvidia-smi nvlink`), the page says so.
- Upstream list: new projects, renamed ones, and what each licence allows.
- Publishing in the order in which it works, with a stranger's start before the bench; figures only from the bench's file; an old version stays as a branch and a tag; notes with private
  paths lie outside the folder that goes out; commits carry the publishing account's name.

## 0.2.0 (2026-12-23 to 2026-12-25)

- Kernels: a brief (`templates/KERNEL-BRIEF.md`), a judge that first asks for broken kernels (`kernel_judge.py`), the lessons of KernelBench,
  the builds of December.
- Publishing: push the complete package. Links to Volta sPLIt lead to its branch.

## 0.1.0 (2026-11-17 to 2026-11-24)

- First version: the phases, the references, the scripts with self-tests, templates and evals; the same day the hill-climb loop (design by
  0xSero), `install.sh` for Claude Code and Codex, the owner's four gates, ranking by the workload, hardware readiness, expert promotion,
  standing permissions, handovers.
- One adoption cutoff of 1.8 % in the judges and the texts (gone since 0.3.0).
