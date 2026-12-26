# Changelog

What changed for somebody who uses the skill. The version stands in `.claude-plugin/plugin.json`; `./install.sh --check` shows which one is
installed.

## 0.3.0 (2026-12-26)

The staged campaign: many exact improvements, each proven alone on one card by its own builder, all launched together once.

**New**
- `references/staged-campaign.md`: the eight stages, from the first idea to the cards of the next build.
- `references/requests.md`: what an owner writes in the middle of a campaign ("what is done", "is it benched", "what is our cutoff", "put ten
  agents on it", "what did the other build try", "hand it over", "publish it") and what to do for each.
- `references/many-builds.md`: several builds on one machine: who goes first, lending idle cards, the pause for a bench, handovers.
- `references/at-the-cards.md`: the commands of all tools, card errors, times that count, quiet processors.
- Tools, all tested without a card: `cards.py` (one door to the cards for many programs and several builds), `campaign.py` (one settings
  file), `launch_queue.py`, `switches.py` (the list of what is on, its pair of launches, halving to a culprit), `take_delivery.py`,
  `make_broken.py`, `frozen_test.sh`, `suite.py`, `bench.py`, `chat.py`, `server_checks.py`, `fill_page.py`.
- Templates: settings, list of switches, delivery, ideas, common orders, rule, launches, handover, model card, post, privacy list.
- `examples/walkthrough.py`: a whole campaign with the real tools on a pretended machine, in half a minute.
- `check.sh`, `tests/`, this changelog, ten eval cases with files and graders, and how the skill did on them (`evals/README.md`).

**Changed**
- **No percentage cutoff any more.** A change that is exact and shown to be faster goes in however small; "shown" is faster in every lap by
  more than the old form's own spread. `speed_band.py` has a judge for laps and one for blocks on a running server; `--cutoff-pct` is 0 unless
  you set one. `hill_climb.py` follows.
- Time is judged in a whole replayed layer or step, not on a kernel alone: programs compete for the instruction cache and the memory.
- `SKILL.md` leads from what was asked to the right page. The description also names the short messages of a campaign, so that the skill
  loads for them.
- `install.sh`: `--update`, `--check` with a fingerprint, copies changed by hand are never overwritten without `--force` and then kept.
- Kernel page: what a layer does to a kernel, first contact with a card, waits between cards, tests that show that they saw something.
- Facts of the card: what a launch, a load and a wait cost; the memory clock; processor sleep.
- Upstream list: new projects, renamed ones, and what each licence allows.
- Publishing in the order in which it works; figures only from the bench's file; an old version stays as a branch and a tag.

## 0.2.0 (2026-12-23 to 2026-12-25)

- Kernels: a brief (`templates/KERNEL-BRIEF.md`), a judge that first asks for broken kernels (`kernel_judge.py`), the lessons of KernelBench,
  the builds of December.
- Publishing: push the complete package. Links to Volta sPLIt lead to its branch.

## 0.1.0 (2026-11-17 to 2026-11-24)

- First version: the phases, the references, the scripts with self-tests, templates and evals; the same day the hill-climb loop (design by
  0xSero), `install.sh` for Claude Code and Codex, the owner's four gates, ranking by the workload, hardware readiness, expert promotion,
  standing permissions, handovers.
- One adoption cutoff of 1.8 % in the judges and the texts (gone since 0.3.0).
