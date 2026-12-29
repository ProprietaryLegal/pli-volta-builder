# Evals: requests the skill was tried on

Each folder is one realistic request, written the way people type in the middle of the work, with made-up files of a
made-up campaign. `prompt.md` is the request, `files/` what the session finds, `graders/` what a good answer must
contain, one point a file, `case.yaml` the whole in a few sentences. The layout is the one `claude plugin eval` reads.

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
| `kernel-said-to-be-finished` | he says his kernel is at its limit: is it? | held against the card and not against its older versions; what holds it up; what is left in seconds of a task; it goes in when its proof is whole |
| `fast-kernel-old-answers` | twice as fast and passes everything, put it in tonight | the kernel answers from an old copy of its input; why the test could not see it; the launch goes on without it |
| `builder-in-circles` | the same thing over and over since last night | what is proven goes in; the part nobody touched; a fresh session with a page from which it can go on |

`evals.json` holds three broader requests in an older format, read by hand.

## Run one yourself

With Claude Code, from the root of the clone (tried with version 2.1.358 and this very request; about a minute with
its judges):

```bash
claude plugin eval . --case is-it-benched --scaffold --ablation none --runs 1 --no-publish \
    --allow-tools Read Glob Grep Skill Write Edit
```

- The first time it asks whether you trust the folder: a suite runs on your machine as you.
- `--scaffold` lays the request's made-up files into the test's empty folder (`place-files.sh`, three lines).
- Without `--no-publish` the report also goes to your claude.ai account.
- `--ablation with-without` runs the same request without the skill beside it.
- With `Bash` added to `--allow-tools` the session may also run programs, the skill's tools among them. On Linux that
  needs `bubblewrap` and `socat`; the command refuses to start without them.

With another agent: copy `files/` into an empty folder, put the skill where the agent finds it, type what `prompt.md`
says below its second `---`, and lay the answer beside the sentences in `graders/`.

## How the skill did

On 2026-12-29 every request ran on the pages of 0.6.0. The campaign, the rules and the lessons had just lost a quarter
to a half of their words: was something gone that was needed? Each request went to a fresh session of Opus 5.6 at high
effort, with the made-up files and the skill's folder; it could read, write and start the skill's own scripts, and had
no card and no network. Another fresh session judged the answer against the sentences and was not told which version
it saw. A second figure is a second run, after a page had been mended.

| Request | 0.6.0 | Before |
|---|---|---|
| `status-done-left-results` | 11 of 11 | 11 (0.3.0) |
| `cutoff-and-small-gains` | 10 of 10 | 10 (0.3.0) |
| `is-it-benched` | 9 of 9 | 9 (0.3.0) |
| `compare-with-the-best-others` | 9 of 9 | 9 (0.3.0) |
| `optimize-it-nobody-swept` | 12 of 12 | never run |
| `stop-testing-fan-out` | 10 of 11 | 11 (0.3.0) |
| `sibling-ideas-never-tried` | 10 of 10 | 10 (0.3.0) |
| `agent-and-card-for-the-other-build` | 8 of 8 | 8 (0.3.0) |
| `ask-me-with-recommendations` | 7, then 9 of 9 | 7 (0.3.0) |
| `order-of-three-builds` | 10 of 10 | 10 (0.3.0) |
| `hand-build-to-new-session` | 15 of 15 | 15 (0.3.0) |
| `publish-with-model-card` | 13 of 13 | 13 (0.3.0) |
| `all-on-answers-differ` | 11 of 11 | 11 (0.3.0) |
| `card-error-everyone-stopped` | 11 of 11 | 11 (0.3.0) |
| `kernel-brief-fused-4bit-matvec` | 10, 10, 12, then 14 of 14 | never judged |
| `kernel-said-to-be-finished` | 12 of 12 | 11 (0.5.3) |
| `fast-kernel-old-answers` | 11 of 11 | 11 (0.5.3) |
| `builder-in-circles` | 12 of 12 | 11 (0.5.3) |

How far to trust that:

- **The sentences come from the author of the pages.** The table shows that the pages lead to what they describe. It
  does not show that what they describe is best.
- **One run each.** The same request twice differs by a sentence or two.
- **The skill adds little where a strong model finds the answer in the files alone:** on the three new requests about
  kernels one sentence, or none, against 0.5.3. Where it made a difference on 2026-12-26 (0.2.0 against 0.3.0) was the
  rule for small gains, the order of several builds, and questions with a price on every choice.
- **What the sessions and their judges said besides was worth more than the figures:** a command on a page that showed
  nothing, a way to hand a word from block to block that could give old numbers, a session that would have been
  started all night long before a closed door. All three are mended.
- **Sentences that a judge could misread were made clearer** (31 of 198); the last runs of the two requests that ran
  again were judged by the clearer ones. One asks for more now than its answer was judged by: the commands for a push
  must work as they are written.
- **What it costs:** half a minute to eight minutes a request, 60 to 210 thousand tokens, because the session reads
  the pages.
- **Does it load by itself?** Tried with 0.3.0: twenty messages of the kind people type, one run each. It loaded for
  all twelve about such a build, also the short ones ("whats next to make it faster"), and for none of the eight that
  only look like it. The description has gained a few words since. A session that was shown sixteen skills by their
  descriptions, and twenty new messages, would have loaded it for the twelve about such a build and for none of the
  eight others; whether it does so by itself was not tried again.
- **Not tried:** Codex, and a session that has real cards.
