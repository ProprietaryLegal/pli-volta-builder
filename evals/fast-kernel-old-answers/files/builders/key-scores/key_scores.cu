// key_scores.cu : the scores of up to 8 rows against all keys of a chat. sm_70, tensor cores (mma.sync.m8n8k4).
//
// The keys lie in the cache as FP16, one row of 128 numbers after the other. The tensor cores want them in tiles of 8 keys x 4 numbers, a warp
// taking four such tiles at once. Bringing them into that order costs about as much as the multiply itself, so the ordered copy is kept.
#include <cuda_runtime.h>

#include <cstdint>

constexpr int Width = 128, Layers = 44, TileKeys = 32;

struct Ordered {
  const uint16_t* keys = nullptr;  // where they were when the copy was made
  int rows = 0;
  uint32_t* tiles = nullptr;
};
static Ordered kept[Layers];

// 32 keys a warp: lane l holds keys 8*(l/8) .. +7 of the block's 32, four numbers at a time, two lanes a pair of numbers
__global__ void order_keys(const uint16_t* keys, int rows, uint32_t* tiles) {
  const int tile = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32, lane = threadIdx.x % 32;
  if (tile * TileKeys >= rows) return;
  for (int k = 0; k < Width / 2; ++k) {
    const int row = tile * TileKeys + lane;
    uint32_t pair = 0;
    if (row < rows) {
      const uint16_t* const at = keys + size_t(row) * Width + 2 * k;
      pair = at[0] | uint32_t(at[1]) << 16;
    }
    tiles[(size_t(tile) * (Width / 2) + k) * 32 + lane] = pair;
  }
}

__global__ void multiply(const uint32_t* tiles, int rows, const uint32_t* queries, float* scores);  // key_multiply.cu, unchanged since version 3

extern "C" void key_scores(int layer, const uint16_t* keys, int rows, const uint32_t* queries, float* scores, cudaStream_t stream) {
  Ordered& o = kept[layer];
  if (!o.tiles) cudaMalloc(&o.tiles, size_t(131072) * Width * 2);
  if (o.keys != keys || o.rows != rows) {  // another chat, or this one has grown
    order_keys<<<(rows + 255) / 256, 256, 0, stream>>>(keys, rows, o.tiles);
    o.keys = keys;
    o.rows = rows;
  }
  multiply<<<80, 256, 0, stream>>>(o.tiles, rows, queries, scores);
}
