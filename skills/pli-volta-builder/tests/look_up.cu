// Test material for machine_code.py: programs that look numbers up. What changes in a table changes no instruction (recorded in recorded_tables.txt).
#include <cuda_runtime.h>
namespace {

__constant__ float scale_of[4] = {1.0f, 2.0f, 3.0f, 4.0f};
__device__ const float step_of[4] = {1.0f, 3.0f, 5.0f, 7.0f};

// From the bank of constants that all programs of a file share.
__global__ void scales(float* out) { out[threadIdx.x] = scale_of[(unsigned)out[threadIdx.x] & 3]; }

// From a table that lies in the card's memory; the program finds its address in another bank.
__global__ void steps(float* out) { out[threadIdx.x] = step_of[(unsigned)out[threadIdx.x] & 3]; }

// A number that fits into no instruction: the compiler puts it into a bank of the program's own.
__global__ void own_number(double* out) { out[threadIdx.x] *= 3.14159265358979; }

// Looks nothing up.
__global__ void plain(float* out) { out[threadIdx.x] += 1.0f; }

}  // namespace

extern "C" void run(float* f, double* d) {
  scales<<<1, 32>>>(f); steps<<<1, 32>>>(f); own_number<<<1, 32>>>(d); plain<<<1, 32>>>(f);
}
