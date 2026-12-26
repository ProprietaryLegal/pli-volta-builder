# When the owner writes: what it asks for, and what to do

During a campaign the owner writes short messages, often several while you work, often by voice, seldom with technical
words. This page says what the common ones ask for. The test of an answer: could the owner, who may not be an
engineer, read it once and decide something?

## How to answer

1. **Answer the message that just came, at once, then go on with the work.** It adds to the earlier ones unless it
   changes them. Nothing stops for an answer that takes a minute.
2. **First sentence = the answer.** A question that can be answered yes or no gets that word first. Then the figures,
   then what is not done or not known.
3. **Read before you answer.** The state is in the ledger, the list of switches, the ideas list, the builders'
   progress files, `cards.py status`; not in your memory of an hour ago.
4. **Plain words.** Say "reading a long text" and "writing" beside prefill and decode, seconds and tokens a second
   before microseconds, what a thing does before what it is called. A name of a switch means nothing to the reader.
5. **Every figure with its kind:** measured (on what, when, how often), promised by a part test, estimated, or
   somebody else's. If a figure you gave turns out wrong, say so in the next message, first.
6. **An order is the go.** Do it; do not bring back a plan, do not ask what was already said. "Shouldn't it be X?" is
   an order to make it X if it is not. A real question with no order in it changes nothing on the machine.
7. **When a message can be read in two ways, answer both in one line each** instead of asking which. "Our cutoff" can
   be a time or a percentage.
8. **A bare yes** belongs to your latest open offer. Say in a few words what you now do: "Yes: processors stay awake
   from now on, I measure it with the next launch."
9. **A change of a rule** (what goes in, who uses which card, what to spend) is written with its date into the common
   orders and `BUILD-STATE.md`, told to every builder, and applied backwards: what the old rule threw out is looked at
   again.
10. Never "it is running", "it is saved", "it is published" before you have seen it.

## Where things stand

| Something like | Do | The answer has |
|---|---|---|
| "What is done, what is left, what did we get so far?" | read list, ledger, progress files, deliveries | three short lists: **done** (in the build; or measured and closed, with why), **being worked on** (who, when it should end), **waiting**; then the results so far in seconds of a typical task and in percent of reading and writing, marked as promised by part tests or measured in the whole server; then the next event and its hour |
| "Which ideas are promising? What is in work, what waits? Describe them." | from `IDEAS.md`, sorted by size | one sentence each on what it does for the user, in words without code names, with its size and how sure that size is |
| "What did you build for this one? And how did the search for the best weights end?" | the list of switches; the comparison of weight formats | what is in the build, grouped by what it speeds up; what was tried and lost, with the number; for the weights: which candidates, how they were scored against the original, the winner, by how much, and what it costs in memory |
| "Did you try everything the other build has?" | go through the sibling's list **row by row** (stage 1 of `staged-campaign.md`) | a table: idea, there, here (in, failed and why, never tried, does not apply and why), and what is started now. Not a summary: a general answer brings the same question back |
| "Is there something we found here that the other build never had?" | the same the other way round | the ideas that carry over, their size at *that* build's row counts and cards, what a builder would need; start it if cards are idle and the owner's word covers that build |

## Numbers

| Something like | Do | The answer has |
|---|---|---|
| "Has it been benched? Then show me." | look for a formal bench of *this* build | yes or no first. If no: when it will be, and what is known meanwhile (which launch, which conditions, not a bench). If yes: reading by length, first word on a long chat, writing by kind of text and length, several chats at once, watts |
| "What have we gained, and how do we compare with the best others have?" | own before and after under the same conditions; the best published result for the same model and number of cards, read at its source today | two small tables: ours (before, now, percent, measured how), theirs (whose, date, cards, conditions, link) and one sentence on what is not comparable. Never a claim of being first unless looked up. Never one of the owner's builds against another in public text |
| "What is our cutoff?" | - | both readings: the hour the campaign ends, if one is set; and the rule for gains: shown in every lap beyond the noise goes in, however small, with no percentage; then how small a gain can be shown today |
| "If we know it is a little faster, why leave it out?" | agree if it is shown; change the rule if it said otherwise | the rule as it is now, and which of the ones left out come back in. Keep out only what is not shown, makes answers worse, or costs memory the owner has not given; say which of these it was |
| "Which cards read, are those the fast ones? Give them more power." | read the machine: board of each stage, memory clock, power limit. Do what was ordered if the order names it; otherwise it is the owner's gate | what was so, what is so now, seen on the machine; whether it survives a restart; that figures from before and after are two conditions |

## Go faster, go wider

| Something like | Do |
|---|---|
| "Stop testing. Put a dozen agents on it, use every card." | stage 2 at once: no bench, no whole launch until everything is on. Ideas sorted, one builder each, the door set up, briefs out within the hour. Tell the names of the ideas that started and how many wait |
| "When one is finished, start the next." | a standing order: from now on without asking. Keep the list of waiting ideas longer than the number of free builders |
| "Look at every repository on that list." | open **each one** again; compare with the commit read last time; closed and failed pull requests too. Answer per repository: new or not, what fits us, what it would save, licence. Count them: "61 of 65 read, four are gone" |
| "What is this person's trick? Does it work for our other build?" | read it at its source, with its licence. Two sentences on what it does and why it helps; what they measured, on what; then for the other build: applies or not, why, what it could save. Offer the builder |
| "Give an agent a card and let it do that for the other build." | `cards.py give`, a worktree from the *other* build's engine, a brief, its list for the delivery. Say which card and what the rule for success is |
| "Use at most N agents", "stronger ones", "cheaper ones" | a ceiling, not a target; note it in the state page |

## Decisions that are the owner's

| Something like | Do |
|---|---|
| "Ask me what you need to know about X, with recommendations." | all open questions about it **in one message**, three to six, each: what is decided, two or three choices, what each costs or gives, your recommendation and why. Then go on with everything that does not hang on them. An unanswered question after a while: take the recommendation if it can be undone, and say so |
| a question that touches power, clocks, others' servers, money, publishing | the four gates in `SKILL.md`. An order that names the thing *is* the word |

## Several builds, new sessions

| Something like | Do |
|---|---|
| "Take over this build and finish it." | read its handover whole, check it against the machine, say in two sentences what you understood, go on to the end including the bench and the pages that were ordered |
| "Start a session that takes over the other build and plans everything that could be done there." | write the handover (`templates/HANDOVER.md`) with the orders in the owner's own words; the new session collects first: its own list, this build's list, the third's, then upstream; its builders get idle cards |
| "First finish this one; idle cards to the next; it waits while you bench; afterwards it gets all of them; then the third one." | `many-builds.md`: put the order into the settings, tell all sessions, repeat it back in three lines so that a misunderstanding shows now |
| "So six cards that nobody needs go to the others, right?" | "Yes", and lend them in the same minute |

## Publishing

| Something like | Do |
|---|---|
| "Push the best stable version to the repository we have; keep the old one somewhere in it." | look first: does the repository carry the new name already, how many followers would a rename keep? The old state becomes a branch **and** a tag with one line in the README; the history stays; the new version comes on top as a complete package (phase 10). Never a new repository when they said the old one |
| "Those are weights of our own: full model card, upload, description, links." | the upload with `templates/MODEL-CARD.template.md`: what it is, made from what and how, scores beside the original, how to run it, limits, licence, credits; the code's page and the weights' page link to each other; both read back after the upload |
| "One post for both builds." | the first build's figures, pictures and conditions are kept with its page now; the post is drafted when both are benched, in the owner's voice (`templates/POST.template.md`), and posted by the owner |
| "But first everything has to be in it." | publishing waits; note what is prepared and what each page still lacks; go on optimizing |
| "Improve this skill, put it on all machines, push it." | edit in a clone, tests, one privacy check and one reader who did not write it, push after the owner's word, then `install.sh --update` on every machine and `install.sh --check` to show that they are the same |
