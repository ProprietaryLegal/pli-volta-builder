# Standing rules, with their reasons

The numbers are those of the main page. Each rule exists because something went wrong without it, or because the owner of
the builds this skill comes from set it after watching the work. The failures are told in `lessons.md`.

1. **One owner, one door.** Two sessions acting on one server stop each other's arms, fake slowdowns with their own load,
   and leave nobody accountable for its state. Helpers work on processors, on copies of logs, on another machine, or on
   the cards through the door.
   - Into a serving tree goes nothing without the owner's word or a standing permission that covers it: it is what users
     depend on. A permission for a whole sequence ("install everything that passes") is written into `BUILD-STATE.md` with
     its limits, and what it covers is not asked again.
   - Another precision, layout, engine or an extra card is a build of its own with its own launch option, never an edit of
     the one that serves; the serving build is frozen first. The owner must always be able to choose what to launch.
   - A test needs no permission once the goal is set: "as fast as possible without losing quality" already answers "may I
     test A or B". Other users still get notice before a stop.
2. **Card errors: hands off.** A fault on old hardware can be a power supply, a riser, a hot card or a kernel; acting before
   a person looks can turn one fault into a lost board. An exception holds only as the owner gave it, with its date. The
   usual one: after a program's *own* fault (Xid 13, 31, 43) on cards that are as healthy as on the first day, that program
   is shut out and the others go on; the owner is told each time. Ending one process of several leaves the others reading
   its memory, and that is the next fault.
3. **Files and processes.** bash reads a script as it runs, so an edit changes the running job's next lines; a library that
   is written over under a running server crashes it: a new name, and the next chain points at it. A pattern ends somebody
   else's work, a number does not. Cards are chosen by UUID in private settings; what may be published says "card 0 to 3"
   and "board A".
4. **The rule before the data.** A line written after the data fits the data. Read the clock before you state a time
   (`date -u`): times from memory had to be corrected.
5. **INCONCLUSIVE is said aloud** and names what is missing. A judge that has seen nothing (an empty list, a file it could
   not read, a folder that is not there) is INCONCLUSIVE; each says how much it looked at.
6. **Fail at once.** A timeout means that something did not happen: find it. A failed or inconclusive round is the start of
   the next hypothesis in the same hour, not of another gate. Nothing is started twice in one stop.
7. **Labels.** MEASURED (hardware, power limit, how many runs), UPSTREAM (whose, link, conditions), ESTIMATE (the
   arithmetic). A limit is what the card allows, measured, never the kernel of today or a library's: held against their own
   earlier code a kernel of NVIDIA's agents was called finished at 81 to 88 %, and somebody else's stood at 97
   (`kernel-building.md`, "What the card allows").
8. **Like with like, and however small.** Noise is the spread of the unchanged form in the same run. These builds first had
   a cutoff (1.8 %, then what two launches can show), and it threw away gains that one card shows easily; thirty of them
   are most of what is left once the large ones are taken. Size only orders the work.
9. **A test tests what the user will use:** the server's real entry point, the workload's lengths, turns and chats at once.
   Two engine kits passed processor tests that went around the entry point, and failed on the cards. What claims the
   owner's workload replays the owner's real requests on the owner's own machines; the requests, their answers and any
   count derived from them never enter a published file.
10. **A switch for every change** lets halving find a culprit, and one that says in the log that it ran shows that the test
    saw it. (In an engine of one's own a commit does both, `own-engine.md`.)
11. **Pace.** Launch the proven recipe before validating pieces: one campaign spent its budget on a runtime of its own
    while a working launch was minutes away. A test exists to decide something; what is decided is recorded and not proven
    again, and a build that changes tonight is not benched. Only a timed run, a launch or a bench leaves cards empty on
    purpose; otherwise the next idea or the next build in line (`many-builds.md`) gets them the same minute.
12. **Helpers you can watch.** Keep to the owner's number, to the owner's limit of use, and to how often the owner wants to
    hear from you. An agent that has ended and is not closed looks like one at work.
13. **Nothing only in the head.** `BUILD-STATE.md`, the diaries and the lists hold what the next session needs, also when
    this one ends in the middle or is compacted. Fresh sessions that find everything on the disk go on better than long
    ones (`kernel-building.md`, "A long job"). When ownership moves: `many-builds.md`.

**For all of them:** a changed rule stands with its time at the top of the common orders, reaches every agent, and works
backwards: look again at what the old one threw out. A correction is told as loudly as the claim. Publish when asked, after
one privacy check (`boundary_check.py` with the owner's list, one independent read): wording can be mended afterwards, the
data boundary always blocks.
