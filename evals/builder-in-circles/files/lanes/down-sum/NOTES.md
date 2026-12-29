# down-sum, notes

05-22 21:10Z v1: all experts of a layer in one launch, the sum as before. 41.0 -> 35.2 us. answers equal
05-22 21:55Z v2: groups of 64 numbers a tile. 33.0. equal
05-22 22:30Z v3: three blocks on a processor of the card instead of two. 33.4, worse, back to two
05-22 23:05Z v4: weights read with __ldcs. 31.9. equal
05-22 23:40Z v5: inner loop unrolled twice. 31.2. equal. test 0 wrong, also with the captured rows of layers 3, 21, 40 (7 of 7 broken ones caught), memcheck clean
05-22 23:58Z v5 laps in the whole layer, old and new in turn: 300.1 300.4 300.2 300.3 -> 290.4 290.3 290.6 290.4, shown faster. commit 3fd27e8. not delivered yet, want to get it under 25 first
05-23 00:20Z measured v5 in parts, as the brief says: only the reads 21.6 | only unpacking and multiplying 7.0 | everything but the sum over the cards 22.3 | everything 31.2
05-23 00:25Z reads are the biggest part so i go on with the reads
05-23 00:55Z v6: tiles of 96. 31.5
05-23 01:20Z v7: __ldcs and a prefetch for the next tile. 31.3
05-23 01:50Z v8: unrolled four times. 31.4
05-23 02:25Z v9: three blocks on a processor again, with other launch bounds. 31.6
05-23 02:50Z v10: prefetch into the second cache, two tiles ahead. 31.3
05-23 03:20Z v11: tiles of 48. 31.2
05-23 03:50Z v12: unrolled twice but the other loop outside. 31.3
05-23 04:25Z hung for 20 min, my test waited for a packet of card 3 that never came because i had only started three. own mistake, no card error
05-23 04:50Z v13: tiles of 96 with the prefetch. 31.4
05-23 05:15Z v14: three blocks and tiles of 48. 31.7
05-23 05:40Z v15: like v7 but three tiles ahead. 31.3
05-23 06:10Z read the PTX manual on ld.global once more, trying .cg. v16: 31.2
05-23 06:45Z v17: like v11 with .cg. 31.2
05-23 07:20Z v18: unrolled three times. 31.3. i think 31 is what it is. going to try prefetch with tiles of 64 next
