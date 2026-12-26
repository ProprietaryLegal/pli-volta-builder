# notes (mine, messy)

- server runs on 8100, start with `bash run/start.sh` , log run/server.log
- fastsum: lib/fastsum-v1.so in, saves 0.31 ms a round
- router question: a long chat (over 90k) sometimes gives the first word after 6 s instead of 1.4. 3 of 40 times. not the store (same with it off). not heat. ???
- storage box for the old weights: ssh user box, password is Sunflower-Lantern-77, folder /old
- upstream kernel to look at: the attention one, licence Apache-2.0, notes in research/attention.md
- sum order: must stay card 0,1,2,3. if somebody "fixes" that the answers change
- card 3 is the hot one, 78 C on long reads, stop is 80
- the 8 card people are on cards 4-7 until friday, dont touch, their session is called `moe`
- memory left under his line: 700 MiB a card
