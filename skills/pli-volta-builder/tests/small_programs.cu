// Test material for machine_code.py: programs whose properties are known, made with nvcc 12.8 for a V100 (recorded in recorded_code.txt).
#include <cuda_runtime.h>
namespace {

// Asks for two numbers, does other work meanwhile, and only then uses them.
__global__ void asks_ahead(const float* data, float* out) {
  const float v = data[threadIdx.x], w = data[threadIdx.x + 4096];
  float s = threadIdx.y;
#pragma unroll
  for (int k = 0; k < 12; ++k) s = s * 1.25f + float(k);
  out[threadIdx.x] = s + v * w;
}

// The same loads, but each is weighed against a page that may be missing before the next is asked for.
__global__ void waits_each_time(const float* data, const int* page, float* out) {
  float s = threadIdx.y;
#pragma unroll
  for (int i = 0; i < 2; ++i) {
    const int p = page[threadIdx.x + i];
    if (p >= 0) s += data[p + threadIdx.x];
  }
  out[threadIdx.x] = s;
}

// Sums in shared memory behind a barrier.
__global__ void shared_sum(const float* data, float* out) {
  __shared__ float part[256];
  part[threadIdx.x] = data[threadIdx.x];
  __syncthreads();
  out[threadIdx.x] = part[threadIdx.x ^ 128];
}

// An array that has to lie in memory: every access to it goes to the stack.
__global__ void on_the_stack(const int* data, int* out) {
  int box[256];
#pragma unroll 1
  for (int i = 0; i < 256; ++i) box[i] = data[threadIdx.x + i];
  out[threadIdx.x] = box[data[threadIdx.x] & 255];
}

__global__ void stops_the_card(const int* data, int* out) {
  if (data[threadIdx.x] < 0) __trap();
  out[threadIdx.x] = data[threadIdx.x] + 1;
}

}  // namespace

extern "C" void run(float* f, int* i) {
  asks_ahead<<<1, 32>>>(f, f); waits_each_time<<<1, 32>>>(f, i, f); shared_sum<<<1, 256>>>(f, f); on_the_stack<<<1, 32>>>(i, i); stops_the_card<<<1, 32>>>(i, i);
}
