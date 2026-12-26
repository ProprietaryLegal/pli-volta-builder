# Port one of our kernels to another card

Open `LLM-README.md` at the root of the **installed build's exact revision**.
Use its index to go from the library or failing symbol to the entry.
Read its start, build, layout and proof sections and the entry for that library.
Other builds can use the same symbol with different weights or a different switch.

## Find the failing call

1. Save the revision, model and pack, active profile, compiler, driver, target architecture and topology.
   Save the earliest error, the command that produced it and the caller's shapes.
   If the guide is missing, look for the matching public revision. Record any gaps.
   Verify the recipe in the build manifest and trace the switch through the launcher and caller before continuing.
2. Name the failure. A compiler error needs the actual compile line.
   A load error needs the library path, target images, exported symbol and ABI.
   A launch error needs the device guard, launch geometry and synchronized error.
   A mismatch needs the inputs and differing element. A slowdown needs a trace showing this call ran.
3. Work in a separate checkout and build directory. Establish who may use the target.
   Follow [the card rules](at-the-cards.md) on a shared machine.
   No assigned card means prepare the build and the exact remaining commands. Mark device results INCONCLUSIVE.

## Switch it off and get the right answer

Use the entry's off path, including dependent switches. Restart and prove the reference ran.
For a required library isolate the operation and run the mathematical reference on the same captured data.
If the switch changes the weights, decode the original weights independently.
Use the same input bytes, live rows, masks, strides, stream order and peer order on both sides.
Write the rule before testing. Keep exact outputs exact.
For a change of arithmetic state the bound and independent higher precision judge.
See [testing method](testing-method.md) and [kernel building](kernel-building.md).

## Build and decide

1. Start with the entry's single-library command and the target notes in that guide.
   Change the explicit target in a scratch recipe. Check the binary actually contains the intended image.
   Preserve the calling convention and guards. Inspect register spills, shared memory and progress of any waiting blocks.
   Try the smallest change that can work. Test a stock primitive on the same contract when available.
2. Make the entry's deliberately broken variant separately.
   Require a specific wrong value, ordering error or overwritten guard on a real case.
   Failure to compile or reach the call leaves the judge unproved.
3. Follow the build's proof procedure with the clean library, then the actual server.
   A passing component test qualifies that operation only. Report unsupported server paths explicitly.
4. Compare old and new in one warmed run, including conversion and transfers in a complete layer.
   Keep the reference if the gain is inside its normal spread. If the old code cannot run on this card, time a working reference and name it.
   Never turn timings on different machines into a speedup.
5. Fill in [the kernel entry](../templates/KERNEL-ENTRY.md) beside the build's existing entry.
   Keep the prior card's recipe and results. Link the new row from the index if it adds a library.
   Report the working command, proof, limits and how to switch back. Follow the owner's release rules.
