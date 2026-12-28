# Taking over somebody's work, and leaving it better

For every change that comes from elsewhere: an upstream pull request, a sibling build, an old branch of your own. **A
copy that runs is half the job; the other half is that it fits this build, is faster or simpler than its source, and is
code you would sign.**

What the second half was worth to us (MEASURED on V100s):

- A trick that gave another build 12 % of a round made our layer 1 % slower with only the experts read that way, and 1 %
  faster once every large matrix was.
- A piece that moves work beside a layer made that layer three times slower (325 to 940 us), because eighteen blocks
  stood waiting for one word. One block as a door in front of them: 327.
- Of three changes to a drafter that all looked right, smaller programs gave 80 us, one join cost 13, another gave
  nothing.

## Five steps

1. **Read it as a reviewer who did not write it,** before a line is copied, and write the answers into `RULE.md`:
   - what is wrong in it, and what its own branch, comments and issues repaired later: take the last state, not the
     first commit;
   - which cases it has that this build does not (they stay out), and which this build has that it never met: other
     row counts, number of stages and cards, weight format, several chats, a second start, rounds that are taken back;
   - what of it we have already under another name.
2. **Bring over the form that is right here,** not the literal one. Author and licence stay in the file
   (`upstream-sources.md`); a licence that forbids copying leaves you the idea.
3. **Prove it like a switch of your own** (stage 3 of `staged-campaign.md`): the bytes, the broken builds, its gain
   here.
4. **Improve it, once.** Its source's form, built for the laps only, is the measure. Ask of the piece, and then of the
   whole chain it stands in:
   - What is read, written, copied or launched that nobody needs, or every time although it never changes?
   - Who waits for whom, and could that wait stand somewhere else?
   - Which two small programs are one, which large one is two?
   - What does its own idea ask for that it left out?

   Old, source and new in turn, in laps, in a whole layer. Keep what is shown, leave the rest out, write down both.
5. **Say where it came from and what you changed:** the report names the commit, what was left out and why, what was
   wrong, what was improved and by how much against its source; or "looked for, nothing shown", which is an answer. A
   fault you found in theirs goes back to them when the owner says so.

## Code you would sign

For new code too. The reader of stage 4 goes through this list.

- **One owner** for every buffer, stream, event and counter, and one place that frees it.
- **Nothing dead:** no branch this build cannot reach, no switch nobody needs, no second copy of a function. (The old path's
  code stays behind its switch while this build serves, and goes with the next one. What it kept on the card is gone as
  soon as the switch is on.)
- **States have names and types,** units too. What must not happen raises, with the state in the message. No fallback,
  no retry, no catch-all.
- **The smallest change** that does it, in the function where it belongs. Two switches that skip the same work follow
  one rule, not two.
- **Names and comments in plain words that say why,** with the figure that decided it.
- **A test that would have caught the fault,** through the real entry point, with an expected value from outside the
  code.
