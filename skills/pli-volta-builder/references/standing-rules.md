# Standing rules, with their reasons

These hold in every phase. Each exists because something went wrong without it, or because the owner of the builds
this skill comes from set it after watching the work. The main page has most of them in one line each; here is why. The
failures themselves are told in `lessons.md`.

## Ownership and safety

1. **One owner per server and per card.** One session (the owner session) boots, stops, signals and sends requests to
   a server and runs whole models. Helpers work on processors, on copies of logs, on a separate test machine, or on
   the machine's cards **through the door only** (`scripts/cards.py run`: one test a card, a time limit, heat and card
   errors watched). *Why:* two sessions acting on one server stop each other's arms, fake slowdowns with their own
   load, and leave nobody accountable for its state.
2. **The owner's word before anything is installed into a serving tree,** or a standing permission that covers it.
   Reading, processor tests, plans and test windows need none. *Why:* the serving tree is what users depend on. A
   permission for a whole sequence ("install everything that passes, in the right order") goes into `BUILD-STATE.md`
   with its date and limits, and what it covers is not asked again.
3. **Another precision, layout, engine or an extra card is a build of its own,** with its own tree and launch option,
   never an edit of the one that serves; before any install the serving build is frozen so that it can be restored
   exactly. *Why:* the owner must always be able to choose which build to launch, and a public page describes one
   clean build.
4. **Test windows need no permission once the goal is set.** "As fast as possible without losing quality" already
   answers "may I test A or B": decide, test, tell the owner afterwards. Other users and programs still get notice
   before a stop, and a window waits for an idle moment.
5. **Card errors.** On a new Xid line in the kernel log or an unplanned host reset: stop nothing, start nothing, send
   nothing; report to the owner and wait. *Why:* a card fault on old hardware can be a power supply, a riser, a hot
   card or a kernel bug; acting before a human looks can turn one fault into a lost board. An exception holds only as
   the owner gave it, written down with its date. The usual one for a campaign: after a program's *own* fault (Xid 13,
   31, 43) on cards that are all as healthy as on the first day, that program is shut out and the others go on; the
   owner is told each time. Never end one process of a test that runs on several cards: the others may still read its
   memory, and that is the next fault.
6. **The owner's four gates.** Stop and ask before: (1) any power, clock or other hardware setting; (2) stopping what
   other people or programs use (notice to them; a test port, or a server only the owner uses, needs no question); (3)
   publishing; (4) spending on a new download or new hardware. *Why:* in every build these were the owner's decisions
   and nobody else's. Tools that go on by themselves stop there too (`hill_climb.py`: WAITING-OWNER).
7. **Never edit a script that is running.** Install a new file under a new name and point the next chain at it. *Why:*
   bash reads a script as it runs; an edit in place changes the running job's next lines.
8. **End only what you started, by its exact number,** never by a pattern.
9. **No card identifiers in any file.** Choose cards by UUID in private settings; what may be published says "card 0
   to 3" and "board A".

## Evidence

10. **Upstream first, and again before every builder** (`phases/01-upstream.md`, `taking-over.md`). No question about
    what a card can do is answered from first principles. *Why:* "Would FP4 help on V100?" was once answered "no" that
    way while an upstream kernel ran NVFP4 at 77 % of what the card reads; and a build that swept only once wrote
    again what others had opened ("Kernels built that others had already" in `lessons.md`).
11. **A rule is written before its data,** with a UTC time, and not changed after. A wrong prediction stays recorded
    as wrong. *Why:* a line written after the data fits the data.
12. **INCONCLUSIVE is not a pass.** A check that cannot decide says so, loudly, and names what is missing. "No
    violation found" and "could not check" are different results. A judge that has seen nothing (an empty list, a file
    it could not read, a folder that is not there) is INCONCLUSIVE; each says how much it looked at.
13. **Fail at once:** no retries, no fallbacks, no longer timeouts. A timeout means something did not happen: find it.
    Nothing is booted twice in one window. An inconclusive or failed round is the start of the next hypothesis,
    launched in the same hour; it is not answered with another gate.
14. **Every pattern meets a real log first** (`scripts/log_patterns.py certify`). *Why:* its absence stopped arms five
    times in one campaign.
15. **Label every number.** MEASURED (what hardware, what power limit, how many runs), UPSTREAM (whose, with the link
    and its conditions), ESTIMATE (the arithmetic shown). A configuration that was not accepted says its quality is
    not established.
16. **A limit is what the card allows, measured,** never the kernel of today or a library's. *Why:* held against their
    own earlier code a kernel of NVIDIA's agents was called finished; it stood at 81 to 88 %, and somebody else's at
    97 % (`kernel-building.md`, "What the card allows").
17. **Compare like with like.** Old and new in one process, or launches of one day at one power limit; for quality,
    when a change moves rounding on purpose, a reference in the arm's own arithmetic or in a finer one. What counts as
    noise is the spread of the unchanged kernel or build in the same run (`scripts/speed_band.py`).
18. **A small gain that is shown goes in,** exact and faster in every lap by more than the old form's own spread.
    *Why:* these builds first had a cutoff (1.8 %, then what two launches can show), and it threw away gains that one
    card shows easily; thirty of them are most of what is left once the large ones are taken. Size only orders the
    work. What stays out: a gain that is *not shown*, worse answers, and card memory the owner has not given.
19. **Read the clock before stating a time** (`date -u`). Times were misstated from memory and had to be corrected.
20. **A test tests what the user will use:** the server's real entry point, the workload's shape (its context lengths,
    turns, chats at once), never short prompts alone. *Why:* two engine kits passed processor tests that went around
    the entry point, and failed on the cards.
21. **Real requests in private measurements, public text in anything shared.** What claims the owner's workload
    replays the owner's real requests on the owner's own machines; stand-ins make it count less. What will be
    published, and any window whose prompts, captures or logs will be shared, uses public text only. The owner's
    requests, their answers and any count derived from them never enter a published file.

## Pace

22. **Launch the proven recipe before validating pieces.** One campaign spent its budget on a runtime of its own while
    a working launch with the upstream recipe was minutes away.
23. **Install what upstream measured; measure your own ideas first.** What its author measured and uses goes in on
    correctness and stability, and is then measured for the record. If your port misses the author's number, suspect
    your port.
24. **Switch on what is proven,** twice: alone on a real card, then together with everything else in the whole server.
    Do not launch the whole model for one switch: the launch cannot see it, and costs every card for a quarter of an
    hour.
25. **Rank by seconds a task of the measured workload,** not by a benchmark.
26. **A test exists to decide something.** What is decided is recorded and not proven again. Nor is a build benched
    that will change tonight. Careful tests of what is known feel like work and find nothing; the search does.
27. **No idle card while an idea is open.** The next idea, or the next build in line (`many-builds.md`), gets it the
    same minute. Only a timed run, a launch or a bench leaves cards empty on purpose.
28. **As many helpers as the owner allows, the work needs and you can watch,** each with a model that fits its task:
    the strongest for a kernel, a design and a review, the most economical for sweeps, logs and test runs. Keep to the
    owner's limit of use and to how often the owner wants to hear from you.
29. **A session keeps nothing in its head.** `BUILD-STATE.md`, `PROGRESS.md` and the plan's amendments hold what the
    next one needs, also when a session ends in the middle. *Why:* fresh sessions that find everything on the disk go
    on better than long ones (`kernel-building.md`, "A long job"). When ownership moves, the old owner lets running
    helpers finish, starts nothing new and writes `HANDOVER.md`; the new one reads it whole, checks the machine
    against it and says what it understood (`many-builds.md`).
30. **Report in the owner's terms:** what is built, tested, proven, next; numbers labelled; what failed and why. **A
    correction is told as loudly as the claim:** a wrong figure, an idea called dead that lives, stands first in the
    next message.
31. **A changed rule reaches everybody, and works backwards.** Write it with its time at the top of the common orders,
    tell every builder, and look again at what the old rule threw out.
32. **Publish when asked, after one privacy check:** one run of `scripts/boundary_check.py` with the owner's list and
    one independent read. Wording can be mended afterwards; the data boundary always blocks.
