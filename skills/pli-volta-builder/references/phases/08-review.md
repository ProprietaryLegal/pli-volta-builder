# Phase 8: Independent review

**When:** after the time budget; in a staged campaign **before the first launch with everything on**; every few days of a long
one; always before a public release; whenever the owner asks.

**Why:** whoever built the harness shares its blind spots. One read-only review found in under an hour a token cache that gave
wrong ids on an edit at its cut, equality judges that passed cut answers, a weighting that under-counted writing, and a
hypothesis twice as large as the intervals allowed. None had been visible from inside.

## Do

1. **Somebody who did not build it:** another model or another person, at high effort, READ-ONLY: no server, no card, no write
   outside its own folder. It reads first what the build should know: the card, the engine's pull requests, the kernel
   repositories.
2. **Hand it the whole record** (`templates/REVIEWER-BRIEF.md`): the plan, the time budget with its recording, the harness and
   judges, copies of answers and logs, the workload's shape, the upstream table. Ask: what did we measure wrong? What are we
   missing? Which judge could pass something it should not? Which prediction rests on a figure that does not support it? Each
   finding with evidence: a script and its output.
3. **What others claim as a win and this build measured as a loss** is looked at hardest: was the port faithful, could the
   measurement see the gain, did a condition differ? "Checked again, the loss stands" is an answer.
4. **A new kernel:** the whole source beside its tests. Which branch depends on a shape or on data, and is each side tested?
   Which broken form would still pass?
5. **The joined reading** (stage 4 of `../staged-campaign.md`): each switch passed alone, so ask only what the others change.
   Which takes the branch another one lives in? What runs once at the first start and never again? Which test used an
   invented value where the served profile has another? Does each switch say that it ran, on every card it is for? What does
   the start refuse, and after how many minutes? Do the row counts and numbers of chats that serve all have a prepared
   form?
6. **The owner session runs or reads each finding again before acting on it,** and writes down which. A finding is evidence to
   check, not an order. Judges are mended first, and what they passed before is looked at again.

**Writes:** `documents/reviews/REVIEW-<date>.md`, without private matter; what was acted on; the fixes. **Gate:** nothing is
adopted before the mended judges have met real answers.
