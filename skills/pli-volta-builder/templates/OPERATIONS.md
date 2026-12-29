# Operations: running <build name>

Every command that starts, stops, moves, tests or installs anything, and who may run it.

## 1. Who may do what

| Action | Who | How |
|---|---|---|
| Start, stop or signal a server, send it a request | the owner session only | section 3 |
| Run anything on a card | anyone with an order | through the door: `cards.py run` with <campaign.json> |
| Install into the build's folder | the owner session, while nothing serves from it | <the build's install script> |
| Read logs, plan, tests on the processors | anyone | on copies; not on the serving machine during a bench |

## 2. Ports

`<serve port>` serves users. `<test port>` is for everything that is still being judged; no test ever goes to the first.

## 3. Start, stop, health

    <start command with a settings file and a port>       # <minutes> to ready, <minutes> the first time
    <stop command>                                        # as an operator stops it; afterwards every card is empty, no process left
    <health command>                                      # a round that was completed a moment ago, not a process that lives

What serves is started from <the frozen folder>; its settings are <file>; since <date -u>.

## 4. The full check, and when it is owed

<What it runs, with commands: `server_checks.py`, the fixed questions, the memory of every card.> Owed after any change of
the engine's files, the settings, the number of chats or the memory limit, before users come to it.

## 5. The way back

The build before this one: <folder, settings>, how it is started, how it is seen that nobody changed it.

## 6. The door

`cards.py status`, `run`, `quiet on|off`, `give`, `back`, `open`: who may use which. The agents: `lanes.py list`.

## 7. Card errors

"On a new Xid line or a reset of the machine that nobody planned: stop nothing, start nothing, send nothing, report, wait
for the owner's word." Exceptions only as the owner wrote them, quoted, with their date.

## 8. Power and clocks

The owner's settings, where they are set, when they changed.

## 9. The watch on what serves

What is sampled while users are on it (memory that grows, errors), where, and what is reported at once.

## 10. Files

Where logs, captures and accepted answers lie. Never edit a script while it runs or a library that is open: put the new
one beside it and rename; keep the old one as `<file>.before-<commit>`.
