# Phase 10: Document and publish

**Entry:** any time the build reaches a state worth keeping; publishing only on the owner's word.

## The formal repository (the structure the PLI Volta builds use)

| File | Holds |
|---|---|
| `README.md` | What the build is, the measured headline figures with conditions, how to run it, the hardware, credits, the byline |
| `AGENTS.md` | Rules for every agent: section 0 front-line facts with the overlap table (`templates/AGENTS.md`), the build's place on the host, the data boundary, git, reporting, the operating rules |
| `CLAUDE.md` | The pinned sections, copied verbatim from AGENTS.md and checked equal by a test: "Building kernels", "Upstream sources", "Kernel research records", "Lever status" (`templates/CLAUDE.md`) |
| `documents/plans/PLAN.md` | Layout arithmetic, the kit, the windows, section 9's amendments (rule, prediction, result) |
| `documents/plans/KERNEL-AND-OPTIMIZATION-PLAN.md` | Where the build stands, the method, the time budget's step 0, the tiers, the closed list, the order of work |
| `docs/OPERATIONS.md` | Who may do what, ports, start/stop/move, the full check, the crash rule, tools, tests, logs, lessons that are rules |
| `docs/measurements.md` | Every figure with its window, power limit, run count |
| `docs/history.md` | Each window in a few lines: what was tried, what happened |
| `docs/ARCHITECTURE.md` | The layout, the kit, the data flow |
| `research/` | The research copied in with origin and sha256 per file (`PORT-MANIFEST.tsv`) |
| `CREDITS.md`, `LICENSE`, `NOTICE` | Every upstream used, by public handle and link; licences of copied files |

## In this order

1. The finished build has been benched on a quiet machine (`../staged-campaign.md`, stage 6). `results.json` of that
   bench is the only source of figures.
2. **Pages from templates:** `templates/README.template.md` for the code's page, `MODEL-CARD.template.md` for the
   weights', `POST.template.md`. They have marks in double braces (the figure's name, a colon, its format), filled by
   `fill_page.py fill` from the bench's file and one of your own (date, commit, sizes, scores). `fill_page.py check`
   finds what is still open. What waits for a figure is an open mark, never a guess.
3. **The older version stays reachable in the same repository**, so that nobody who follows it is lost: a branch and a
   tag with its last commit, one line in the README that says what it was and where it is now. Look first whether the
   repository has been renamed for this already.
4. **A fresh clone, started as a stranger starts it, before the bench** (a fault that is found later costs the bench):
   an empty folder, the README followed word by word by somebody or something that knows none of your paths, every
   program cache empty (the kernels', Triton's, the compiler's), the files not in the machine's memory, no network
   once everything is there. The server answers, its greedy answers equal your own build's, and it does so at the
   second start too. Ours failed where every test in the work folder had passed: a library was missing, because a
   comment named one of its two users; and a list of programs held a type its reader did not know, which only full
   caches had hidden. What may stay out of a package is read from a running server that answers (`/proc/PID/maps`),
   never from comments.
5. **Weights** that are your own go up with a full card (`templates/MODEL-CARD.template.md`): made from what, how,
   scores beside the original, how to run, limits, licence, checksums. The weights' page links to the code's page and
   the code's page to the weights; open both links afterwards in a browser that is not logged in. The folder of the
   upload lies outside the clone of the code: a step that is written down for later and starts inside the clone puts
   sixty gigabytes into its next commit.
6. **The privacy page** (`templates/PRIVACY.md`): the machine's check, then a reader who did not write any of it.
7. The push, in one go, on the owner's word. Its commands have run once before against an empty repository on your own
   disk (`git init --bare`): a forgotten `git add` puts the new tag on the old version, and there it shows. Then read
   the public page as a stranger would and see that clone, download and pictures work.
8. **A post** only if the owner wants one, drafted from `templates/POST.template.md`, sent by the owner. One post may
   cover two builds; it then waits until both are benched, and each stands on its own figures.

## Publishing (only on the owner's word)

1. A separate public tree: never push a private working repository's history.
2. Leave out: host names, private paths, IP addresses, GPU identifiers, session and agent names, credentials, e-mail
   addresses, user or client text, generated model text, figures about anyone's real traffic, per-expert usage counts,
   logs, weights, captures. Describe hardware generically ("a twelve-V100 server").
3. **Push the complete package.** Someone with the stated hardware clones the repository, follows its README alone and
   has a running server. In it, or fetched by its own scripts from a pinned public address with a checksum: the
   engine's whole source (never only patches or kits over a tree nobody else has), the kernels' source with their
   build, the download and conversion of the weights, settings, install, start, stop, a smoke test; one command for
   each step, or one for all. A missing card, driver, file or too little memory gives one plain sentence. A page of
   things not published may list extras, never something the build needs. How to do it right: write the commands
   first, then run them in a fresh clone in an empty container with none of your paths, compare the kernels built
   there with the ones that serve, and start that clone on the cards; what was not run is said in the README. A build
   whose weights or engine can no longer be had, or that was replaced, says so in one sentence at the top and names
   its replacement.
4. Every number labelled; a configuration that was not accepted says its quality is not established; no sentence
   claims a test mirrors anyone's real use. If a rule of your own said no and the build goes out all the same, the
   page says what the rule was, the figure, and that it was decided afterwards.
5. Third parties by public handle, linked, with what is theirs stated plainly.
6. `scripts/boundary_check.py <tree> --deny <private deny list>`, plus one independent privacy read. What is not for
   the public lies **outside** the folder that goes out: the list of private words, the push steps with your real
   paths, notes, open questions. A folder that the owner has named for the release goes out whole, so they do not lie
   in it either, not even beside the pages. A file that says "do not upload" goes up with the rest one day. Then
   publish and give the owner the link. Fix wording in follow-up commits; do not hold the release for review rounds.
7. **Commits** carry the name and address of the account that publishes (set in that clone, not for the whole machine)
   and say what changed. Agents tend to add a line that credits themselves, also in commands they write down for
   later; it stays out unless the owner wants it.

## The public page (the order owners of these builds asked for)

1. **Speed headline first**: decode tok/s for one request (and several together, if concurrency is on) by content
   type, at the context lengths users run, and the longest context that works. Then the long-prompt table (prompt
   reading and first token at each length). Then accuracy (closeness to the reference, with the reference named).
   Short; detail and history move to other files; sections that do not apply are removed.
2. **Describe the build on its own.** Never score one of the owner's builds against another in public text (no "x
   faster than our other build", no "slower than"). A build's own before and after, its own configurations, and
   upstream's figures with their sources are fine.
3. **Name:** offer about five names in the pattern the owner's earlier builds use; the owner picks.
4. **Byline:** the owner's byline and site link on every page, card and model upload, exactly as on the earlier ones.
5. **Upstream:** send the wins AND the failed attempts to the engine fork and the kernel repository, as pull requests
   or issues with their measured numbers and conditions, so others can build on them; check those pull requests'
   status later and answer reviews.
6. **Maintain** the public repository: fix simple reported issues; keep the figures current after a close-out bench.
7. **Posts** (forums, social media) only when the owner asks, in the owner's voice, as past posts show it, and none
   when the owner says not to.

## Writes

The formal repository, the public tree when ordered, the hub entry (a link and a summary).
