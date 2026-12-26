# Changelog

What changed for somebody who uses the skill. The version stands in `.claude-plugin/plugin.json`; `./install.sh --check` shows which one is
installed.

## 0.3.1 (2026-12-26)

Repairs of 0.3.0. Whoever uses `suite.py` or `boundary_check.py`, or has a `window.conf` made from the template, should take this one.

**A judge that has seen nothing is no longer a pass**
- `suite.py` ran no test and ended with 0, as if all had passed, when pytest's settings (`PYTEST_ADDOPTS`, the engine's `addopts`) held a `-q` or
  `-v` of their own; its output then says `0 tests in 0 chunks`. Which tests there are and what became of each is now written down by a small
  pytest plugin of its own, and pytest's print is no longer read. No list of the tests, none that ran, or one without a result: INCONCLUSIVE,
  exit 3. A test whose clearing up fails has not passed, nor has one with a failing subtest. A known failure no longer hides another test whose
  name begins like its own. No process is started without a name any more; pytest would run the whole folder.
- `suite.py --rest` goes on only at the same commit, with nothing changed and no file that git does not know. A run from which it will not be
  able to go on says so, and needs no git.
- `boundary_check.py` called a folder that is not there clean, and a list of private names without a name checked. Both are INCONCLUSIVE now,
  exit 3, and CLEAN says how many files it read. New: it finds links that lead out of the tree.
- `templates/window.conf`: two commands gave the good answer when they saw nothing: no card error for a user who may not read the kernel's log,
  and empty cards when `nvidia-smi` names none. **Copy the two new lines (`XID_COUNT_CMD`, `CARDS_EMPTY_CMD`) into your own file.**
- `window_driver.sh` said that every line passed when there was no line, when one had no command, when the last one had no end, and when a command
  that reads its input (`ssh` does) had swallowed the lines below it. The first two are INCONCLUSIVE now, the others are judged. Without one boot
  check nothing is booted.
- Also INCONCLUSIVE now, exit 3: `fill_page.py check` where there is no page; `serving_record.py` for a configuration that names nothing or has a
  misspelled field; `mem_sampler.py judge` after a single look at the cards; `identity_judge.py` and `closeness_judge.py` when the reference
  answered nothing; `log_patterns.py` on a log of empty lines or with two patterns of one name; `timebudget_parse.py` when the marker matches
  nothing (it summed the whole trace) or the trace holds no work of a card; `launch_queue.py` and `switches.py` with an empty list, and
  `switches.py said` when nothing was on; `bench.py` without a figure. A file that a judge cannot read is 3 too; it was 1, as if the thing had
  failed.
- `make_broken.py` without a fault and `hill_climb.py` without a metric refuse to work, `server_checks.py --callers` asks for two or more,
  `speed_band.py` takes no `nan` for a figure, and `cards.py` knows journalctl's `-- No entries --` for what it is.

**The tools' own tests keep away from what belongs to whoever runs them**
- `./install.sh --test` and `check.sh` failed for somebody whose git signs every commit or has hooks, or who has options of their own for pytest;
  and when a git hook started them they made their commits in the repository it belongs to. They have a git of their own now, and
  `tests/run_all.sh` starts every test with somebody else's settings.
- `campaign.py builder`, `take_delivery.py`, `frozen_test.sh` and the walk-through name a missing git in one sentence.
- The tools start where `PYTHONSAFEPATH` is set.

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
