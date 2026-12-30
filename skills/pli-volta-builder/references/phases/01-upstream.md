# Phase 1: Upstream first

**Entry:** phase 0's state file exists. And again, each time: before every agent that builds, before the formal bench,
when a session takes a build over.

**Goal:** what others have for this model on these cards is known, taken in, measured and improved here before anything of
our own is planned. No question about what a card can do is answered from first principles.

## What counts as upstream

- the engine's commits since the one this build stands on;
- its pull requests of every state (open ones often hold the newest Volta work, closed ones the failures), and those
  you judged or took whose head has moved since;
- the branches of the people who work on this model that are no pull request yet;
- issues with measurements: somebody's table for the same model on the same cards says what is possible;
- the other engines and the kernel repositories (`../upstream-sources.md`);
- the makers of the model and of its drafter: their pages, their own code for serving it.

## Do

1. **The list.** Copy `templates/upstream.json` into the campaign's folder: the moment of your engine's commit, the words
   of this model and its drafter, each repository with the paths of the code that you run too. Name it in
   `campaign.json` (part `upstream`).
2. **Sweep.** `upstream.py sweep` prints what is not judged, the model's own rows first. A repository of kernels takes a
   minute; the first reading of a whole engine with thousands of open requests twenty minutes and more, so start it in
   the background before anything else. Later readings are short. What could not be read is INCONCLUSIVE, never "nothing
   new".
3. **Judge every row, at its commit** (`upstream.py judge`). Read the body of each that may fit: what it does, its
   figures, and the hardware, power, number of chats, layout and flags they were measured under. The reading may go to
   an economical helper; the verdict is yours. One reason serves many rows of a kind:
   `upstream.py judge 'owner/engine#*' no "tests of their own server" --in tests/`.

   | Verdict | It takes |
   |---|---|
   | `in` | taken into our engine, measured here, and improved; the reason says what it gave and what is better than in its source, or "looked for, nothing shown" |
   | `have` | we do the same already; which switch |
   | `no` | a reason that another reader can check: another card's kernels, a path this build does not run, tried here and slower |
   | `later` | it fits and is not in yet; what it waits for, or which agent has it. "Only memory" and "small" belong here, never under `no`: one day a card needs the room |

4. **Take in what fits, largest first, before any idea of our own.** Onto the one engine that will be launched, author
   and licence kept (`../upstream-sources.md`), then the same proof as a switch of ours: the answers, then old and new
   in laps (stage 3 of `../staged-campaign.md`). **A copy is half the job:** review it before you take it, and improve
   it once it runs, with its own form as the measure (`../taking-over.md`).
5. **A better figure than ours,** anywhere, for this model on these cards: the first row of `IDEAS.md` is why. Compare
   settings, commit, power, kind of text and number of chats, and take what explains the difference.
6. **Read by hand what no tool reads for you,** and go wide: the comments and reviews under the pull requests that
   matter, branches that name the model and are older than your engine's commit, the model's and the drafter's pages,
   the vendor's developer forums, community forums and those in other languages, people known for this hardware, whole
   engines that could replace this one, sibling builds' lists of what failed. Then the hub's front page and research
   index, `../volta-facts.md`, and the published PLI builds closest to your case with their credits.
7. From recipes for other hardware take ideas only, each with the assumption about the hardware that would have to hold
   on yours.

## Writes

- `upstream.json`, and beside it `upstream.rows.json` with every row and verdict. `upstream.py table` prints them as a
  page: that is the **overlap table**, linked from section 0 of the build's `AGENTS.md`.
- Section 0's front-line facts for this build: the card's limits that matter, the formats and where each runs, the
  traps, each line labelled and dated.
- The nearest proven recipe for phase 3: which commit, which pull requests on top, which launch flags, which weights,
  and the speed upstream measured with it (UPSTREAM).

## Gate to phase 2, and to every builder of something of our own

`upstream.py check` ends with 0, and the nearest proven recipe is named. On a list of thousands of rows an agent need
not wait for all of them: `lanes.py start NAME --builds attention,kv` asks for the rows with these words
(`upstream.py check --about`), and refuses until they are judged. A word that no row has is named: try the words others
would use before you believe that nobody has worked on it. An agent that takes in others' work (`--takes-in`) need not
wait for the end of the sweep. Every idea and brief names the nearest work of others, and why it is not enough.

No network where the cards are? Sweep where there is one, and copy `upstream.json` and `upstream.rows.json` over. From a
list that somebody copied by hand make a table with verdicts in Markdown; the tool's own files are written by the tool
alone.

## Common mistakes

- One sweep at the start, and then a week of kernels. Upstream moves by the hour.
- A pull request taken in and never looked at again, for its author goes on; or copied as it stood, with its faults.
- A model card's serving flags written for newer cards (FP8 KV cache is a measured trap on sm_70).
- A figure from other hardware read as a prediction for yours. Write it as UPSTREAM with its conditions.
