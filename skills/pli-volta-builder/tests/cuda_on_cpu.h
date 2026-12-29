// cuda_on_cpu.h : as much of CUDA as probes/volta_probe.cu uses, for a processor. test_probe.py builds the probe with it.
//
// The kernels' own loops run: each block's threads one after another, or, where they meet at a barrier, each as a thread of its own. Every buffer has
// exactly the size that was asked for, so an address outside it is found (g++ -fsanitize=address). Time is made up, so that the right figures are
// known beforehand: a launch takes as long as 4 MiB at 100 GB/s, the clock runs at 1,000 MHz, and inside a kernel only reading from memory
// (450 clocks, or what the variable READ_CLOCKS says), a multiply (24) and a look at the clock (2) take time.
//
// The variable SPOIL breaks one kernel on purpose: "twice KERNEL" lets thread 5 do thread 4's work, so that its own is not done; "beyond KERNEL" lets
// the last block take itself for the one behind it; "refused KERNEL" is a launch that does not begin, of which only cudaGetLastError tells; "slow
// KERNEL" takes twice as long. "product<" without its end means every form of it.
#pragma once
#include <barrier>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <memory>
#include <string>
#include <thread>
#include <utility>
#include <vector>

#define SIZE {size_t(1) << 22, 8, 50, 8, 1, 1, 4, 1, 4e-5}

#define __global__
#define __device__
#define __host__
#define __forceinline__ inline
#define __shared__ static              // one block at a time
#define __launch_bounds__(...)
#define PTX(...) ((void)0)
#define __CUDA_ARCH__ 700
// The threads of the pipeline (inside a_pass it is called `kernel`) and of a product meet at a barrier; every other kernel's threads know nothing of each other.
#define LAUNCH(blocks, threads, kernel, ...) \
  on_cpu::launch(blocks, threads, #kernel, [=](auto... given) { kernel(given...); } __VA_OPT__(,) __VA_ARGS__)

struct uint4 { unsigned x, y, z, w; };
inline uint4 make_uint4(unsigned x, unsigned y, unsigned z, unsigned w) { return {x, y, z, w}; }
struct uint2 { unsigned x, y; };
struct On { unsigned x; };
inline On gridDim, blockDim;
inline thread_local On blockIdx, threadIdx;

enum cudaError_t { cudaSuccess, cudaErrorInvalidValue };
enum cudaMemcpyKind { cudaMemcpyHostToDevice, cudaMemcpyDeviceToHost };
enum cudaStreamCaptureMode { cudaStreamCaptureModeThreadLocal };
using cudaStream_t = int;
using cudaEvent_t = double*;
using cudaGraph_t = std::vector<std::function<void()>>*;
using cudaGraphExec_t = cudaGraph_t;
struct cudaDeviceProp { char name[256]; int major, multiProcessorCount, ECCEnabled, clockRate, memoryClockRate, memoryBusWidth; size_t totalGlobalMem; };

namespace on_cpu {
constexpr double LAUNCH_S = 4194304 / 100e9, MHZ = 1000;
inline const unsigned long long READ_CLOCKS = getenv("READ_CLOCKS") ? strtoull(getenv("READ_CLOCKS"), nullptr, 10) : 450, MULTIPLY_CLOCKS = 24;
inline const std::string SPOIL = getenv("SPOIL") ? getenv("SPOIL") : "";
inline double now = 0;                             // seconds
inline thread_local unsigned long long clocks = 0; // of this thread since its launch began
inline cudaGraph_t recording = nullptr;
inline cudaError_t last_error = cudaSuccess;
inline bool spoilt(const char* how, const char* kernel) { return SPOIL == std::string(how) + " " + kernel || (SPOIL == std::string(how) + " product<" && strstr(kernel, "product<")); }
struct Meet { void operator()() noexcept; };
inline std::barrier<Meet>* meeting = nullptr;      // of the block that runs, if its threads meet
inline std::vector<unsigned long long> at;         // every thread's clocks when it comes to the barrier
inline unsigned long long latest = 0;
inline void Meet::operator()() noexcept { latest = 0; for (auto c : at) latest = std::max(latest, c); }
struct Brought { unsigned a[32][2], b[32][2]; };                              // by a warp's threads to one multiply
struct Warp { Brought turn[2]; std::barrier<> meet{32}; };                   // by turns, so that they need to meet only once for each
inline thread_local unsigned multiplies = 0;                                  // of this thread in this launch
inline std::vector<std::unique_ptr<Warp>>* warps = nullptr;                   // of a block whose warps multiply together

template <class Kernel, class... Given> void launch(unsigned blocks, unsigned threads, const char* name, Kernel kernel, Given... given) {
  if (spoilt("refused", name)) { last_error = cudaErrorInvalidValue; return; }
  auto run = [=] {
    const bool together = strstr(name, "product<"), meets = together || strstr(name, "pipeline") || !strcmp(name, "kernel");
    gridDim.x = blocks;
    blockDim.x = threads;
    const bool twice = spoilt("twice", name), beyond = spoilt("beyond", name);
    auto one = [&](unsigned b, unsigned t) { blockIdx.x = b + (beyond && b == blocks - 1); threadIdx.x = t - (twice && t == 5); clocks = 0; kernel(given...); };
    if (!meets) {
      for (unsigned b = 0; b < blocks; ++b) for (unsigned t = 0; t < threads; ++t) one(b, t);
    } else {
      std::barrier<Meet> here(threads);
      std::vector<std::unique_ptr<Warp>> groups;
      if (together) for (unsigned w = 0; w < threads / 32; ++w) groups.push_back(std::make_unique<Warp>());
      warps = together ? &groups : nullptr;
      meeting = &here;
      at.assign(threads, 0);
      std::vector<std::thread> all;
      for (unsigned t = 0; t < threads; ++t) all.emplace_back([&, t] { for (unsigned b = 0; b < blocks; ++b) { one(b, t); here.arrive_and_wait(); } });     // block after block
      for (auto& x : all) x.join();
      warps = nullptr;
    }
    if (strcmp(name, "read_clocks")) now += spoilt("slow", name) ? 2 * LAUNCH_S : LAUNCH_S;      // that one is over before a clock has moved
  };
  if (recording) recording->push_back(run); else run();
}
}  // namespace on_cpu

inline void __syncthreads() { on_cpu::at[threadIdx.x] = on_cpu::clocks; on_cpu::meeting->arrive_and_wait(); on_cpu::clocks = on_cpu::latest; }
inline unsigned long long clock64() { on_cpu::clocks += 2; return 1000000 + (unsigned long long)(on_cpu::now * on_cpu::MHZ * 1e6 + 0.5) + on_cpu::clocks; }
inline uint4 __ldcs(const uint4* p) { on_cpu::clocks += on_cpu::READ_CLOCKS; return *p; }
inline uint4 __ldcg(const uint4* p) { return *p; }
inline void atomicAdd(unsigned* p, unsigned v) { __atomic_fetch_add(p, v, __ATOMIC_RELAXED); }
inline float __uint_as_float(unsigned u) { float f; memcpy(&f, &u, 4); return f; }
inline unsigned __float_as_uint(float f) { unsigned u; memcpy(&u, &f, 4); return u; }
inline float half_to_float(unsigned h) {
  const int e = h >> 10 & 31;
  const float m = e ? std::ldexp(1.f + (h & 1023) / 1024.f, e - 15) : std::ldexp((h & 1023) / 1024.f, -14);
  return h & 0x8000 ? -m : m;
}
// mma.sync.m8n8k4 as NVIDIA's PTX manual describes it: threads 0 to 3 and 16 to 19 are one of a warp's four groups, the next four of each the second. A
// thread brings a row of a and a column of b, four numbers each, and takes home two of the eight rows by four of the eight columns.
inline void multiply_together(float (&d)[8], const unsigned (&a)[2], const unsigned (&b)[2]) {
  on_cpu::Warp& warp = *(*on_cpu::warps)[threadIdx.x / 32];
  on_cpu::Brought& w = warp.turn[on_cpu::multiplies++ % 2];
  const unsigned lane = threadIdx.x % 32, group = lane & 12, row = (lane & 1) + (lane >> 4) * 4, column = lane & 2;
  auto of = [&](const unsigned (&all)[32][2], unsigned line, unsigned k) { const unsigned v = all[group + line % 4 + line / 4 * 16][k / 2]; return half_to_float(k % 2 ? v >> 16 : v & 0xffff); };
  for (int i = 0; i < 2; ++i) { w.a[lane][i] = a[i]; w.b[lane][i] = b[i]; }
  warp.meet.arrive_and_wait();
  for (unsigned i = 0; i < 8; ++i) for (unsigned k = 0; k < 4; ++k) d[i] += of(w.a, row + (i & 2), k) * of(w.b, column + (i & 1) + (i & 4), k);
}
// Where the threads run one after another: right when all numbers of a, and all of b, are equal
inline void multiply_equal(float (&d)[8], const unsigned (&a)[2], const unsigned (&b)[2]) {
  for (float& x : d) x += 4 * half_to_float(a[0] & 0xffff) * half_to_float(b[0] & 0xffff);
}
inline void multiply_on_cpu(float (&d)[8], const unsigned (&a)[2], const unsigned (&b)[2]) {
  on_cpu::clocks += on_cpu::MULTIPLY_CLOCKS;
  if (on_cpu::warps) multiply_together(d, a, b); else multiply_equal(d, a, b);
}

inline const char* cudaGetErrorString(cudaError_t e) { return e ? "invalid argument" : "no error"; }
inline cudaError_t cudaGetLastError() { return std::exchange(on_cpu::last_error, cudaSuccess); }
template <class T> cudaError_t cudaMalloc(T** p, size_t n) { *p = static_cast<T*>(malloc(n)); return cudaSuccess; }
inline cudaError_t cudaFree(void* p) { free(p); return cudaSuccess; }
inline cudaError_t cudaMemsetAsync(void* p, int v, size_t n, cudaStream_t) { memset(p, v, n); return cudaSuccess; }
inline cudaError_t cudaMemcpyAsync(void* to, const void* from, size_t n, cudaMemcpyKind, cudaStream_t) { memcpy(to, from, n); return cudaSuccess; }
inline cudaError_t cudaStreamSynchronize(cudaStream_t) { return cudaSuccess; }
inline cudaError_t cudaStreamCreate(cudaStream_t* s) { *s = 1; return cudaSuccess; }
inline cudaError_t cudaEventCreate(cudaEvent_t* e) { static std::vector<std::unique_ptr<double>> all; all.push_back(std::make_unique<double>()); *e = all.back().get(); return cudaSuccess; }
inline cudaError_t cudaEventRecord(cudaEvent_t e, cudaStream_t) { *e = on_cpu::now; return cudaSuccess; }
inline cudaError_t cudaEventElapsedTime(float* ms, cudaEvent_t a, cudaEvent_t b) { *ms = float((*b - *a) * 1e3); return cudaSuccess; }
inline cudaError_t cudaStreamBeginCapture(cudaStream_t, cudaStreamCaptureMode) { static std::vector<std::function<void()>> all; on_cpu::recording = &all; return cudaSuccess; }
inline cudaError_t cudaStreamEndCapture(cudaStream_t, cudaGraph_t* g) { *g = on_cpu::recording; on_cpu::recording = nullptr; return cudaSuccess; }
inline cudaError_t cudaGraphGetNodes(cudaGraph_t g, void*, size_t* n) { *n = g->size(); return cudaSuccess; }
inline cudaError_t cudaGraphInstantiate(cudaGraphExec_t* e, cudaGraph_t g, unsigned) { *e = g; return cudaSuccess; }
inline cudaError_t cudaGraphLaunch(cudaGraphExec_t g, cudaStream_t) { for (auto& one : *g) one(); return cudaSuccess; }
inline cudaError_t cudaGraphExecDestroy(cudaGraphExec_t) { return cudaSuccess; }
inline cudaError_t cudaGraphDestroy(cudaGraph_t) { return cudaSuccess; }
inline cudaError_t cudaGetDeviceProperties(cudaDeviceProp* p, int) {
  *p = {"a card of two SMs, on a processor", getenv("MAJOR") ? atoi(getenv("MAJOR")) : 7, 2, 1, 1000000, 500000, 1024, size_t(1) << 30};
  return cudaSuccess;
}
