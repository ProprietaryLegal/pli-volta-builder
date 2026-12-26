# Privacy check of <repository or upload>, <commit>

One page for every push of something public. The checker did not build the thing. Not the list itself: it stays
outside of every repository.

## 1. The words that must not go out
`<path outside of any repository>/deny.txt`, one pattern a line, last changed <date>: names of people and clients,
host names, user names, home and mount paths, ports and addresses of the owner's network, session and agent names,
private repository names, card identifiers.

## 2. The machine's check
```bash
python3 boundary_check.py <tree> --deny <path>/deny.txt                    # exit 0
mkdir -p <path>/words && git log --format='%an <%ae>%n%B' <range> > <path>/words/commits.txt
python3 boundary_check.py <path>/words --deny <path>/deny.txt              # exit 0: names hide in commit messages. 3: the range names no commit
git log --format='%an <%ae>%n%(trailers)' <range> | sort | uniq -c         # the publishing account, and no other name
```
Result, with `date -u`: <...>. Every hit that was allowed, and why: <...>.

## 3. The reader's check
Somebody who did not write it reads every changed page, picture, notebook output and file name with these questions:
- Is there a sentence somebody typed in a private chat, a prompt text, an answer of the model to a private question, a
  token id?
- Is there a figure about how the owner uses the thing (counts, hours, lengths of real texts) that is more than an
  average?
- Do logs, tables or pictures show a path, a host, a serial number, a name in a corner?
- Does an example use real data where made-up data would do?
- Is somebody's work used without their name and licence?

Reader, time, what was found and changed: <...>

## 4. What the owner decided
<What may be said about X; what waits (for example something the owner wants to protect first); date.>
