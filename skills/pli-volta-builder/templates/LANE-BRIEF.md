# Brief for helper <NAME>: <one-line task>

<For a kernel use KERNEL-BRIEF.md.>

You are a helper of the owner session <owner> on <build>. Read, in order: <the campaign's common orders `ORDERS.md`,
whole>, the build's AGENTS.md (section 0 in full, and section 6), CLAUDE.md, BUILD-STATE.md, then this brief. Where
this brief and the common orders differ, the common orders hold unless this brief says so.

## The task
<What to produce, in one paragraph. The gap that was measured, its cause and the size it is worth, from the time budget; a way
to close it only as an idea.>

**Nearest work of others** (a blank here, and there is no task): <repository#number at commit, or "none">; swept <date -u>
up to <commit> of <engine>, `upstream.py check` passed; what theirs gave here: <MEASURED ..., or why it cannot run here>;
ours is still needed because <...>. <Or: the task *is* to take it over: bring it in, measure it, improve it.>

## What you may touch
- Read: <paths>. Write: only <your folder> and your branch `<exp/NAME-slug>` in your own worktree `<path>`, from
  commit `<...>`.
- Cards: <none / only through the door: `cards.py run --who <NAME> --tag <what> -- <command>`, one card unless the
  test needs links>. You never boot, stop or signal the server, or send it a request. If you need that, ask the owner
  session and go on with something else meanwhile.
- No pushes, uploads, e-mail or other external side effects.

## How you work
- Start from the work of others named above; say what you took, what was wrong in it and what you made better, measured
  against its own form (`references/taking-over.md`). If you find that somebody has the whole of it already, say so at once:
  the task is then to take it over.
- Every new path behind a default-off switch; the off path unchanged.
- Tests go through the server's real entry point (name it); expected values from arithmetic, a specification or a real
  observation, never recorded from your own code. Run every log pattern you write on the real logs at <path>.
- Fail fast; no retries, fallbacks or raised timeouts. A check that cannot decide says INCONCLUSIVE.
- Done means `<exact check command>` printed PASS and you read its output; your own spot check does not count. If you
  think the check is wrong, say so with a witness; do not work around it.
- `PROGRESS.md` in your folder: "Now" rewritten at every stop, so that a session that knows nothing can go on; what was tried; a
  log with times from `date -u`. Runs of minutes go into the background; you never watch one.

## Deliver
`DELIVERY.json` that `take_delivery.py check` accepts (or a patch with sha256 of every file, if that is agreed), the
tests and their output, and a report to the owner: verdict first; what works (with commands); measured numbers
labelled MEASURED / ESTIMATE / UPSTREAM; what does not (exact error); the list of pieces that have never met a server;
open questions.
