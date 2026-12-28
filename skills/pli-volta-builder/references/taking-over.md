# Taking over somebody's work, and leaving it better

For every change that comes from elsewhere: an upstream pull request, a sibling build, an old branch of your own. What
you take is the start. **A copy that runs is half the job; the other half is that it fits this build, is faster or
simpler than its source, and is code you would sign.**

What a plain copy cost us (MEASURED on V100s):

- A trick that gave another build 12 % of a round made our layer slower when we put it on the experts alone: one large
  matrix was still read the old way. With that one too the layer was faster, by 1 %. Two kernels written later came
  without it again.
- A piece that moves work beside a layer made that layer three times slower here (325 to 940 us), because eighteen
  blocks stood waiting for one word. One block as a door in front of them: 327.
- Of three changes to a drafter that all looked right, smaller programs gave 80 us, one join cost 13, another gave
  nothing. Only the laps told which.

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
4. **Now improve it, once, with the source's form as the measure.** Ask of the piece, and then of the whole chain it
   stands in:
   - What is read, written, copied or launched that nobody needs? What is done every time and is the same every time?
   - Who waits for whom, and could that wait stand somewhere else?
   - Which two small programs are one, which large one is two? What has it left out that its own idea asks for?
   - What would the author do with these cards and row counts?

   Old, source and new in turn, in laps, in a whole layer. Keep what is shown, leave the rest out, write down both.
5. **Tell where it came from and what you changed:** the report names the commit, what was left out and why, what was
   wrong, what was improved and by how much against its source; or "looked for, nothing shown", which is an answer. A
   fault you found in theirs goes back to them when the owner says so.

When the source moves, `upstream.py` opens its row again: look whether they found something better than your version.

## Code you would sign

The same for new code. The reader of stage 4 goes through this list, too.

- **One owner** for every buffer, stream, event and counter, and one place that frees it.
- **Nothing dead:** no branch this build cannot reach, no switch nobody needs, no second copy of a function, nothing
  left on the card of what was replaced.
- **States have names and types,** units too. What must not happen raises, with the state in the message. No fallback,
  no retry, no catch-all.
- **The smallest change** that does it, in the function where it belongs. Two switches that skip the same work follow
  one rule, not two.
- **Names and comments in plain words that say why,** with the figure that decided it.
- **A test that would have caught the fault,** through the real entry point, with an expected value from outside the
  code.
- **Small programs:** a kernel carries only the forms this build launches.
