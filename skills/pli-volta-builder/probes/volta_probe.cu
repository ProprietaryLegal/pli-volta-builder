// volta_probe.cu : what this card can do, measured: the ceilings that a kernel's time is held against. One figure a line.
//
//   nvcc -O3 -std=c++17 -arch=sm_70 volta_probe.cu -o volta_probe      with CUDA 12; version 13 builds nothing for Volta
//   cards.py run --who probe --tag card -- ./volta_probe all           a minute or two, on a card that nobody else uses
//
//   memory     reads from memory (plain and evict-first), from L2, from L1, and a copy: the ceiling of a kernel that is short of bytes
//   tensor     the FP16 tensor cores for ten seconds: the ceiling of a kernel that is short of arithmetic, at the clock the power limit leaves
//   ops        plain instructions: how long one takes and how many an SM does in a clock. A decoder's clock budget comes from these
//   launch     empty launches from the host, and the same in a recorded graph
//   pipeline   a small kernel with two works, reading and multiplying: each alone, both together, then each held up on purpose. It is the
//              pattern for a kernel of yours (references/kernel-building.md, "What holds it up")
//   all        these five
//
// Each figure stands beside a proof that its launches did their work: a sum known beforehand came out; every warp of `ops` came to the same numbers;
// every block of `pipeline` came to its end. Else the line says INCONCLUSIVE and the program ends with 1. A launch that the card refuses ends it at once.
// Write the power limit beside the figures (nvidia-smi --query-gpu=power.limit --format=csv); the program cannot see it.
//
// State: run on a V100-SXM2-32GB on 29 December 2026; its figures are in references/volta-facts.md, "What the card gives". Hold yours against them. The
// proofs of `ops` and `pipeline` are younger than that run; the kernels are the same to the byte. tests/test_probe.py runs every loop on a processor.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#ifdef __CUDACC__
#include <cuda_fp16.h>
#include <cuda_runtime.h>
#define LAUNCH(blocks, threads, kernel, ...) kernel<<<(blocks), (threads), 0, stream>>>(__VA_ARGS__)
#define PTX(...) asm volatile(__VA_ARGS__)
#else
#include "cuda_on_cpu.h"        // tests/: the same loops on a processor, with buffers of exact size
#endif
struct Size { size_t bytes; unsigned passes, rounds, chains; double lap_s; };
#ifndef SIZE                    // the test takes less of everything
#define SIZE {size_t(1) << 30, 1024, 20000, 100000, 0.2}
#endif
constexpr Size size = SIZE;

using Count = unsigned long long;
static cudaStream_t stream;
static cudaDeviceProp card;
static int bad = 0;

#define DO(call) do { cudaError_t e = (call); if (e != cudaSuccess) { fprintf(stderr, "%s: %s\n", #call, cudaGetErrorString(e)); exit(1); } } while (0)

static bool proven(bool right, const char* what, const char* why = "the launch did not do the work it was given, so there is no figure") {
  if (!right) { ++bad; printf("INCONCLUSIVE  %s: %s\n", what, why); }
  return right;
}

template <class T> struct OnCard {          // memory on the card with one owner
  T* p = nullptr;
  size_t n;
  explicit OnCard(size_t n) : n(n) { DO(cudaMalloc(&p, n * sizeof(T))); zero(); }
  ~OnCard() { cudaFree(p); }
  OnCard(const OnCard&) = delete;
  void zero() { DO(cudaMemsetAsync(p, 0, n * sizeof(T), stream)); }
  void set(const std::vector<T>& v) { DO(cudaMemcpyAsync(p, v.data(), n * sizeof(T), cudaMemcpyHostToDevice, stream)); DO(cudaStreamSynchronize(stream)); }
  std::vector<T> get() const { DO(cudaGetLastError()); std::vector<T> v(n); DO(cudaMemcpyAsync(v.data(), p, n * sizeof(T), cudaMemcpyDeviceToHost, stream)); DO(cudaStreamSynchronize(stream)); return v; }
};

// ---- time, and the clock that was held -------------------------------------------------------------------------------------------------------------

constexpr unsigned MOST_SMS = 1024;

__global__ void read_clocks(Count* at) {    // every SM counts for itself
  unsigned sm = 0;
  PTX("mov.u32 %0, %%smid;" : "=r"(sm));
  at[sm] = clock64();
}

struct Took { double s, mhz; };

template <class Work> static Took timed(Work work) {
  static OnCard<Count>&before = *new OnCard<Count>(MOST_SMS), &after = *new OnCard<Count>(MOST_SMS);      // for as long as the program lives
  static cudaEvent_t begin, end;
  if (!begin) { DO(cudaEventCreate(&begin)); DO(cudaEventCreate(&end)); }
  before.zero(); after.zero();
  LAUNCH(card.multiProcessorCount, 1, read_clocks, before.p);
  DO(cudaEventRecord(begin, stream));
  work();
  DO(cudaEventRecord(end, stream));
  LAUNCH(card.multiProcessorCount, 1, read_clocks, after.p);
  DO(cudaStreamSynchronize(stream));
  DO(cudaGetLastError());                    // a launch that was refused took no time at all
  float ms;
  DO(cudaEventElapsedTime(&ms, begin, end));
  std::vector<double> clocks;
  std::vector<Count> a = before.get(), b = after.get();
  for (unsigned i = 0; i < MOST_SMS; ++i) if (a[i] && b[i] > a[i]) clocks.push_back(double(b[i] - a[i]));
  if (clocks.empty()) { fprintf(stderr, "no SM was seen twice: the clock cannot be read\n"); exit(1); }
  std::nth_element(clocks.begin(), clocks.begin() + clocks.size() / 2, clocks.end());
  return {ms * 1e-3, clocks[clocks.size() / 2] / (ms * 1e3)};
}

struct Lap { double us, mhz, spread; unsigned launches; double clocks() const { return us * mhz; } };     // one launch: the middle one of five laps; spread in %; how many it took in all

template <class Launch> static Lap laps(Launch launch) {
  timed(launch);                             // a program's first launch loads it
  const int k = std::max(1, int(std::ceil(size.lap_s / timed(launch).s)));
  std::vector<Took> t(5);
  for (Took& x : t) x = timed([&] { for (int i = 0; i < k; ++i) launch(); });
  std::sort(t.begin(), t.end(), [](const Took& a, const Took& b) { return a.s < b.s; });
  return {t[2].s * 1e6 / k, t[2].mhz, 100 * (t[4].s - t[0].s) / t[2].s, 2u + 5 * k};
}

// ---- memory ----------------------------------------------------------------------------------------------------------------------------------------

constexpr unsigned STEP = 2654435761u, START = 12345u;
static unsigned sum_of(Count words) { return unsigned(words * (words - 1) / 2) * STEP + START * unsigned(words); }     // of the first words that `fill` writes

__global__ void fill(uint4* data) {
  const unsigned i = blockIdx.x * blockDim.x + threadIdx.x;
  const unsigned w = 4 * i * STEP + START;
  data[i] = make_uint4(w, w + STEP, w + 2 * STEP, w + 3 * STEP);
}

enum Way { PLAIN, EVICT_FIRST, PAST_L1 };
template <int WAY> __device__ __forceinline__ uint4 load(const uint4* p) { return WAY == EVICT_FIRST ? __ldcs(p) : WAY == PAST_L1 ? __ldcg(p) : *p; }

// Every thread reads 16 bytes of each row, all threads together one row; in the next pass a block takes another block's share.
template <int WAY> __global__ void read_rows(const uint4* data, unsigned rows, unsigned passes, unsigned* sum) {
  const unsigned row = gridDim.x * blockDim.x;
  unsigned total = 0;
  for (unsigned p = 0; p < passes; ++p) {
    size_t at = (blockIdx.x + p * 7) % gridDim.x * blockDim.x + threadIdx.x;
#pragma unroll 4
    for (unsigned r = 0; r < rows; ++r, at += row) { const uint4 v = load<WAY>(data + at); total += v.x + v.y + v.z + v.w; }
  }
  atomicAdd(sum, total);
}

// All blocks read the same 16 KB, which stay in every SM's L1: 32 rows of a warp's 512 bytes, eight rows from one address.
__global__ void read_near(const uint4* data, unsigned eights, unsigned* sum) {
  unsigned total = 0;
  for (unsigned e = 0; e < eights; ++e) {
    const uint4* at = data + ((threadIdx.x / 32 + 8 * e) & 24) * 32 + threadIdx.x % 32;
#pragma unroll
    for (unsigned k = 0; k < 8; ++k) { const uint4 v = at[32 * k]; total += v.x + v.y + v.z + v.w; }
  }
  atomicAdd(sum, total);
}

__global__ void copy_rows(const uint4* from, uint4* to, unsigned rows) {
  const unsigned row = gridDim.x * blockDim.x;
  size_t at = blockIdx.x * blockDim.x + threadIdx.x;
  for (unsigned r = 0; r < rows; ++r, at += row) to[at] = from[at];
}

static void say_bytes(const char* what, double bytes, Lap l) {
  printf("memory    %-34s %8.1f GB/s   %6.2f bytes an SM and clock   %5.0f MHz   spread %.1f %%\n", what, bytes / l.us * 1e-3, bytes / card.multiProcessorCount / l.clocks(), l.mhz, l.spread);
}

static void memory() {
  const unsigned blocks = 2 * card.multiProcessorCount, threads = 1024, rows = size.bytes / 16 / (size_t(blocks) * threads);
  const size_t row = size_t(blocks) * threads, n = row * rows;
  OnCard<uint4> data(n), to(n);
  OnCard<unsigned> sum(1);
  LAUNCH(blocks * rows, threads, fill, data.p);
  auto one = [&](const char* what, double bytes, unsigned want, auto launch) {
    sum.zero();
    const Lap l = laps(launch);
    if (proven(sum.get()[0] == l.launches * want, what)) say_bytes(what, bytes, l);
  };
  one("read, plain", 16. * n, sum_of(4 * n), [&] { LAUNCH(blocks, threads, read_rows<PLAIN>, data.p, rows, 1, sum.p); });
  one("read, evict-first", 16. * n, sum_of(4 * n), [&] { LAUNCH(blocks, threads, read_rows<EVICT_FIRST>, data.p, rows, 1, sum.p); });
  one("read from L2", 16. * row * 512, 512 * sum_of(4 * row), [&] { LAUNCH(blocks, threads, read_rows<PAST_L1>, data.p, 1, 512, sum.p); });
  one("read from L1", 16. * row * 8 * 512, blocks * 8 * 512 * sum_of(4 * threads), [&] { LAUNCH(blocks, threads, read_near, data.p, 512, sum.p); });
  auto copy = [&] { LAUNCH(blocks, threads, copy_rows, data.p, to.p, rows); };
  copy();
  sum.zero();
  LAUNCH(blocks, threads, read_rows<PLAIN>, to.p, rows, 1, sum.p);
  if (proven(sum.get()[0] == sum_of(4 * n), "copy")) say_bytes("copy, read and written counted", 32. * n, laps(copy));
  if (card.memoryBusWidth >= 1024)
    printf("memory    the driver names %.0f MHz: %.0f GB/s at most. A figure above that: a raised memory clock the driver does not show, or a fault of this probe\n",
           card.memoryClockRate * 1e-3, card.memoryClockRate * 1e3 * 2 * card.memoryBusWidth / 8 * 1e-9);
}

// ---- the tensor cores ------------------------------------------------------------------------------------------------------------------------------

static bool no_tensor_cores(const char* what) {
  if (card.major < 7) printf("%-9s this generation has no tensor cores\n", what);
  return card.major < 7;
}

// 8 x 8 += (8 x 4)(4 x 8) in each quarter of a warp: 1,024 multiply-adds a warp, two clocks of an SM on Volta
__device__ __forceinline__ void multiply(float (&d)[8], const unsigned (&a)[2], const unsigned (&b)[2]) {
#if __CUDA_ARCH__ >= 700 && defined(__CUDACC__)
  PTX("mma.sync.aligned.m8n8k4.row.col.f32.f16.f16.f32 {%0,%1,%2,%3,%4,%5,%6,%7}, {%8,%9}, {%10,%11}, {%0,%1,%2,%3,%4,%5,%6,%7};"
               : "+f"(d[0]), "+f"(d[1]), "+f"(d[2]), "+f"(d[3]), "+f"(d[4]), "+f"(d[5]), "+f"(d[6]), "+f"(d[7])
               : "r"(a[0]), "r"(a[1]), "r"(b[0]), "r"(b[1]));
#elif !defined(__CUDACC__)
  multiply_equal(d, a, b);      // right when all numbers of a, and all of b, are equal
#endif
}

constexpr unsigned WORDS = 16;              // of input a thread: four pairs of fragments

__global__ void multiply_only(const unsigned* data, unsigned rounds, float* out) {
  unsigned a[4][2], b[4][2];
  float d[4][8] = {};
  for (unsigned i = 0; i < 4; ++i)
    for (unsigned j = 0; j < 2; ++j) { a[i][j] = data[threadIdx.x * WORDS + 4 * i + j]; b[i][j] = data[threadIdx.x * WORDS + 4 * i + 2 + j]; }
  for (unsigned r = 0; r < rounds; ++r)
    for (unsigned i = 0; i < 4; ++i) multiply(d[i], a[i], b[i]);
  float s = 0;
  for (unsigned i = 0; i < 4; ++i) for (unsigned j = 0; j < 8; ++j) s += d[i][j];
  out[blockIdx.x * blockDim.x + threadIdx.x] = s;
}

static unsigned half_bits(int thousandths) {        // of a number between -1 and 1
  const float x = std::fabs(thousandths * 1e-3f);
  if (x < 1e-4f) return 0;
  int e;
  const float m = std::frexp(x, &e);                // x = m 2^e, m from 0.5 to 1
  return (thousandths < 0 ? 0x8000u : 0u) + (unsigned(e + 14) << 10) + unsigned(std::lround((2 * m - 1) * 1024));
}

static void tensor() {
  if (no_tensor_cores("tensor")) return;
  const unsigned blocks = 2 * card.multiProcessorCount, threads = 1024, rounds = size.rounds;
  OnCard<unsigned> data(threads * WORDS);
  OnCard<float> out(size_t(blocks) * threads);
  auto launch = [&] { LAUNCH(blocks, threads, multiply_only, data.p, rounds, out.p); };
  data.set(std::vector<unsigned>(data.n, 0x3c003c00u));       // ones: every sum must be 4 a multiply
  launch();
  std::vector<float> sums = out.get();
  if (!proven(std::all_of(sums.begin(), sums.end(), [&](float s) { return s == 32.f * 4.f * rounds; }), "tensor")) return;
  srand(1);
  std::vector<unsigned> drawn(data.n);
  for (unsigned& w : drawn) w = half_bits(rand() % 1999 - 999) << 16 | half_bits(rand() % 1999 - 999);      // drawn numbers: equal ones or zeros would cost less power
  data.set(drawn);
  const double flop = 2. * 1024 * 4 * rounds * blocks * (threads / 32);
  const int k = std::max(1, int(std::ceil(5 * size.lap_s / timed(launch).s)));      // a second
  std::vector<Took> second(10);
  for (Took& x : second) x = timed([&] { for (int i = 0; i < k; ++i) launch(); });
  auto tflops = [&](const Took& t) { return flop * k / t.s * 1e-12; };
  const Took last = second.back();
  const double each = flop * k / card.multiProcessorCount / (last.s * last.mhz * 1e6);
  printf("tensor    FP16 multiply, FP32 sums           %8.1f TFLOPS at %4.0f MHz in the tenth second (first %.1f at %.0f)   %.0f FLOP an SM and clock of 1,024\n",
         tflops(last), last.mhz, tflops(second[0]), second[0].mhz, each);
  proven(each < 1034, "tensor", "more than an SM can do in a clock: a fault of this probe");
}

// ---- plain instructions ----------------------------------------------------------------------------------------------------------------------------

enum Op { FFMA, LOP3, IADD3, SHF, IMAD, HFMA2, LOP3_FFMA };
constexpr unsigned CHAIN = 64;

struct Numbers { unsigned x, y[3]; float f, g, h; };

template <int OP> __device__ __forceinline__ void one_op(Numbers& n, unsigned i) {
  const unsigned y = n.y[i % 3], z = n.y[(i + 1) % 3];                                         // other partners each time, so that two steps cannot be drawn into one
  if (OP == LOP3) PTX("lop3.b32 %0, %0, %1, %2, 0xe8;" : "+r"(n.x) : "r"(y), "r"(z)); // the majority of three bits
  if (OP == IADD3) PTX("add.u32 %0, %0, %1; add.u32 %0, %0, %2;" : "+r"(n.x) : "r"(y), "r"(z));     // the compiler makes one of the two
  if (OP == SHF) PTX("shf.l.wrap.b32 %0, %0, %1, 7;" : "+r"(n.x) : "r"(y));
  if (OP == IMAD) PTX("mad.lo.u32 %0, %0, %1, %2;" : "+r"(n.x) : "r"(y), "r"(z));
  if (OP == HFMA2) PTX("fma.rn.f16x2 %0, %0, %1, %2;" : "+r"(n.x) : "r"(y), "r"(z));
  if (OP == FFMA) PTX("fma.rn.f32 %0, %0, %1, %2;" : "+f"(n.f) : "f"(n.g), "f"(n.h));
  if (OP == LOP3_FFMA) { if (i % 2) one_op<LOP3>(n, i / 2); else one_op<FFMA>(n, i); }
}

template <int OP> __global__ void chain(const unsigned* in, unsigned rounds, unsigned* out) {
  Numbers n = {in[threadIdx.x % 32], {in[32], in[33], in[34]}, 1.f, __uint_as_float(in[35]), __uint_as_float(in[36])};
  for (unsigned r = 0; r < rounds; ++r)
#pragma unroll
    for (unsigned i = 0; i < CHAIN; ++i) one_op<OP>(n, i);
  out[blockIdx.x * blockDim.x + threadIdx.x] = n.x ^ __float_as_uint(n.f);
}

template <int OP> static void op(const char* name, unsigned* in, OnCard<unsigned>& out) {
  const unsigned sms = card.multiProcessorCount, rounds = size.chains;
  auto measured = [&](unsigned threads, auto launch) {       // every warp has the same 32 inputs and must come to the same 32 results; where nothing ran a zero is left
    out.zero();
    const Lap l = laps(launch);
    const std::vector<unsigned> v = out.get();
    bool same = true;
    for (unsigned t = 0; t < threads; ++t) same &= v[t] && v[t] == v[t % 32];
    return proven(same, name) ? l : Lap{};
  };
  const Lap alone = measured(32 * sms, [&] { LAUNCH(sms, 32, chain<OP>, in, rounds, out.p); });
  const Lap full = measured(2048 * sms, [&] { LAUNCH(2 * sms, 1024, chain<OP>, in, rounds / 4, out.p); });
  if (!alone.launches || !full.launches) return;
  const double each = alone.clocks() / (double(rounds) * CHAIN);
  printf("ops       %-22s one warp: %5.2f clocks each%s   64 warps: %5.1f results an SM and clock   %4.0f MHz\n", name, each, OP == LOP3_FFMA ? " (two chains)" : "             ",
         64. * 32 * (rounds / 4) * CHAIN / full.clocks(), full.mhz);
}

static void ops() {
  OnCard<unsigned> in(37), out(size_t(2) * card.multiProcessorCount * 1024);
  std::vector<unsigned> v(37);
  srand(2);
  for (unsigned& x : v) x = 0x2a002a00u ^ unsigned(rand() & 0x01ff01ff);                       // small numbers also when read as two halves
  v[35] = v[36] = 0x3f000000u;                                                                 // 0.5
  in.set(v);
  op<FFMA>("FFMA", in.p, out);
  op<LOP3>("LOP3", in.p, out);
  op<IADD3>("IADD3", in.p, out);
  op<SHF>("SHF", in.p, out);
  op<IMAD>("IMAD", in.p, out);
  op<HFMA2>("HFMA2 (two halves)", in.p, out);
  op<LOP3_FFMA>("LOP3 and FFMA in turn", in.p, out);
  printf("ops       an SM starts at most four warp instructions a clock, that is 128 results\n");
}

// ---- launches --------------------------------------------------------------------------------------------------------------------------------------

__global__ void nothing() {}

static void launches() {
  constexpr int N = 1000;
  auto thousand = [] { for (int i = 0; i < N; ++i) LAUNCH(1, 1, nothing); };
  const Lap host = laps(thousand);
  cudaGraph_t graph;
  cudaGraphExec_t recorded;
  DO(cudaStreamBeginCapture(stream, cudaStreamCaptureModeThreadLocal));
  thousand();
  DO(cudaStreamEndCapture(stream, &graph));
  size_t nodes;
  DO(cudaGraphGetNodes(graph, nullptr, &nodes));
  DO(cudaGraphInstantiate(&recorded, graph, 0));
  const Lap replay = laps([&] { DO(cudaGraphLaunch(recorded, stream)); });
  printf("launch    empty, from the host               %8.2f us each\n", host.us / N);
  if (proven(nodes == N, "launch, recorded graph")) printf("launch    empty, in a recorded graph         %8.2f us each\n", replay.us / N);
  DO(cudaGraphExecDestroy(recorded));
  DO(cudaGraphDestroy(graph));
}

// ---- which work holds a kernel up? -------------------------------------------------------------------------------------------------------------------

struct HeldUp { unsigned read, multiply; };         // clocks; an argument of the launch, so that one program serves every setting and nothing else changes

__device__ __forceinline__ void hold_up(unsigned clocks) {
  const Count from = clock64();
  while (clock64() - from < clocks) {}
}

constexpr unsigned READERS = 64, TILE = READERS, BLOCK = 256;   // two warps read, six multiply

// Two warps fetch the next tile while six multiply with the one before; then all meet and the two halves of shared memory change places.
template <bool READ, bool MULTIPLY> __global__ void pipeline(const uint4* data, unsigned passes, unsigned multiplies, HeldUp held, unsigned* sum, float* out, Count* clocks) {
  __shared__ uint4 tile[2][TILE];
  const unsigned t = threadIdx.x;
  const Count from = clock64();
  if (t < READERS) tile[0][t] = tile[1][t] = make_uint4(0, 0, 0, 0);
  __syncthreads();
  unsigned total = 0;
  float d[8] = {};
  const uint4* next = data + size_t(blockIdx.x) * passes * TILE + t;
  for (unsigned p = 0; p < passes; ++p, next += TILE) {
    if (t < READERS) {
      if (READ) { const uint4 v = __ldcs(next); total += v.x + v.y + v.z + v.w; tile[p & 1][t] = v; }
      hold_up(held.read);
    } else {
      if (MULTIPLY) {
        const uint4 v = tile[~p & 1][t % TILE];
        const unsigned a[2] = {v.x & 0x3fff3fffu, v.y & 0x3fff3fffu}, b[2] = {v.z & 0x3fff3fffu, v.w & 0x3fff3fffu};       // any bits, made into numbers below 2
        for (unsigned m = 0; m < multiplies; ++m) multiply(d, a, b);
      }
      hold_up(held.multiply);
    }
    __syncthreads();
  }
  atomicAdd(sum, total);
  float s = tile[0][t % TILE].x % 2 + tile[1][t % TILE].x % 2;     // so that no compiler finds the tiles useless
  for (float x : d) s += x;
  out[blockIdx.x * blockDim.x + t] = s;
  if (t == 0) clocks[blockIdx.x] = clock64() - from;
}

static void pipelines() {
  if (no_tensor_cores("pipeline")) return;
  const unsigned sms = card.multiProcessorCount, passes = size.passes, most = 8 * sms;
  OnCard<uint4> data(size_t(most) * passes * TILE);
  OnCard<unsigned> sum(1);
  OnCard<float> out(size_t(most) * BLOCK);
  OnCard<Count> clocks(most);
  LAUNCH(data.n / 256, 256, fill, data.p);
  bool whole = true;                         // has every launch done its work?
  auto a_pass = [&](auto kernel, unsigned blocks, unsigned multiplies, HeldUp h) {             // clocks a pass: the middle block of the middle launch of five
    std::vector<double> five;
    for (int i = 0; i < 6; ++i) {
      sum.zero(); out.zero(); clocks.zero();
      LAUNCH(blocks, BLOCK, kernel, data.p, passes, multiplies, h, sum.p, out.p, clocks.p);
      std::vector<Count> c = clocks.get();
      c.resize(blocks);
      whole &= *std::min_element(c.begin(), c.end()) > 0;                                      // every block came to its end,
      whole &= sum.get()[0] == (kernel == pipeline<false, true> ? 0 : sum_of(Count(4) * blocks * passes * TILE));       // read what it had to read,
      const std::vector<float> o = out.get();
      if (kernel == pipeline<true, true>) for (unsigned t = 0; t < blocks * BLOCK; ++t) whole &= t % BLOCK < READERS || o[t] > 0;       // and multiplied it
      std::nth_element(c.begin(), c.begin() + blocks / 2, c.end());
      if (i) five.push_back(double(c[blocks / 2]) / passes);
    }
    std::sort(five.begin(), five.end());
    return five[2];
  };

  // One block an SM: memory is not full, and what limits is known beforehand: the wait for memory with 4 multiplies a pass, the multiply with 128.
  for (unsigned multiplies : {4u, 128u}) {
    const double read = a_pass(pipeline<true, false>, sms, multiplies, {}), mul = a_pass(pipeline<false, true>, sms, multiplies, {}), both = a_pass(pipeline<true, true>, sms, multiplies, {});
    if (!proven(whole, "pipeline")) return;
    printf("pipeline  %3u multiplies a pass: reads only %5.0f clocks a pass, multiplies only %5.0f, both %5.0f: %s\n", multiplies, read, mul, both,
           both < std::max(read, mul) + 0.25 * std::min(read, mul) ? "side by side" : both > std::max(read, mul) + 0.75 * std::min(read, mul) ? "one after the other" : "partly side by side");
    double grown[2][3];
    const unsigned stall[3] = {100, 200, 400};
    for (int stage = 0; stage < 2; ++stage) {
      for (int i = 0; i < 3; ++i) grown[stage][i] = a_pass(pipeline<true, true>, sms, multiplies, stage ? HeldUp{0, stall[i]} : HeldUp{stall[i], 0}) - both;
      if (!proven(whole, "pipeline")) return;
      printf("pipeline      %-11s held up by 100, 200, 400 clocks: the pass grows by %4.0f, %4.0f, %4.0f: %s\n", stage ? "multiplying" : "reading", grown[stage][0], grown[stage][1], grown[stage][2],
             grown[stage][0] > 75 ? "it is what the kernel waits for" : "it has time to spare");
    }
    const bool reads_limit = multiplies == 4;
    proven((grown[0][0] > 75) == reads_limit && (grown[1][0] > 75) == !reads_limit, "pipeline", "what limits is known here, and the method says something else. Find out why before you use it on this card");
  }

  // The whole card with as much of the one work as of the other: 144 FLOP a byte, where both would end together. No ceiling: a better form gets more of both.
  const unsigned multiplies = 12;
  sum.zero();
  const Lap l = laps([&] { LAUNCH(most, BLOCK, (pipeline<true, true>), data.p, passes, multiplies, HeldUp{}, sum.p, out.p, clocks.p); });
  if (!proven(sum.get()[0] == l.launches * sum_of(4 * data.n), "pipeline")) return;
  printf("pipeline  both on the whole card: %.0f GB/s and %.1f TFLOPS at once, %.0f MHz\n", 16. * data.n / l.us * 1e-3, 2. * 1024 * 6 * multiplies * passes * most / l.us * 1e-6, l.mhz);
}

int main(int argc, char** argv) {
  struct { const char* name; void (*measure)(); } all[] = {{"memory", memory}, {"tensor", tensor}, {"ops", ops}, {"launch", launches}, {"pipeline", pipelines}};
  const char* what = argc == 2 ? argv[1] : "";
  const bool every = !strcmp(what, "all");
  if (!every && std::none_of(std::begin(all), std::end(all), [&](auto& a) { return !strcmp(what, a.name); })) {
    printf("volta_probe memory | tensor | ops | launch | pipeline | all : what this card can do, measured. The head of volta_probe.cu says more.\n");
    return 2;
  }
  DO(cudaGetDeviceProperties(&card, 0));
  DO(cudaStreamCreate(&stream));
  printf("card      %s, %d SMs, %.0f GB, ECC %s; the driver names %.0f MHz for the SMs. Power limit: write it down beside this\n", card.name, card.multiProcessorCount, card.totalGlobalMem / 1073741824., card.ECCEnabled ? "on" : "off",
         card.clockRate * 1e-3);
  for (auto& a : all) if (every || !strcmp(what, a.name)) { a.measure(); fflush(stdout); }
  if (bad) printf("%d INCONCLUSIVE\n", bad);
  return bad ? 1 : 0;
}
