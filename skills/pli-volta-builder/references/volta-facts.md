# Front-line facts: Volta (sm_70) and its neighbours

Read before any plan. Labels: PUBLISHED (vendor document), UPSTREAM (someone else's measured number, with its source;
true for the conditions it states), MEASURED (on the PLI Labs builds, conditions given), ESTIMATE (arithmetic shown).
Facts change: re-check a line before a decision rests on it, and add what you verify to the build's own `AGENTS.md`
section 0 with the date.

## The card

| Fact (Tesla V100 SXM2) | Value | Label, source |
|---|---|---|
| Streaming multiprocessors | 80 | PUBLISHED, [Volta whitepaper](https://images.nvidia.com/content/volta-architecture/pdf/volta-architecture-whitepaper.pdf) |
| Memory | 16 or 32 GB HBM2, about 900 GB/s peak | PUBLISHED, whitepaper |
| Measured read ceiling | about 879 GB/s read, 822 GB/s copy (V100-SXM2-16GB) | UPSTREAM, [v100-skinny](https://github.com/dnv2003/v100-skinny) results |
| Tensor cores | FP16 only: about 125 TFLOPS FP16 at 1530 MHz boost | PUBLISHED, whitepaper |
| Per SM | 64K 32-bit registers, 2,048 threads, 128 KB L1/shared (up to 96 KB shared, opt-in above 48 KB) | PUBLISHED, whitepaper; [CUDA programming guide](https://docs.nvidia.com/cuda/cuda-programming-guide/) compute capability table |
| L2 | 6 MB | PUBLISHED, whitepaper |
| NVLink 2 | up to six links per SXM2 card; on 4-card and 8-card boards the cards of one board are linked, boards are joined by PCIe | PUBLISHED, whitepaper; check your board with `nvidia-smi topo -m` |

## What sm_70 can and cannot do

- PUBLISHED ([PTX ISA](https://docs.nvidia.com/cuda/parallel-thread-execution/)): the only `mma.sync` shape is
  `m8n8k4` with FP16 inputs and FP16 or FP32 accumulate (and WMMA 16x16x16 on top of it). No `ldmatrix` (sm_75), no
  `cp.async` (sm_80), no `m16n8k16`, no BF16, no FP8, FP4 or INT8 MMA, no TMA, no `wgmma`, no `redux.sync`, no
  `mbarrier`, no L2 pinning or cache hints (all sm_80). Kernels written for Ampere or Hopper need a rewrite, not a
  port.
- What sm_70 does have and plans forget (PUBLISHED, PTX ISA 9.5, read 2026-12-23): `dp4a` and `dp2a` (integer dot
  products, sm_61), `fma.f16x2` (sm_53), `lop3`, warp shuffles, `ld`/`st` with `.relaxed`, `.acquire`, `.release` and
  with L1 eviction priority, integer atomics, cooperative launch. A vector load or store (four 4-byte values) is not
  one indivisible access: when blocks hand data to each other, tag each 8-byte word.
- So every low-bit format (NVFP4, MXFP4, block FP8, GGUF quants, EXL3) is decoded in software into FP16 `mma.sync`
  operands. On Volta a low-bit format pays by cutting the BYTES read at decode-sized row counts, not by faster math.
  "FP4 cannot help on V100" is wrong: an NVFP4 W4A16 kernel ran at 679.5 GB/s, 77 % of the read ceiling, at one row
  (UPSTREAM, v100-skinny QPN2, `results/kernel_matched_20260819.csv`).
- Two traps in a kernel's inner loop (UPSTREAM, [lapilli-v100](https://github.com/chris83-dev/lapilli-v100), `docs/v100.md`): 32 lanes that read codes
  64 bytes apart meet on 8 of shared memory's 32 banks; an array indexed in a loop that halves its step goes to slow local
  memory even when unrolled, while a recursion of templates keeps it in registers.
- No FlashAttention-2 on sm_70 upstream; the Volta forks carry their own attention paths.
- Toolchain: CUDA 13.0 dropped offline compilation for sm_70 and older (PUBLISHED, CUDA 13.0 release notes): build
  with CUDA 12.x. Check that your PyTorch wheel lists `sm_70`
  (`python -c "import torch; print(torch.cuda.get_arch_list())"`). Triton's upstream support for sm_70 is limited; the
  1Cat-vLLM project uses a Triton fork for some Volta paths ([Peuqui/triton](https://github.com/Peuqui/triton));
  prefer CUDA C++ for hot paths.

## The bandwidth law

- ESTIMATE: ridge point about 125 TFLOPS / 0.879 TB/s, roughly 140 FLOP per byte. A weight multiply with M rows does
  about 2M FLOP per weight byte in FP16 terms (more per byte for low-bit weights), so decode (M from 1 to a few dozen
  rows with drafting) sits far below the ridge: decode is bound by bytes read and by per-step overhead, never by math.
  Prompt reading (thousands of rows) is compute-bound.
- Speed of light for a decode change: bytes removed / ~720 GB/s per card (a realistic kernel ceiling), or FLOPs / 125
  TFLOPS for prompt reading. Between two launches of a server less than about 1 % (0.2 to 0.3 ms of a round) cannot be
  seen; in a whole layer replayed on one card a few tenths of a percent can (`kernel-building.md`, "Timing it").
- In the PLI builds' measured decode round, weight bytes were NOT what dominated: kernel count, gaps between kernels,
  small glue operations and the index for long contexts were. Profile before you assume (phase 5).

## What a launch, a load and a wait cost

MEASURED in December 2026 on Tesla V100-SXM2-32GB (1,530 MHz, memory 877.5 or 1,053 MHz), one card, CUDA 12, unless a
row says otherwise. One set of programs on one engine: expect the direction on yours, not the digits.

| What | Figure |
|---|---|
| A recorded layer of a six-row decode step, whole | 326 us; with one block beside it that waits for a word in host memory 327 to 328; with eighteen such blocks on one 128-byte line 1,665 |
| A small mixing kernel beside blocks that wait on one line of host memory | 30.7 us alone, 35.2 beside one block, 404 beside eighteen on one line, 42.9 when each has a line of its own, 36.4 when they wait on the card's own memory |
| Small kernels launched one after another from the host | 2.1 to 2.2 us apart; 5.4 to 6.0 while anything waits in a second stream; 37 to 42 while other processes load weights over the same host link. In a recorded graph 0.3 apart, about 3 us for a small node, 8 to 12 under that load |
| First launch of a kernel in a process, behind a launch of 1.5 s | done after 1,500 ms; the same kernel once known, 0.5 ms |
| First use of a just-in-time kernel (Triton) with a new form of its arguments | 0.6 ms to 2.9 s inside a user's request; 0.5 to 4.9 ms when that form was compiled at the start |
| A log line that reads a number from the card | the host stands until everything it launched is done: 114 to 122 ms behind 121 ms of work; 0.1 to 0.3 when the number is copied in the stream and read later |
| An empty launch put between two launches of a layer | 4.7 to 5.3 us; the same launch repeated and warm 1.95 |
| In a recorded graph, one chain that parts into two side by side and joins again | gaps of 3.5 and 3.3 us in the main chain, about 6 us a layer; 0.3 to 0.6 us between launches of one chain |
| A real function call (176 bytes of stack a thread) in a kernel of every layer, same sums | the layer 11.5 to 12.3 us longer, 5 of them in the three launches behind it; cause not known |
| A kernel's program read ahead as data, right before its launch | nothing: 348.9 us a layer with a dummy read, 349.0 with the program's own bytes |
| Inputs loaded only by the lanes whose row is really read | beside another launch, which shares the first cache, 161.3 -> 157.2 us a layer; alone 109.1 and 109.3 |
| Four dense programs of a layer, 48 KB against 13 KB with the same sums | alone and warm the small ones are 4 us slower; in the whole layer 20 us faster (274 -> 254 us) |
| Evict-first reads for every large weight of a step | another build, eight cards: 15.6 -> 13.7 ms a round (UPSTREAM, kklouzal's TensorFold fork, its own documents); ours 353.7 -> 349.3 us a layer, nearly all of it from one library multiply that got its own small kernel |
| Evict-first reads of what one block reads once a round, and of what several blocks read | the drafter's own weights 23 us a round faster; index keys 6.6 us an index layer slower |
| Two chains of expert launches side by side, the one that is waited for on a stream of higher priority | 189.3 -> 185.0 us a layer, four cards |
| A checker (memcheck, racecheck) on another board behind the same PCIe switch | transfers of the neighbour board 2 to 8 times slower |
| Processors that fall asleep (C2) between two steps of a server | 4,527 times a second; 0 with a program that holds them awake (`phases/00b-hardware.md`) |

## Many cards

- Tensor parallelism inside one NVLink board; pipeline parallelism across boards over PCIe. A pipeline step carries
  one request on the engines these builds use, so more slots keep more chats warm but do not batch decode.
- **NCCL adds in an order that depends on the size** of a sum: a piece that is no multiple of 16 bytes is added
  otherwise than the rest (MEASURED). A sum of your own that must keep the bits follows it, and a test pads its
  reference to the server's size.
- PCIe switches with ACS (Access Control Services) redirect enabled can hang card-to-card transfers until it is
  cleared (MEASURED on the twelve-card build). Check `lspci -vvv` for `ACSCtl` on the bridges above the cards; the
  launcher should refuse to start while a bridge redirects. A reboot can restore redirect unless a kernel parameter
  disables it.
- **Copies can lose data silently.** MEASURED on the twelve-card host: direct copies between cards behind two PCIe
  root ports lost about 1 % of the words with no error. `NCCL_P2P_LEVEL=PXB` keeps direct copies inside a switch and
  avoided it.
- So before the first boot of a layout, probe every hand-off pair of cards in both directions at the sizes the engine
  uses, and compare the whole message, not only its arrival.
- Power: a power cap throttles SM clocks under load and does not lower the HBM clock. MEASURED on twelve V100s, 150 W
  to 200 W at a 1,477 MHz clock cap: prompt reading +13.7 %, decode within 2 % (one run). Clock and power are the
  owner's settings.

## Serving traps on Volta (UPSTREAM unless labelled)

1. FP8 KV cache forced scalar paged attention on SM70: +4.82 ms per round (v100-skinny). Do not copy
   `--kv-cache-dtype fp8` from a model card written for newer cards.
2. A decode partition derived from `--max-model-len` taxes every round (up to 2.59 ms at 32,768; v100-skinny
   `results/partition_fix_20260819.md`).
3. Asynchronous scheduling on a two-stage V100 pipeline cost about a third of single-stream decode; sync scheduling
   gave +55 % ([1Cat-vLLM issue #852](https://github.com/1CatAI/1Cat-vLLM/issues/852)).
4. Dynamic FP8 small-shape tuning caused output differences
   ([1Cat-vLLM #1187](https://github.com/1CatAI/1Cat-vLLM/pull/1187)).
5. A block-FP8 dense path wins only up to about 16 rows; dispatch by row count
   ([#1021](https://github.com/1CatAI/1Cat-vLLM/pull/1021)).
6. A draft method corrupted output with its default sampler
   ([#1269](https://github.com/1CatAI/1Cat-vLLM/issues/1269)).
7. Greedy local drafting beat probabilistic drafting by 10 to 25 acceptance points at a sharp sampler setting
   (v100-skinny), but probabilistic drafting won at temperature 1.0 / top-p 1.0 on DeepSeek-V4
   ([#183](https://github.com/1CatAI/1Cat-vLLM/pull/183)): check the conditions before copying either.
8. Microbenchmarks mislead both ways on graphed decode (MEASURED; `lessons.md`).

## Neighbours (PUBLISHED; verify for your exact card)

| Generation | Cards | Compute capability | Tensor cores | Notes |
|---|---|---|---|---|
| Pascal | P100 (HBM2, ~732 GB/s), P40 (GDDR5, ~346 GB/s) | 6.0 / 6.1 | none | P100 has fast FP16; P40 has very slow FP16 and fast INT8 `dp4a`. No `mma.sync`. CUDA 13 dropped them too. Check whether your engine fork supports them at all before planning |
| Volta | V100 SXM2 / PCIe, Titan V | 7.0 | FP16 `m8n8k4` | this file |
| Turing | T4 (~320 GB/s), RTX 20 series, Quadro RTX | 7.5 | FP16 and INT8/INT4 MMA (`m16n8k8`, `m8n8k16`), `ldmatrix` | 1Cat-vLLM has Turing work (for example #1278); many Ampere-era kernels port more easily than to Volta, but `cp.async` is still missing |

Sources: [CUDA GPUs compute capability list](https://developer.nvidia.com/cuda-gpus), each card's datasheet, the PTX
ISA's per-instruction target requirements.
