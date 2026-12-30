// Attention for 128-wide heads with a q8_0 cache on Xe-LPG+ (DPAS with execution size 8). One thread serves 8 query heads of one
// token over a range of keys: scores by int8 DPAS (queries quantized like the cache, as the CPU backend does), softmax kept
// relative to a running maximum, values summed by half precision DPAS with float accumulators. A second kernel joins the ranges.
#pragma once
#include "muse_xmx.hpp"

namespace muse_attn {
namespace esimd = sycl::ext::intel::esimd;
using esimd::simd;
using muse_xmx::al;

struct args {
    const uint8_t * q;      // float [128] per token (stride q_tok) and head (stride q_head)
    const uint8_t * k;      // q8_0 rows: stride k_row per key, k_head per head
    const uint8_t * v;
    const uint8_t * mask;   // half [n_kv] per token, stride m_tok, or null
    float *         dst;    // [128][heads][tokens]
    int64_t         q_tok, q_head, k_row, k_head, v_row, v_head, m_tok;
    int             n_tok, n_head, n_head_kv, n_kv;
    float           scale;
};

constexpr int TILE = 1024 + 128;            // bytes: int8 [4 blocks][8 dwords][8 queries], then float scale [4][8]
constexpr int PART = 4096 + 64;             // bytes: float [16 groups of 8 dims][8 queries][8], then max[8], sum[8]
constexpr float LOW = -1e30f;
constexpr int ROW = 272;                    // bytes per key: 2 heads of 136. Constant, as 64-bit multiplications are emulated here

// dword aligned loads through the cached load/store unit, not the legacy port
template <int A> constexpr auto lsc = esimd::properties{esimd::alignment<A>, esimd::cache_hint_L1<esimd::cache_hint::cached>, esimd::cache_hint_L2<esimd::cache_hint::cached>};

struct prepare {
    args      a;
    uint8_t * tiles;
    void operator()(sycl::id<1> id) const SYCL_ESIMD_KERNEL {
        const int       g    = id[0];       // group = token * (n_head / 8) + head / 8
        const int       ng   = a.n_head / 8;
        const uint8_t * base = a.q + (g / ng) * a.q_tok + (g % ng) * 8 * a.q_head;
        uint8_t *       out  = tiles + (int64_t) g * TILE;
#pragma unroll
        for (int j = 0; j < 4; ++j) {
            simd<uint32_t, 64> t;
            simd<float, 8>     sc;
#pragma unroll
            for (int q = 0; q < 8; ++q) {
                simd<float, 32> x = esimd::block_load<float, 32>((const float *) (base + q * a.q_head) + j * 32, al<4>);
                simd<float, 32> m = esimd::abs<float>(x);
                const float     s = esimd::hmax<float>(m);
                simd<float, 32> y = x * (s > 0 ? 127.0f / s : 0.0f);
                simd<int, 32>   i = esimd::rnde<float>(y);
                simd<int8_t, 32> b = i;
                t.template select<8, 1>(q * 8) = b.template bit_cast_view<uint32_t>();
                sc[q] = s * a.scale / 127.0f;
            }
            muse_xmx::transpose8(t);
            esimd::block_store<uint32_t, 64>((uint32_t *) (out + j * 256), t, al<64>);
            esimd::block_store<float, 8>((float *) (out + 1024 + j * 32), sc, al<32>);
        }
    }
};

struct scan {
    args            a;
    const uint8_t * tiles;
    uint8_t *       parts;
    int             n_part, keys;           // ranges per group, keys per range (a multiple of 16)
    float           far;                    // keys this far below the best score so far have no measurable share (e^-20), so their values are not fetched
    int             from, to;               // the block of keys all groups work on now; later blocks carry on with the sums of the earlier ones

    auto get(sycl::ext::oneapi::experimental::properties_tag) const {
        return sycl::ext::oneapi::experimental::properties{sycl::ext::intel::experimental::grf_size<256>};
    }

    void operator()(sycl::nd_item<1> it) const SYCL_ESIMD_KERNEL {
        const int       id = (int) it.get_global_id(0), g = id / n_part, c = id % n_part;
        const int       ng = a.n_head / 8, tok = g / ng, hk = (g % ng) / (ng / a.n_head_kv);
        const uint8_t * kp = a.k + hk * a.k_head;
        const uint8_t * vp = a.v + hk * a.v_head;
        const uint8_t * tp = tiles + (int64_t) g * TILE;

        simd<float, 32> dq = esimd::block_load<float, 32>((const float *) (tp + 1024), lsc<64>);

        simd<float, 1024> acc = 0.0f;       // [16 groups of 8 dims][8 queries][8 dims]
        simd<float, 8>    sum = 0.0f, top = LOW, best = LOW;

        const int       begin = from + c * keys, end = begin + keys < to ? begin + keys : to;
        float *         out   = (float *) (parts + (int64_t) id * PART);
        if (from > 0) {
            if (begin >= to) { return; }
#pragma unroll
            for (int i = 0; i < 16; ++i) { acc.template select<64, 1>(i * 64) = esimd::block_load<float, 64>(out + i * 64, lsc<64>); }
            top = esimd::block_load<float, 8>(out + 1024, lsc<32>);
            sum = esimd::block_load<float, 8>(out + 1032, lsc<32>);
            best = top;                     // the best score of all ranges in the earlier blocks; a neighbour may just be raising its own, both values are right
            const float * o = (const float *) (parts + (int64_t) g * n_part * PART) + 1024;
            for (int i = 0; i < n_part; ++i) { best = esimd::max<float>(best, esimd::block_load<float, 8>(o + i * (PART / 4), lsc<32>)); }
        }
        const uint8_t * kb  = kp + (int64_t) begin * ROW;
        const uint8_t * vb  = vp + (int64_t) begin * ROW;
        const uint8_t * mb  = a.mask + tok * a.m_tok + begin * 2;
        for (int k0 = begin; k0 < end; k0 += 16, kb += 16 * ROW, vb += 16 * ROW, mb += 32) {
            simd<float, 16> mk = 0.0f;
            if (a.mask) {
                simd<uint32_t, 8>    mw = esimd::block_load<uint32_t, 8>((const uint32_t *) mb, lsc<4>);
                simd<sycl::half, 16> mh = mw.template bit_cast_view<sycl::half>();
                mk = mh;
                if ((mk < LOW).all()) { continue; }
            }
            simd<float, 128> L;             // [16 keys][8 queries]
#pragma unroll
            for (int h = 0; h < 2; ++h) {
                simd<uint32_t, 320> r;      // 8 keys of 136 bytes, each from a register boundary, so that the loads overlap
#pragma unroll
                for (int k = 0; k < 8; ++k) {
                    const uint32_t * p = (const uint32_t *) (kb + (h * 8 + k) * ROW);
                    r.template select<32, 1>(k * 40)     = esimd::block_load<uint32_t, 32>(p, lsc<4>);
                    r.template select<2, 1>(k * 40 + 32) = esimd::block_load<uint32_t, 2>(p + 32, lsc<4>);
                }
                simd<uint32_t, 256> Q;
#pragma unroll
                for (int j = 0; j < 4; ++j) { Q.template select<64, 1>(j * 64) = esimd::block_load<uint32_t, 64>((const uint32_t *) (tp + j * 256), lsc<64>); }
                simd<float, 64> s = 0.0f;
#ifdef NO_K
                s.template select<34, 1>(0) = r.template select<34, 1>(0);
#else
#pragma unroll
                for (int j = 0; j < 4; ++j) {
                    simd<int8_t, 256>   A;
                    simd<sycl::half, 8> dh;
#pragma unroll
                    for (int k = 0; k < 8; ++k) {
                        A.template select<32, 1>(k * 32) = r.template bit_cast_view<int8_t>().template select<32, 1>(k * 160 + j * 34 + 2);
                        dh.template select<1, 1>(k)      = r.template bit_cast_view<sycl::half>().template select<1, 1>(k * 80 + j * 17);
                    }
                    simd<float, 8>    dk = dh;
                    simd<int8_t, 256> B  = Q.template select<64, 1>(j * 64).template bit_cast_view<int8_t>();
                    simd<int, 64>     C  = esimd::xmx::dpas<8, 8, int>(B, A);
                    simd<float, 64>   f  = C;
                    simd<float, 8>    dj = dq.template select<8, 1>(j * 8);
#pragma unroll
                    for (int k = 0; k < 8; ++k) { s.template select<8, 1>(k * 8) += f.template select<8, 1>(k * 8) * (dj * float(dk[k])); }
                }
#endif
                L.template select<64, 1>(h * 64) = s;
            }
            simd<float, 8> mx = LOW;
#pragma unroll
            for (int k = 0; k < 16; ++k) {
                simd<float, 8> l = L.template select<8, 1>(k * 8) + float(mk[k]);
                l = esimd::max<float>(l, LOW);
                L.template select<8, 1>(k * 8) = l;
                mx = esimd::max<float>(mx, l);
            }
            best = esimd::max<float>(best, mx);
            if ((mx < best - far).all()) { continue; }
            mx = esimd::max<float>(mx, top);
#ifdef NO_RESCALE
            top = mx;
            if (false) {
#else
            if ((mx > top).any()) {
#endif
                simd<float, 8> d = top - mx;
                simd<float, 8> f = esimd::exp<float>(d);
                sum *= f;
                for (int i = 0; i < 16; ++i) {
#pragma unroll
                    for (int q = 0; q < 8; ++q) { acc.template select<8, 1>(i * 64 + q * 8) *= float(f[q]); }
                }
                top = mx;
            }
            simd<float, 128> P;             // [8 queries][16 keys]
#pragma unroll
            for (int h = 0; h < 2; ++h) {
                simd<float, 64> e = L.template select<64, 1>(h * 64);
#pragma unroll
                for (int k = 0; k < 8; ++k) { e.template select<8, 1>(k * 8) -= top; }
#ifdef NO_EXP
                e = e * 0.001f + 1.0f;
#else
                e = esimd::exp<float>(e);
#endif
#pragma unroll
                for (int k = 0; k < 8; ++k) { sum += e.template select<8, 1>(k * 8); }
                simd<uint32_t, 64> u = e.template bit_cast_view<uint32_t>();
                muse_xmx::transpose8(u);
#pragma unroll
                for (int q = 0; q < 8; ++q) { P.template select<8, 1>(q * 16 + h * 8) = u.template bit_cast_view<float>().template select<8, 1>(q * 8); }
            }
#ifndef NO_V
#pragma unroll
            for (int j = 0; j < 4; ++j) {
                simd<int8_t, 512>    I;     // [8 key pairs][32 dims][2]
                simd<sycl::half, 16> dh;
                {
                    // 64 bytes around the block of 34, inside the row of 136
                    constexpr int       from[4] = {0, 32, 68, 72}, at[4] = {0, 2, 0, 30};
                    simd<uint32_t, 256> r;
#pragma unroll
                    for (int k = 0; k < 16; ++k) { r.template select<16, 1>(k * 16) = esimd::block_load<uint32_t, 16>((const uint32_t *) (vb + k * ROW + from[j]), lsc<4>); }
#pragma unroll
                    for (int k = 0; k < 16; ++k) {
                        dh.template select<1, 1>(k) = r.template bit_cast_view<sycl::half>().template select<1, 1>(k * 32 + at[j] / 2);
                        I.template select<32, 2>((k / 2) * 64 + (k & 1)) = r.template bit_cast_view<int8_t>().template select<32, 1>(k * 64 + at[j] + 2);
                    }
                }
                simd<float, 16>       dv = dh;
                simd<sycl::half, 128> W;
#pragma unroll
                for (int q = 0; q < 8; ++q) {
                    simd<float, 16> w = P.template select<16, 1>(q * 16) * dv;
                    W.template select<16, 1>(q * 16) = simd<sycl::half, 16>(w);
                }
#pragma unroll
                for (int d = 0; d < 4; ++d) {
                    simd<sycl::half, 128> B;
#ifdef NO_CONV
                    B = I.template select<256, 1>((d & 1) * 256).template bit_cast_view<sycl::half>();
#else
#pragma unroll
                    for (int p = 0; p < 8; ++p) { B.template select<16, 1>(p * 16) = simd<sycl::half, 16>(simd<int8_t, 16>(I.template select<16, 1>(p * 64 + d * 16))); }
#endif
                    const int       at = (j * 4 + d) * 64;
                    simd<float, 64> o  = acc.template select<64, 1>(at);
#ifdef NO_DPASV
                    simd<float, 64> bb = B.template bit_cast_view<float>(), ww = W.template bit_cast_view<float>();
                    acc.template select<64, 1>(at) = o + bb * ww;
#else
                    acc.template select<64, 1>(at) = esimd::xmx::dpas<8, 8, float>(o, B, W);
#endif
                }
            }
#endif
        }
#pragma unroll
        for (int i = 0; i < 16; ++i) { esimd::block_store<float, 64>(out + i * 64, acc.template select<64, 1>(i * 64), al<64>); }
        esimd::block_store<float, 8>(out + 1024, top, al<32>);
        esimd::block_store<float, 8>(out + 1032, sum, al<32>);
    }
};

struct join {
    args            a;
    const uint8_t * parts;
    int             n_part;
    void operator()(sycl::id<1> id) const SYCL_ESIMD_KERNEL {   // one thread per group and 8 dims
        const int       gd = (int) id[0], g = gd / 16, d8 = gd % 16, ng = a.n_head / 8;
        const uint8_t * p  = parts + (int64_t) g * n_part * PART;
        simd<float, 8>  top = LOW, sum = 0.0f;
        simd<float, 64> o = 0.0f;
        for (int c = 0; c < n_part; c += 8) {   // the running maximum again, 8 ranges at a time so that their loads overlap
            simd<float, 128> h = 0.0f;
            simd<float, 512> x;
#pragma unroll
            for (int i = 0; i < 8; ++i) {
                if (c + i < n_part) {
                    const float * s = (const float *) (p + (c + i) * PART);
                    h.template select<16, 1>(i * 16) = esimd::block_load<float, 16>(s + 1024, lsc<64>);
                    x.template select<64, 1>(i * 64) = esimd::block_load<float, 64>(s + d8 * 64, lsc<64>);
                }
            }
#pragma unroll
            for (int i = 0; i < 8; ++i) {
                if (c + i < n_part) {
                    simd<float, 8> m = h.template select<8, 1>(i * 16), n = esimd::max<float>(top, m);
                    simd<float, 8> fo = top - n, fn = m - n;
                    fo  = esimd::exp<float>(fo);
                    fn  = esimd::exp<float>(fn);
                    sum = sum * fo + h.template select<8, 1>(i * 16 + 8) * fn;
#pragma unroll
                    for (int q = 0; q < 8; ++q) { o.template select<8, 1>(q * 8) = o.template select<8, 1>(q * 8) * float(fo[q]) + x.template select<8, 1>(i * 64 + q * 8) * float(fn[q]); }
                    top = n;
                }
            }
        }
        float * d = a.dst + ((int64_t) (g / ng) * a.n_head + (g % ng) * 8) * 128 + d8 * 8;
#pragma unroll
        for (int q = 0; q < 8; ++q) {
            const float    s = sum[q];
            simd<float, 8> y = o.template select<8, 1>(q * 8) * (s > 0 ? 1.0f / s : 0.0f);
            esimd::block_store<float, 8>(d + q * 128, y, al<4>);
        }
    }
};

inline void run(sycl::queue & q, const args & a) {
    const int groups = a.n_tok * a.n_head / 8;
#ifndef THREADS
#define THREADS 512
#endif
    static const int   BLOCK = getenv("MUSE_BLOCK") ? std::max(16, atoi(getenv("MUSE_BLOCK")) / 16 * 16) : 4096;
    static const float FAR   = getenv("MUSE_FAR") ? (float) atof(getenv("MUSE_FAR")) : 20.0f;
    const int block  = groups >= 16 && a.n_kv > BLOCK ? BLOCK : a.n_kv;            // 4,096 keys and values are 2.2 MB: they stay in the chip's cache until every word has used them
    int       keys   = (int) (((int64_t) block * groups / THREADS + 15) / 16 * 16);    // one range per hardware thread
    keys             = std::min(std::max(keys, 64), (block + 15) / 16 * 16);
    const int n_part = (block + keys - 1) / keys;
    static std::unordered_map<sycl::queue *, std::pair<uint8_t *, size_t>> pool;
    auto &       p    = pool[&q];
    const size_t size = (size_t) groups * TILE + (size_t) groups * n_part * PART;
    if (p.second < size) {
        q.wait();
        if (p.first) { sycl::free(p.first, q); }
        p.second = size + size / 2;
        p.first  = sycl::aligned_alloc_device<uint8_t>(64, p.second, q);
    }
    uint8_t * tiles = p.first;
    uint8_t * parts = p.first + (size_t) groups * TILE;
    q.parallel_for(sycl::range<1>(groups), prepare{a, tiles});
    for (int from = 0; from < a.n_kv; from += block) {
        q.parallel_for(sycl::nd_range<1>((size_t) groups * n_part, 1), scan{a, tiles, parts, n_part, keys, FAR, from, std::min(from + block, a.n_kv)});
    }
    q.parallel_for(sycl::range<1>((size_t) groups * 16), join{a, parts, n_part});
}
}  // namespace muse_attn
