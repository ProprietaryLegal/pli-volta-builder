# kiln-serve by `tdarrow`, read 2026-04-02 at commit 7c1f0aa

Licence GPL-3.0.

The writing trick (`echo_guess.py`): before each step it looks for the last three words of the answer in the whole chat. If they stood there before, the words that followed them there are offered as the guesses of this step, and the model checks them like the drafter's own guesses. If not, the drafter guesses as always. The search runs on a processor, 0.05 ms a step.
Their figures: writing 18 % faster when editing code, 2 % on prose, two RTX 3090, their 8B model.
