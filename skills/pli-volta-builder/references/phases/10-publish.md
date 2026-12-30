# Phase 10: Document and publish

**Entry:** any time the build reaches a state worth keeping; publishing only on the owner's word, and only what is not slower
than what the owner has already.

## The formal repository (the structure the PLI Volta builds use)

| File | Holds |
|---|---|
| `README.md` | what the build is, the measured headline figures with conditions, how to run it, the hardware, credits, the byline |
| `AGENTS.md`, `CLAUDE.md` | for every agent: what to read first, the commands, the facts, the rules, what was tried; the second takes the first in and adds a few lines (`templates/`) |
| `documents/plans/PLAN.md` | layout arithmetic, rules, predictions and results |
| `docs/OPERATIONS.md` | who may do what, ports, start, stop, the full check, the crash rule, tools, tests |
| `docs/measurements.md`, `docs/history.md`, `docs/ARCHITECTURE.md` | every figure with date, power and runs; what was tried and what happened; the layout and the data flow |
| `research/` | what was copied in, with origin and sha256 of each file |
| `CREDITS.md`, `LICENSE`, `NOTICE` | every source used, by public handle and link; licences of copied files |

## In this order

1. **The finished build has been benched** on a quiet machine (`../at-the-cards.md`, "The bench"). `results.json` of that bench is
   the only source of figures.
2. **A separate public tree:** never push a private working repository's history. The whole package goes in, or is fetched by its
   own scripts from a pinned public address with a checksum: the engine's source (never only patches over a tree nobody else
   has), the kernels' source with their build, download and conversion of the weights, settings, install, start, stop, a smoke
   test. Of the table above goes what helps a stranger or a stranger's agent; the state page, plans and diaries stay at home. A missing card, driver, file or too little memory gives one plain sentence.
3. **A fresh clone, started as a stranger starts it, before the bench if you can:** an empty folder, the README word by word by
   somebody or something that knows none of your paths, every program cache empty, cold files, no network once everything is
   there. It answers like your own build, at the second start too.
   **Then compare what the clone builds with what was measured:** the kernels (`machine_code.py compare --want same`), the
   sha256 of the converted weights, the settings. A package of ours would have made a slower file of weights than the one on
   the bench, and every test in the work folder had passed; another lacked a library, because a comment named one of its two
   users. What may stay out is read from a running server (`/proc/PID/maps`), never from comments.
4. **Pages from templates:** `templates/README.template.md`, `MODEL-CARD.template.md`, `POST.template.md`. Their marks in double
   braces are filled by `fill_page.py fill` from the bench's file and one of your own (date, commit, sizes, scores);
   `fill_page.py check` finds what is still open. What waits for a figure is an open mark, never a guess.
5. **The older version stays reachable in the same repository:** a branch and a tag with its last commit, a line in the README.
   A rename on GitHub keeps stars, followers, forks, issues and old links (not the address of a project's web page); never make
   a new repository under the old name, for that ends the redirect. Tell the owner in the same message where they are now.
6. **Weights** of your own go up with a full card: made from what, how, scores beside the original, how to run, limits, licence,
   checksums. The weights' page and the code's page link to each other. The folder of the upload lies outside the clone of the
   code.
7. **The privacy page** (`templates/PRIVACY.md`): `scripts/boundary_check.py <tree> --deny <private list>`, then a reader who did
   not write any of it. Out stay host names, private paths, addresses, card identifiers, names of sessions and agents,
   credentials, e-mail, user or client text, generated text, figures of anyone's real traffic, which experts it used how often, logs, weights,
   captures. What is not for the public lies **outside** the folder that goes out: the list of private words, notes, the push
   steps with your paths.
8. **The push,** on the owner's word, in one go. In a fresh clone of the public repository:

   ```bash
   git branch v1-<name> <last commit of the old version>      # and a tag, if it has none
   git rm -rq -- . && cp -a <release>/. . && git add -- .     # forgotten, the new tag stands on the old version
   git commit -m "<what this version is; where the old one is kept>" && git tag -a v2.0 -m "<...>"
   git push --atomic origin v1-<name> main v2.0
   ```

   They have run once before with an empty repository on your own disk (`git init --bare`) in place of `origin`. **Links are
   checked in the public tree,** not in yours: a clean-up had taken files away that pages led to.
9. **Every place with a figure:** the README, the weights' card, the profile, the hub, the page of a sister build. List them once
   (`fill_page.py places LIST results.json`) with what must stand there and what must not: one release of ours changed eight
   places, and two rounds of corrections found the old figure in two of them. Then read the page as a stranger, not logged in.
10. **A post** only if the owner wants one, drafted from `templates/POST.template.md` in the owner's voice, sent by the owner.
11. **Wins and failures go upstream when the owner says so,** with their figures and conditions, as pull requests or issues; their
    reviews are answered.

Fix wording in later commits; do not hold a release for rounds of review. Commits carry the name and address of the account that
publishes and say what changed. Agents tend to add a line that credits themselves, also in commands they write down for later: it
stays out unless the owner wants it.

## The public page (the order owners of these builds asked for)

1. **Speed first:** writing in tokens a second for one request, and for several, by kind of text, at the lengths users run, and the
   longest length that works. Then reading and first word by length. Then closeness to the original, with the reference named. Short;
   history moves to other files; what does not apply is removed.
2. **The build on its own.** Never score one of the owner's builds against another in public text. A build's own before and after,
   its own configurations, and others' figures with their sources are fine.
3. **Every number labelled.** A configuration that was not accepted says its quality is not established; no sentence claims that a
   test mirrors anyone's real use. If a rule of your own said no and the build goes out all the same, the page says what the rule
   was, the figure, and that it was decided afterwards. What was not run from the clone is said, too.
4. **Name:** about five in the pattern of the owner's earlier builds; the owner picks. **Byline** and link as on the earlier ones.
5. A build whose weights or engine can no longer be had, or that was replaced, says so in one sentence at the top and names its
   replacement.

**Writes:** the formal repository, the public tree when ordered, the hub's entry (a link and a summary).
