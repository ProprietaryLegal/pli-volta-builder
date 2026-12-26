# BUILD-STATE: the four-card build of the same model

One stage: all 40 layers on one board of four V100-SXM2-32GB. There is no second board. Experts at 4 bits (another format than the eight-card build): the 60 most used of 256 a layer lie on the cards, the others in the host's memory and are
computed by the processors. Six rows a step. Chunks of 2,048 rows. 2,300 MiB a card free.
Today: 41 ms a round (18 ms of it waiting for the processors' experts, during which the cards are idle), reads 1,000 tokens in 900 ms, a turn's bookkeeping 95 ms.
