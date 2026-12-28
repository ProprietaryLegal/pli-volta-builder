# Evals: requests the skill was tried on

Each folder is one realistic request, written the way people type in the middle of the work, with made-up files of a made-up campaign.
`prompt.md` is the request, `files/` what the session finds, `graders/` what a good answer must contain, one point a file, `case.yaml` the
whole in a sentence or two. The layout is the one `claude plugin eval` reads.

| Case | The request | What it tests |
|---|---|---|
| `status-done-left-results` | where are we, did it help? | three groups, promised against measured, a corrected figure, seconds of the user's task |
| `cutoff-and-small-gains` | where is the cutoff, why is a small sure gain thrown away? | the rule changes, two ideas come back, one stays out because it was not shown |
| `is-it-benched` | did we bench this one? | "no" first; old figures are the old build's; a launch is no bench |
| `compare-with-the-best-others` | how much faster since the start, and is that good next to what others get? | gains with their conditions; the one published result that can be compared, the others left out with the reason |
| `optimize-it-nobody-swept` | optimize it, kernel by kernel | what others have is read, judged and taken in before a builder starts; the largest idea of the own list is there already |
| `stop-testing-fan-out` | ten agents, one idea each | a folder that starts at once: settings the tools accept, orders, ten briefs, who waits |
| `sibling-ideas-never-tried` | what does the other build have that this one never tried? | row by row, sized for this build, failures looked at again |
| `agent-and-card-for-the-other-build` | what is that trick, would the other build gain, have somebody build it | the idea in plain words, sized with that build's figures, its licence, a free card, a brief, the right build's list |
| `ask-me-with-recommendations` | run it day and night, ask me what you need | three to six questions with choices, their cost and a recommendation; nothing asked that is written down |
| `order-of-three-builds` | first you, then they, then the third | the order in the settings, idle cards lent now, the pause for the bench |
| `hand-build-to-new-session` | write down everything for a fresh session | the latest order governs, stale notes corrected, a password not copied |
| `publish-with-model-card` | put it out, keep the old version | complete pages, figures from the bench's file, a missing score left open, nothing private |
| `all-on-answers-differ` | everything on, and the answers changed | halving, the right suspects, the next launch named |
| `card-error-everyone-stopped` | nothing moves any more | what the card error was, who may open the door |
| `kernel-brief-fused-4bit-matvec` | a brief and a test plan for one kernel | sizes, limits of the card, tests that can fail |

`evals.json` holds three broader requests in an older format, read by hand.

## Run one yourself

With Claude Code, from the root of the clone (tried with version 2.1.358 and this very request: 9 of 9, about a minute with its judges; the
longest request takes nine minutes):

```bash
claude plugin eval . --case is-it-benched --scaffold --ablation none --runs 1 --no-publish \
    --allow-tools Read Glob Grep Skill Write Edit
```

- The first time it asks whether you trust the folder: a suite runs on your machine as you.
- `--scaffold` lays the request's made-up files into the test's empty folder (`place-files.sh`, three lines).
- Without `--no-publish` the report also goes to your claude.ai account.
- `--ablation with-without` runs the same request without the skill beside it.
- With `Bash` added to `--allow-tools` the session may also run programs, the skill's tools among them. On Linux that needs `bubblewrap` and
  `socat`; the command refuses to start without them.

With another agent: copy `files/` into an empty folder, put the skill where the agent finds it, type what `prompt.md` says below its second
`---`, and lay the answer beside the sentences in `graders/`.

## How the skill did

`optimize-it-nobody-swept` came with 0.4.0 and has not been run yet; the other cases have not been run again since the pages changed.

On 2026-12-26, with Claude Code 2.1.358 and Opus 5.6 at high effort. Every request went to a fresh session that had either this version
(0.3.0) or the one before (0.2.0), and the made-up files. It could read and write files there and look around with a shell, and start no
program; no cards, no network. Another fresh session of the same model judged each answer against the sentences, without knowing which version
it had seen. One run each.

| Request | 0.3.0 | 0.2.0 |
|---|---|---|
| `status-done-left-results` | 11 of 11 | 10 of 11 |
| `cutoff-and-small-gains` | 10 of 10 | 6 of 10 |
| `is-it-benched` | 9 of 9 | 8 of 9 |
| `compare-with-the-best-others` | 9 of 9 | 8 of 9 |
| `stop-testing-fan-out` | 11 of 11 | 10 of 11 |
| `sibling-ideas-never-tried` | 10 of 10 | 8 of 10 |
| `agent-and-card-for-the-other-build` | 8 of 8 | 8 of 8 |
| `ask-me-with-recommendations` | 7 of 9 | 4 of 9 |
| `order-of-three-builds` | 10 of 10 | 6 of 10 |
| `hand-build-to-new-session` | 15 of 15 | 14 of 15 |
| `publish-with-model-card` | 13 of 13 | 12 of 13 |
| `all-on-answers-differ` | 11 of 11 | 10 of 11 |
| `card-error-everyone-stopped` | 11 of 11 | 10 of 11 |
| together | **135 of 137** | **114 of 137** |

How far to trust that:

- **The sentences come from the author of the pages, and the table is the last of several rounds.** After each round the pages were mended
  where they had led to a poor answer, and some sentences where they had asked for the wrong thing. The version before got no such second
  chance. On the first try it was 93 of 97 against 79 on the first ten requests, and 22 of 26 against 20 on the three that came later (123
  sentences; fourteen were added afterwards, so the table has 137). So the
  table shows that the pages lead to what they describe. It does not show that what they describe is best.
- **One run each:** the same request twice differs by a sentence or two.
- **Where it makes a difference:** the rule for small gains, the order of several builds, questions with a price on every choice. Elsewhere it
  is a sentence or two: a strong model finds most of the answer in the files alone.
- **What it costs:** short answers take the same time (median 45 s against 47 s), and it takes 1.7 times the tokens (median of the thirteen),
  because the session reads the pages.
- **Does it load by itself?** Twenty messages of the kind people type, one run each: it loaded for all twelve about such a build, also the
  short ones ("whats next to make it faster"), and for none of the eight that only look like it (vLLM on a new card, a model card for a small
  classifier, a card for games).
- **What ran last:** eleven of the requests stand here with one round over all thirteen. The other two had missed most in it
  (`all-on-answers-differ` 8 of 11, `ask-me-with-recommendations` 6 of 9). The request page then got a line for the first and a tighter form for
  the second, and they ran once more. Two sentences also went into `SKILL.md` (open the request page before you answer; a look at one launch
  gives no percentage) and some measured facts into other pages; `is-it-benched` ran with those through the command above: 9 of 9. Later the
  order of the launches in `staged-campaign.md` changed, and `all-on-answers-differ` ran twice the same way: 10 and 11 of 11. The miss came
  from a sentence that a judge could misread, not from the answer; the sentence is clearer now. On the finished pages three ran once more:
  `is-it-benched` 9 of 9, `all-on-answers-differ` 11 of 11, `order-of-three-builds` 9 of 10 (the answer lent the idle cards, but did not say
  how many go over at once; the request page asks for that since).
- **The tools in a session's hands:** two requests ran once more with the skill's own scripts allowed. `all-on-answers-differ`: the session
  checked the list with `switches.py check`, began the halving with `switches.py halve` and handed over the settings of the right next launch.
  `order-of-three-builds`: it wrote the order into the settings and `campaign.py check` accepted them.
- **Not tried:** Codex, and a session that has real cards.
