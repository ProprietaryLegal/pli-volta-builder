# Facts about Volta (sm_70) and its neighbours

Read before any plan and before any kernel. Labels: PUBLISHED (the maker's document), UPSTREAM (someone else's
measured number, true for the conditions it states), MEASURED (by PLI Labs, conditions given), ESTIMATE (arithmetic
shown). Check a line again before a decision rests on it, and add what you verify to your build's `AGENTS.md`, section
0, with the date.

**Contents:** The card · What the card gives · What a product of two matrices gives · How memory answers · What an
instruction costs · What sm_70 can and cannot do · What a launch, a load and a wait cost · Many cards · Serving traps ·
Neighbours

## The card

PUBLISHED ([whitepaper](https://images.nvidia.com/content/volta-architecture/pdf/volta-architecture-whitepaper.pdf)),
Tesla V100 SXM2: 80 streaming multiprocessors (SMs), 1,530 MHz at most; 16 or 32 GB of HBM2; 6 MB of L2. Each SM has
64K registers of 32 bits, places for 2,048 threads, 4 schedulers, 8 tensor cores, and 128 KB that L1 and shared memory
divide (up to 96 KB shared; above 48 KB only by request). Up to six NVLink 2 links; the four or eight cards of one
board are linked, boards are joined by PCIe (`nvidia-smi topo -m` shows yours).

## What the card gives

The ceilings a kernel is held against (`kernel-building.md`, "What the card allows"). A library's speed is none, and
neither is the kernel of today.

| What | Figure | Label, conditions |
|---|---|---|
| Read from memory | **868 GB/s**, 114 W while it lasts | MEASURED: one V100-SXM2-32GB, 190 W, ECC on, memory 877.5 MHz, 15 runs; the probe 876. UPSTREAM 879 on a 16 GB card ([v100-skinny](https://github.com/dnv2003/v100-skinny)) |
| Copy, both ways counted | 819 GB/s, 132 W | MEASURED, same card; the probe's plain loop 774. UPSTREAM 822 |
| Both with the memory clock raised to 1,053 MHz | 1,039 and 977 GB/s | MEASURED, same card ([v100-memory-clock](https://github.com/ProprietaryLegal/v100-memory-clock)); one other card failed at it, and clocks are the owner's |
| Reads from scattered places | 391 to 413 GB/s | UPSTREAM, [Martineau 2019](https://research-information.bris.ac.uk/ws/portalfiles/portal/238461898/Final_Copy_2019_06_25_Martineau_M_PhD.pdf) |
| L2; L1 of all SMs | 2,355; 13,340 GB/s | MEASURED, the probe. UPSTREAM 2,321; 161 an SM, shared memory 168 ([Jia et al. 2018](https://arxiv.org/abs/1804.06826)) |
| FP16 tensor cores | 125 TFLOPS at 1,530 MHz; **91** in the tenth second at 185 W | PUBLISHED; MEASURED, the probe: 1,147 MHz, and 97 % of what the cores can do at that clock. A card at 190 W with the memory at 1,053 MHz held 900 MHz (median) through 15 minutes, so about 74 (ESTIMATE) |

*The probe* is `probes/volta_probe.cu` on one V100-SXM2-32GB: 185 W, ECC on, memory 877 MHz, CUDA 12.8, 52 seconds, 29
December 2026. Run it on **your own card**, write its figures into the build's `AGENTS.md` with power limit and memory
clock, and hold your kernels against those.

**One SM in one clock** (MEASURED, the probe): 7.2 to 7.6 bytes from memory, 22 from L2, 123 from L1; 498 of the 512
FP16 multiply-adds. Of FP32 or of integer work alone 61 to 64 results, two warp instructions; taken in turn 68 together,
not 128. Why is not known: do not plan with both at full speed.

**Where the multiply takes over.** 125 TFLOPS / 868 GB/s = 144 FLOP a byte; at 185 W, with 91 TFLOPS, 105. A weight
times M rows is 2M FLOP, so with 4-bit weights the bytes are the limit up to about 36 rows, at 185 W 26 (with NVFP4's
scales 40 and 30), with FP16 up to 144 and 105. Writing (1 to a few dozen rows) is therefore short of bytes and hardly
feels the power limit; reading a prompt (thousands of rows) is short of arithmetic and lives at it. MEASURED on twelve
cards, 150 to 200 W, clock capped at 1,477 MHz, one run: reading +13.7 %, writing within 2 %. Decoding has a price too
(the clock budget in `kernel-building.md`): a decoder that needs more than about 5 results for a 4-bit code is short of
arithmetic even at one row. Unpacking NVFP4 with its scales takes 11 to 11.5 of the 36 integer instructions that 128
bytes of weights leave time for (MEASURED).

## What a product of two matrices gives

MEASURED, the probe's `product`: FP16 in, FP32 sums, 3,072 rows by 20,480 columns, 3,072 deep; blocks of 128 threads, two
an SM, each with tiles of 128 x 128. 100 % is 512 multiply-adds an SM and clock, 4,718,592 clocks here.

| The loop | Share | us | MHz |
|---|---|---|---|
| the multiplies alone, numbers in registers | 96.9 % | 3,855 | 1,264 |
| + each number from the block's shared memory | 97.4 | 4,127 | 1,175 |
| + the next step laid there, a barrier a step | 87.2 | 4,599 | 1,177 |
| + fetched from the card's memory, two steps ahead | 71.4 | 6,173 | 1,071 |
| **+ the sums stored: a whole product** | **67.4** | 6,364 | 1,100 |
| the whole, asking at each multiply whether its row exists | 62.0 | 6,923 | 1,099 |
| the whole, each step fetched only when it begins | 62.3 | 6,448 | 1,175 |
| the whole, its sums stored one by one | 57.3 | 7,264 | 1,134 |
| the whole, its loads evict-first (`__ldcs`) | 28.5 | 12,141 | 1,363 |

- **An uneven launch pays its last round whole.** The same product in fewer blocks, two at once: 480 blocks (6.0 an SM)
  798 us, 66.7 %; 512 (6.4) 973, 54.2 %; 560 (7.0) 1,017, 58.4 %; 640 (8.0) 1,064, 66.9 % (MEASURED).
- A load from shared memory asked for right before its multiply stops it, 79 % of the peak; asked for one step ahead 96
  %, and 3.7 pJ a multiply-add in place of 4.9; from registers 3.4 (MEASURED, eight warps an SM).
- It is a pattern, not a ceiling. Other forms of ours, with 256 threads and tiles that stream through, reached 72 to 76 %
  on 4,096 x 2,048 x 3,088.

## How memory answers

MEASURED in December 2026 with small programs, one V100-SXM2 at a time, 185 W, memory 877.5 MHz.

- **Ask for whole lines.** A loop whose loads each ask for all 128 bytes of a line gets 830 GB/s; one that asks for
  the halves of a line at different times 520 to 760, for quarters as little as 190. One loop lost 40 % by that alone.
- **What others wait for is asked for before the weights.** The loads of an SM come back in the order in which they
  were asked for, over all its warps: one that L2 answers in 220 to 250 clocks waited 1,000 to 4,000 behind weights
  that the other block of the SM had asked for. So first the next task's number and the next inputs, then the weights,
  and of these about 1 MB on its way in the whole card; more than 2.5 MB gains nothing and makes everybody wait. Stores
  and fences do not wait.
- **What all SMs read at the same moment lies 256 bytes apart,** not side by side, and not 512. L2 has 64 slices, and
  each gives one 32-byte sector a clock: the same 1,920 bytes took all SMs 1,336 clocks side by side, 305 laid 256
  bytes apart. (The six bits of a slice's number are the parities of the address bits {8,12,14}, {11,13,15},
  {10,12,16,17}, {11,13,18}, {12,13,16,19} and {12,16,20}; bit 9 is in none.)
- **`prefetch.global.L2` brings 64 bytes, not a line,** and nothing once many blocks ask at the same time: 2.6 MB took
  4,343 clocks cold, 1,622 behind a prefetch every 64 bytes; under load 6,277 with it, 6,065 without, 1,308 after real
  loads of 4 bytes in every 64.
- **Results that lie in L2 cost once more,** about three times their bytes, when weights push them out: 8.6 MB of weights
  took 11,600 clocks, 14,100 behind 512 KB of written results, 16,400 behind 2 MB. Weights read with `__ldcs` are the
  first to go and leave the results where they are: 11,500 and 12,300. (So they do not empty L2 in a test either: use
  plain loads for that.)
- **A fence for the whole system (`membar.sys`) by one thread, never by all:** by every thread of a small launch 75
  us, by one a block 18, by one in six blocks 4.5; the launch without it took 2.9.
- **A word from block to block** takes 365 clocks. The giver writes the results first, then the word with
  `st.release.gpu`; the one that waits reads the word with `ld.acquire.gpu`, then the results (in CUDA C++
  `__nv_atomic_store_n` and `__nv_atomic_load_n`, scope DEVICE). An acquire empties L1; without it the results behind
  the word can be old ones. `atomicAdd` is relaxed too, and `__ldcv` can give what an earlier kernel left in L1.
- **Many blocks that look at the same words get in each other's way:** 64 blocks on 4 KB from four cards took 9.7 us
  without a pause between their looks, 2.1 with one of 20 ns or more.

## What an instruction costs

UPSTREAM, Jia et al., one V100 PCIe, no load; the clocks until the next instruction can use the result:

| Clocks | What |
|---|---|
| 4 | integer add, logic, shift, select, FP32 add and multiply-add; IMAD (theirs 5). MEASURED, the probe: 4.1 for each |
| 6; 8 | two FP16 values at once (MEASURED 6.0); FP64 |
| about 14 | approximations of 1/x, square root, exponent (MUFU); a real division or square root 60 to 130 (Martineau) |
| 19; 28 | a load from shared memory; from L1 |
| about 190; 375; 1,030 | from L2; from memory; from memory when the page's address must be looked up too |

- One `mma.sync.m8n8k4` of a warp is 1,024 multiply-adds: two clocks of an SM. A scheduler starts one every 8.2
  clocks, an integer or two-FP16 instruction every 2 (MEASURED). FP32 sums take four HMMA steps, FP16 sums two, and
  are no slower for it (54 clocks against 64 for 16 x 16 x 16 on a Titan V, UPSTREAM). The sums inside are cut off,
  not rounded ([Fasi et al. 2020](https://eprints.maths.manchester.ac.uk/2774/1/fhmp20.pdf)), so their order decides
  the last bits.
- Warps whose numbers are equal modulo 4 share a scheduler: do not give all the work to warps 0, 4 and 8.
- **Program text.** An instruction takes 16 bytes. A scheduler keeps 768 of them (12 KB); from the SM's 128 KB behind
  it each costs 3.6 clocks, from beyond that 7 (MEASURED). So the hot loop stays under 12 KB, and all programs of a
  layer together under 128: above that every launch fetches its text again, about 100 clocks a KB from L2 and 560 from
  memory (MEASURED).
- Three fresh operands from registers of one parity cost a clock more.

## What sm_70 can and cannot do

- PUBLISHED ([PTX ISA](https://docs.nvidia.com/cuda/parallel-thread-execution/)): the only `mma.sync` shape is
  `m8n8k4`, FP16 in, FP16 or FP32 out. No `ldmatrix` (sm_75), `cp.async` or `redux.sync` (sm_80), no BF16, FP8, FP4 or
  INT8 multiply, no TMA, `wgmma`, `mbarrier`, no pinning of L2. Kernels for Ampere or Hopper need a rewrite, not a
  port.
- What it has and plans forget: loads that evict themselves first (`__ldcs`, PTX `ld.cs`, `.L1::evict_first`,
  `.L1::no_allocate`); `dp4a` and `dp2a`, `fma.f16x2`, `lop3`, warp shuffles; `ld` and `st` with `.relaxed`,
  `.acquire`, `.release`; integer atomics. A vector load or store (four 4-byte values) is not one indivisible access:
  when blocks hand data to each other, tag each 8-byte word.
- Declared (static) shared memory ends at 49,152 bytes: `ptxas` refuses more for sm_70, though not for newer cards. Up
  to 96 KB only as dynamic shared memory, asked for at the launch and allowed for the kernel.
- So every low-bit format (NVFP4, block FP8, GGUF, EXL3) is decoded in software into FP16 operands and pays by the
  **bytes** it saves at the row counts of writing, not by faster arithmetic. "FP4 cannot help on V100" is wrong: an
  NVFP4 kernel ran at 679.5 GB/s at one row (UPSTREAM, v100-skinny QPN2), 77 % of what the card gives.
- Two traps in an inner loop (UPSTREAM, [lapilli-v100](https://github.com/chris83-dev/lapilli-v100), `docs/v100.md`):
  32 lanes that read codes 64 bytes apart meet on 8 of shared memory's 32 banks; an array indexed in a loop that
  halves its step goes to slow local memory even when unrolled, while a recursion of templates keeps it in registers.
- No FlashAttention-2 on sm_70; the Volta forks carry their own attention.
- Toolchain: CUDA 13 builds nothing for sm_70 (PUBLISHED, release notes), so CUDA 12. Check that your PyTorch lists
  `sm_70` (`python -c "import torch; print(torch.cuda.get_arch_list())"`). Triton hardly supports it; 1Cat-vLLM uses a
  fork ([Peuqui/triton](https://github.com/Peuqui/triton)). CUDA C++ for hot paths.

## What a launch, a load and a wait cost

MEASURED in December 2026 on Tesla V100-SXM2-32GB (1,530 MHz, memory 877.5 or 1,053 MHz), one card, CUDA 12, unless a
row says otherwise. One set of programs on one engine: expect the direction on yours, not the digits.

| What | Figure |
|---|---|
| Small kernels launched one after another from the host | 2.1 to 2.3 us apart; 5.4 to 6.0 while anything waits in a second stream; 37 to 42 while other processes load weights over the same host link |
| The same in a recorded graph | 1.2 us each for an empty launch of one block, 1.6 for 160 x 256 threads that store one word each (from the host 2.0 and 2.3 in the same run); a small one 8 to 12 under that load |
| Small pieces from the host in a round, 24 of 512 bytes | 16.4 us as copies, 4.1 when one launch fetches them all; 100 pieces 65.9 and 14.6 |
| An empty launch put between two launches of a layer | 4.7 to 5.3 us; repeated and warm 1.95 |
| In a recorded graph, one chain that parts into two side by side and joins again | gaps of 3.5 and 3.3 us in the main chain, about 6 us a layer; 0.3 to 0.6 between launches of one chain |
| First launch of a kernel in a process, behind a launch of 1.5 s | done after 1,500 ms; once known, 0.5 ms |
| First use of a just-in-time kernel (Triton) with a new form of its arguments | 0.6 ms to 2.9 s inside a user's request; 0.5 to 4.9 ms when compiled at the start |
| A log line that reads a number from the card | the host stands until everything it launched is done: 114 to 122 ms behind 121 ms of work; 0.1 to 0.3 when the number is copied in the stream and read later |
| Blocks that wait for a word in host memory, beside a recorded layer of 326 us | one block: 327 to 328; eighteen on one 128-byte line: 1,665. Beside a small kernel of 30.7 us: 35.2; 404; each with a line of its own 42.9; waiting on the card's own memory 36.4 |
| A real function call (176 bytes of stack a thread) in a kernel of every layer, same sums | the layer 11.5 to 12.3 us longer, 5 of them in the three launches behind it; cause not known |
| Four dense programs of a layer, 48 KB against 13 KB with the same sums | alone and warm the small ones are 4 us slower; in the whole layer 20 us faster (274 -> 254) |
| The same step in one launch or in two, alone; behind another program's text | 28.5 or 29.9 us; 40.0 or 34.0 |
| A question to the driver (one NVML counter) | up to 20 ms: never in the loop that launches |
| Evict-first reads for every large weight of a step | another build, eight cards: 15.6 -> 13.7 ms a round (UPSTREAM, kklouzal's TensorFold fork, its own documents); ours 353.7 -> 349.3 us a layer |
| Evict-first reads of what one block reads once a round; of what several blocks read | the drafter's weights 23 us a round faster; index keys 6.6 us an index layer slower |

**A program that waits can hold back the whole card.** Launches of two streams run side by side only while the
registers, the shared memory and the places for blocks suffice for both, and a launch whose blocks wait for each other
must stand on the card whole. Beside a program that waits for another card's word it may therefore never begin
(MEASURED: 12.9 ms a round in place of 4.8). Let a stream (`cuStreamWaitValue32`) or the processor wait for another
card, never a program.

## Many cards

- Tensor parallelism inside one NVLink board, pipeline parallelism across boards over PCIe. A pipeline step carries
  one request on the engines these builds use, so more slots keep more chats warm but do not batch the writing.
- **NCCL adds in an order that depends on the size** of a sum: a piece that is no multiple of 16 bytes is added
  otherwise than the rest (MEASURED). A sum of your own that must keep the bits follows it.
- **PyTorch's `torch.cuda.empty_cache()` takes free memory from all cards of the process and waits for the current one
  only** (MEASURED): beside another card's running work that is Xid 31. Call it when every card stands still.
- PCIe switches with ACS (Access Control Services) redirect enabled can hang card-to-card transfers until it is
  cleared (MEASURED on the twelve-card build). Check `lspci -vvv` for `ACSCtl` on the bridges above the cards; the
  launcher should refuse to start while a bridge redirects. A reboot can restore it unless a kernel parameter disables
  it.
- **Copies can put words in the wrong place, silently.** MEASURED on the twelve-card host: direct copies between cards
  behind two PCIe root ports lost, in one direction, about 1 % of the words with no error; some had landed exactly
  65,536 bytes too far. One copy command for each 64 KiB passed 31 billion words (5.1 to 5.6 GB/s against 6.5 in one
  piece); `NCCL_P2P_LEVEL=PXB` avoided it too. So before the first boot of a layout, probe every hand-off pair of cards
  in both directions at the sizes the engine uses, and compare the whole message, not only its arrival.

## Serving traps on Volta (UPSTREAM unless labelled)

1. FP8 KV cache forced scalar paged attention on sm_70: +4.82 ms per round (v100-skinny). Do not copy
   `--kv-cache-dtype fp8` from a model card written for newer cards.
2. A decode partition derived from `--max-model-len` taxes every round (up to 2.59 ms at 32,768; v100-skinny
   `results/partition_fix_20260819.md`).
3. Asynchronous scheduling on a two-stage V100 pipeline cost about a third of single-stream decode; sync scheduling
   gave +55 % ([1Cat-vLLM issue #852](https://github.com/1CatAI/1Cat-vLLM/issues/852)).
4. Dynamic FP8 small-shape tuning caused output differences ([1Cat-vLLM
   #1187](https://github.com/1CatAI/1Cat-vLLM/pull/1187)).
5. A block-FP8 dense path wins only up to about 16 rows; dispatch by row count
   ([#1021](https://github.com/1CatAI/1Cat-vLLM/pull/1021)).
6. A draft method corrupted output with its default sampler
   ([#1269](https://github.com/1CatAI/1Cat-vLLM/issues/1269)).
7. Greedy local drafting beat probabilistic drafting by 10 to 25 acceptance points at a sharp sampler setting
   (v100-skinny), but probabilistic drafting won at temperature 1.0 / top-p 1.0 on DeepSeek-V4
   ([#183](https://github.com/1CatAI/1Cat-vLLM/pull/183)): check the conditions before copying either.

## Neighbours (PUBLISHED; verify for your exact card)

| Generation | Cards | Compute capability | Tensor cores | Notes |
|---|---|---|---|---|
| Pascal | P100 (HBM2, ~732 GB/s), P40 (GDDR5, ~346 GB/s) | 6.0 / 6.1 | none | P100 has fast FP16; P40 has very slow FP16 and fast INT8 `dp4a`. No `mma.sync`. CUDA 13 dropped them too. Check whether your engine fork supports them at all before planning |
| Volta | V100 SXM2 / PCIe, Titan V | 7.0 | FP16 `m8n8k4` | this file |
| Turing | T4 (~320 GB/s), RTX 20 series, Quadro RTX | 7.5 | FP16 and INT8/INT4 MMA (`m16n8k8`, `m8n8k16`), `ldmatrix` | 1Cat-vLLM has Turing work (for example #1278); many Ampere-era kernels port more easily than to Volta, but `cp.async` is still missing |

Sources: [CUDA GPUs compute capability list](https://developer.nvidia.com/cuda/gpus), each card's datasheet, the PTX
ISA's per-instruction target requirements. The probe builds for all three (`-arch=sm_60`, `sm_75`) and leaves out what a
card has no tensor cores for. **An RTX 3090 tells whether an `m8n8k4` kernel is right, never how fast it is:** the shape is
only imitated there, with the right sums, at 0.3 to 2.7 % of what its tensor cores can do (MEASURED).
