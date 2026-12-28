# Independent review of <build> at <commit>

You did not build this. Review it read-only: no server, no card, no write outside your own folder `<reviewer folder>`,
no messages to anyone but the owner.

## Read
The plan with every amendment (`documents/plans/PLAN.md`), the kernel and optimization plan, the time budget
(`research/TIME-BUDGET.md`), the harness (`window/`, `tools/`, `tests/`), the judges' code, these copies of receipts
and logs: <paths>, the workload's aggregate shape: <path>, AGENTS.md section 0 (the upstream table).

## Questions
1. What did we measure wrong? (A figure compared across conditions; totals compared where intervals overlap; a weight
   or unit taken from a product of medians; a speed claim inside the spread of the old form.)
2. Which judge could pass something it should not? Try it: truncate an answer, drop a cell, repeat a key, edit a
   prompt at a boundary, feed a cold turn as a hit; for a kernel, break it and see whether its test notices, and list
   every branch on shape or data with the case that covers each side. Report each with a witness script and its
   output.
3. Which prediction rests on a figure that does not support it?
4. Which reference answers which question, and does each quality line use the right one?
5. What optimizations are we missing? Check upstream since our base (<commit/date>), the time budget's largest items,
   the workload's structure, idle hardware.
6. What is untested that the next window assumes?

**Before a launch with everything on (the joined reading), these instead.** Every switch passed alone; look only for
what the others change. Read `switches.json` and the joined engine at `<commit>`.
1. Which two switches touch the same function, buffer, counter or environment line? For each pair: both on, what
   really runs?
2. Which switch is on and never reached with the served profile (row counts, chunk size, number of chats, stage, first
   start against later ones)?
3. What refuses the start, and with which of the served profile's own values? Walk through the start by hand.
4. Which test used a stand-in: a smaller limit, an invented card, one chat? What would differ in the server?
5. Card memory: the sum on the fullest card, and what is taken only later (a longer chat, a first use).
6. What happens at stop, at a second stop signal while the first is being served, at a caller that hangs up, at a
   second start?
7. Is it code you would sign ("Code you would sign" in `references/taking-over.md`)? Name what is dead, there twice, or
   without one owner, and any piece that was copied from elsewhere and fits this build badly.

Give each finding with file and line, and what one would see in the log if it happened. "Would refuse to start" comes
first.

## Report
`REPORT.md` in your folder: up to five findings for the owner first (each labelled RUN, MEASURED, READ or ESTIMATE,
with file and line references and a link to its evidence), then the detail. Put CPU evidence (scripts and outputs)
under `evidence/`. Do not soften: a finding the owner can re-run in a minute is worth more than ten opinions.
