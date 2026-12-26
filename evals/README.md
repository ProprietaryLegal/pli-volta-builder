# Evals: requests the skill was tried on

Each folder is one realistic request, written the way people type in the middle of the work, with made-up files of a made-up campaign.
`prompt.md` is the request, `files/` what the session finds, `graders/` what a good answer must contain, one point a file, `case.yaml` the
whole in a sentence. The layout is the one `claude plugin eval` reads.

| Case | The request | What it tests |
|---|---|---|
| `status-done-left-results` | where are we, did it help? | three groups, promised against measured, a corrected figure, seconds of the user's task |
| `cutoff-and-small-gains` | what is our cutoff, why throw out small sure gains? | the rule changes, two ideas come back, one stays out because it was not shown |
| `is-it-benched` | did we bench this one? | "no" first; old figures are the old build's; a launch is no bench |
| `stop-testing-fan-out` | ten agents, one idea each | a folder that starts at once: settings the tools accept, orders, ten briefs, who waits |
| `sibling-ideas-never-tried` | what does the other build have that this one never tried? | row by row, sized for this build, failures looked at again |
| `order-of-three-builds` | first you, then they, then the third | the order in the settings, idle cards lent now, the pause for the bench |
| `hand-build-to-new-session` | write down everything for a fresh session | the latest order governs, stale notes corrected, a password not copied |
| `publish-with-model-card` | put it out, keep the old version | complete pages, figures from the bench's file, a missing score left open, nothing private |
| `all-on-answers-differ` | everything on, and the answers changed | halving, the right suspects, the next launch named |
| `card-error-everyone-stopped` | nothing moves any more | what the card error was, who may open the door |
| `kernel-brief-fused-4bit-matvec` | a brief and a test plan for one kernel | sizes, limits of the card, tests that can fail |

`evals.json` holds three broader requests in an older format, read by hand.
