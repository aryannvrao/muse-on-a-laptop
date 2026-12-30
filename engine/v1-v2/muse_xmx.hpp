// Quantized weights times 1 to 32 activation columns on Xe-LPG+ (Arrow Lake-H: DPAS with execution size 8, 32-byte registers,
// no 2D block loads). Formats: IQ4_XS, Q6_K, Q4_K, Q5_K in the "reordered" layout of the SYCL backend. Activations are rounded
// to int8 with one scale per 32 and laid out so that one load brings a group of 32 for all columns. One thread computes 8 output rows, the weights are read and decoded once for all columns.
#pragma once
#include <sycl/sycl.hpp>
#include <sycl/ext/intel/esimd.hpp>
#include <sycl/ext/intel/experimental/grf_size_properties.hpp>
#include <algorithm>
#include <cstdint>
#include <type_traits>
#include <unordered_map>

namespace muse_xmx {
namespace esimd = sycl::ext::intel::esimd;
using esimd::simd;
enum class fmt { iq4_xs, q6_k, q4_k, q5_k };

template <int A> constexpr auto al = esimd::properties{esimd::alignment<A>};

// 8 rows of 8 dwords in, 8 columns of 8 dwords out
ESIMD_INLINE void transpose8(simd<uint32_t, 64> & m) {
    simd<uint32_t, 64> a;
#pragma unroll
    for (int k = 0; k < 3; ++k) {
#pragma unroll
        for (int i = 0; i < 4; ++i) {
            a.template select<8, 2>(i * 16)     = m.template select<8, 1>(i * 8);
            a.template select<8, 2>(i * 16 + 1) = m.template select<8, 1>(i * 8 + 32);
        }
        m = a;
    }
}

// The IQ4 table as arithmetic: a cubic modulo 2^16, exact with a one-bit correction. A register-indirect lookup is 2.5x slower.
template <int N> ESIMD_INLINE simd<int8_t, N> iq4_value(const simd<uint16_t, N> & i) {
    simd<uint16_t, N> p = i * uint16_t(21) - uint16_t(485);
    p = p * i + uint16_t(6645);
    p = p * i - uint16_t(32497);
    simd<uint16_t, N> fix = simd<uint16_t, N>(uint16_t(0x600e)) >> i;
    simd<uint16_t, N> r   = (p >> uint16_t(8)) - (fix & uint16_t(1));
    return r;
}

template <fmt F, int NC> struct kernel {
    static constexpr bool K45 = F == fmt::q4_k || F == fmt::q5_k;  // Q5_K is Q4_K with a fifth bit per weight
    static constexpr int  QS  = F == fmt::q5_k ? 160 : 128;        // bytes of weight bits per block, the scales follow
    static constexpr int P = NC <= 1 ? 1 : NC <= 2 ? 2 : NC <= 4 ? 4 : NC <= 8 ? 8 : NC <= 16 ? 16 : 32;  // columns in the repacked layout
    const uint8_t * w;    // weights
    const int8_t *  yq;   // [group of 32][column][32]
    const uint8_t * ys;   // [half block][group][column] half2(d, sum)
    float *         dst;
    int64_t         nrows, ldd;
    int             nb, n;  // blocks per row, columns to write

    auto get(sycl::ext::oneapi::experimental::properties_tag) const {
        return sycl::ext::oneapi::experimental::properties{sycl::ext::intel::experimental::grf_size<(NC > 8 ? 256 : 128)>};
    }

    void operator()(sycl::nd_item<1> it) const SYCL_ESIMD_KERNEL { rows((int64_t) it.get_global_id(0)); }

    ESIMD_INLINE void rows(int64_t id) const {   // one thread: 8 output rows
        const int           cg   = (int) (id / (nrows / 8));  // group of NC columns
        const int64_t       row0 = (id - cg * (nrows / 8)) * 8;
        const int8_t *      yq   = this->yq + (size_t) cg * P * nb * 256;
        const uint8_t *     ys   = this->ys + (size_t) cg * P * nb * 32;
        float *             dst  = this->dst + cg * NC * ldd;
        const int           n    = this->n - cg * NC;
        const int64_t       NB   = nrows * nb;
        simd<float, NC * 8> acc  = 0.0f;
        simd<uint32_t, 8>   lane({0, 1, 2, 3, 4, 5, 6, 7});
        simd<uint32_t, F == fmt::q6_k ? 128 : 64> rc;
        simd<uint32_t, 8>   w0, w1, w2;
        simd<float, 8>      d, dmin;
        int                 base = 0;
        for (int b = 0; b < nb; ++b) {
            if constexpr (F == fmt::iq4_xs) {
                if ((b & 3) == 0) {  // records of 4 blocks, the last group is moved back so that it ends with the row
                    base = b < nb - 4 ? b : nb - 4;
#pragma unroll
                    for (int k = 0; k < 8; ++k) {
                        rc.template select<8, 1>(k * 8) = esimd::block_load<uint32_t, 8>((const uint32_t *) (w + NB * 128 + ((row0 + k) * nb + base) * 8), al<8>);
                    }
                    transpose8(rc);
                }
                w0 = rc.template select<8, 1>((b - base) * 16);
                w1 = rc.template select<8, 1>((b - base) * 16 + 8);
                simd<sycl::half, 8> dh = w0.template bit_cast_view<sycl::half>().template select<8, 2>(0);
                d  = dh;
                w0 = w0 >> 16;
            } else if constexpr (F == fmt::q6_k) {
                if ((b & 3) == 0) {
                    base = b < nb - 4 ? b : nb - 4;
#pragma unroll
                    for (int k = 0; k < 8; ++k) {
                        rc.template select<16, 1>(k * 16) = esimd::block_load<uint32_t, 16>((const uint32_t *) (w + NB * 192 + ((row0 + k) * nb + base) * 16), al<16>);
                    }
                }
                simd<sycl::half, 8> dh = esimd::gather<sycl::half, 8>((const sycl::half *) (w + NB * 208 + row0 * nb * 2), simd<uint32_t, 8>((lane * nb + b) * 2));
                d = dh;
            } else {
                simd<uint32_t, 8>  ib = lane * nb + b;
                simd<uint32_t, 24> sw = esimd::gather<uint32_t, 24, 3>((const uint32_t *) (w + NB * QS + row0 * nb * 12), simd<uint32_t, 8>(ib * 12));
                w0 = sw.template select<8, 1>(0);
                w1 = sw.template select<8, 1>(8);
                w2 = sw.template select<8, 1>(16);
                simd<uint32_t, 8>   dw = esimd::gather<uint32_t, 8>((const uint32_t *) (w + NB * (QS + 12) + row0 * nb * 4), simd<uint32_t, 8>(ib * 4));
                simd<sycl::half, 8> dh = dw.template bit_cast_view<sycl::half>().template select<8, 2>(0);
                simd<sycl::half, 8> mh = dw.template bit_cast_view<sycl::half>().template select<8, 2>(1);
                d    = dh;
                dmin = mh;
            }
            simd<uint32_t, 64> th;
            if constexpr (F == fmt::q5_k) {
#pragma unroll
                for (int k = 0; k < 8; ++k) {
                    th.template select<8, 1>(k * 8) = esimd::block_load<uint32_t, 8>((const uint32_t *) (w + NB * 128 + ((row0 + k) * nb + b) * 32), al<32>);
                }
                transpose8(th);
            }
#pragma unroll
            for (int hb = 0; hb < 2; ++hb) {
                simd<uint32_t, 64> t0, t1;
#pragma unroll
                for (int k = 0; k < 8; ++k) {
                    const int64_t      ib = (row0 + k) * nb + b;
                    simd<uint32_t, 16> x  = esimd::block_load<uint32_t, 16>((const uint32_t *) (w + ib * 128 + hb * 64), al<64>);
                    t0.template select<8, 1>(k * 8) = x.template select<8, 1>(0);
                    t1.template select<8, 1>(k * 8) = x.template select<8, 1>(8);
                    if constexpr (F == fmt::q6_k) {
                        th.template select<8, 1>(k * 8) = esimd::block_load<uint32_t, 8>((const uint32_t *) (w + NB * 128 + ib * 64 + hb * 32), al<32>);
                    }
                }
                transpose8(t0);
                transpose8(t1);
                if constexpr (F == fmt::q6_k) { transpose8(th); }
#pragma unroll
                for (int g = 0; g < 4; ++g) {
                    const int            gg = hb * 4 + g;
                    simd<int8_t, 256>    A;
                    simd<float, 8>       ws, wm;
                    if constexpr (F == fmt::iq4_xs) {
                        simd<uint8_t, 128>  v;
                        if (g < 2) { v = t0.template select<32, 1>((g % 2) * 32).template bit_cast_view<uint8_t>(); }
                        else       { v = t1.template select<32, 1>((g % 2) * 32).template bit_cast_view<uint8_t>(); }
                        simd<uint16_t, 128> lo = v & uint8_t(15), hi = v >> uint8_t(4);
                        A.template select<128, 1>(0)   = iq4_value<128>(lo);
                        A.template select<128, 1>(128) = iq4_value<128>(hi);
                        simd<int, 8> ls = ((w1 >> (4 * gg)) & 15u) | (((w0 >> (2 * gg)) & 3u) << 4);
                        ws = d * simd<float, 8>(ls - 32);
                    } else if constexpr (F == fmt::q6_k) {
                        simd<uint32_t, 64> x;
                        if (g & 1) { x = t1; } else { x = t0; }
                        x = (x >> (g < 2 ? 0 : 4)) & 0x0F0F0F0Fu;
                        if (g == 0)      { x |= (th << 4) & 0x30303030u; }
                        else if (g == 1) { x |= (th << 2) & 0x30303030u; }
                        else if (g == 2) { x |= th & 0x30303030u; }
                        else             { x |= (th >> 2) & 0x30303030u; }
                        x = ((x | 0x80808080u) - 0x20202020u) ^ 0x80808080u;  // every byte minus 32
                        A = x.template bit_cast_view<int8_t>();
                    } else {
                        simd<uint32_t, 64> x;
                        if (g < 2) { x = t0; } else { x = t1; }
                        x = (x >> (4 * (g % 2))) & 0x0F0F0F0Fu;
                        if constexpr (F == fmt::q5_k) { x |= ((th >> gg) & 0x01010101u) << 4; }
                        A = x.template bit_cast_view<int8_t>();
                        simd<int, 8> si, mi;
                        if (hb == 0) {
                            si = (w0 >> (8 * g)) & 63u;
                            mi = (w1 >> (8 * g)) & 63u;
                        } else {
                            si = ((w2 >> (8 * g)) & 15u) | (((w0 >> (8 * g + 6)) & 3u) << 4);
                            mi = ((w2 >> (8 * g + 4)) & 15u) | (((w1 >> (8 * g + 6)) & 3u) << 4);
                        }
                        ws = d * simd<float, 8>(si);
                        wm = dmin * simd<float, 8>(mi);
                    }
                    simd<uint32_t, P>       yr = esimd::block_load<uint32_t, P>((const uint32_t *) (ys + (b * 8 + gg) * P * 4), al<4>);
                    simd<sycl::half, 2 * P> yh = yr.template bit_cast_view<sycl::half>();
                    simd<float, NC>         yd = yh.template select<NC, NC == 1 ? 1 : 2>(0), ysum;
                    if constexpr (K45) { ysum = yh.template select<NC, NC == 1 ? 1 : 2>(1); }
                    const uint32_t * yp = (const uint32_t *) (yq + (b * 8 + gg) * P * 32);
#pragma unroll
                    for (int c0 = 0; c0 < NC; c0 += 8) {
                        constexpr int Q = P < 8 ? P : 8;
                        constexpr int R = NC < 8 ? NC : 8;
                        simd<uint32_t, Q * 8> Bd = esimd::block_load<uint32_t, Q * 8>(yp + c0 * 8, al<32>);
                        simd<int8_t, R * 32>  B  = Bd.template bit_cast_view<int8_t>().template select<R * 32, 1>(0);
                        simd<int, R * 8>      C;
                        if constexpr (F == fmt::q6_k) {
                            // a group of 32 holds two scales: DPAS runs twice with the other half of the activations blanked
                            simd<uint32_t, R * 8> m = B.template bit_cast_view<uint32_t>();
                            simd<uint32_t, R * 8> m0 = m, m1 = m;
#pragma unroll
                            for (int c = 0; c < R; ++c) {
                                m0.template select<4, 1>(c * 8 + 4) = 0;
                                m1.template select<4, 1>(c * 8)     = 0;
                            }
                            simd<int8_t, R * 32> B0 = m0.template bit_cast_view<int8_t>(), B1 = m1.template bit_cast_view<int8_t>();
                            simd<int, R * 8>     C0 = esimd::xmx::dpas<8, R, int>(A, B0), C1 = esimd::xmx::dpas<8, R, int>(A, B1);
                            const int            kk = hb * 8 + g * 2;
                            simd<uint32_t, 8>    sw = rc.template select<8, 16>((b - base) * 4 + kk / 4);
                            simd<short, 8>       s0 = sw.template bit_cast_view<int8_t>().template select<8, 4>(kk % 4);
                            simd<short, 8>       s1 = sw.template bit_cast_view<int8_t>().template select<8, 4>(kk % 4 + 1);
#pragma unroll
                            for (int c = 0; c < R; ++c) {
                                C.template select<8, 1>(c * 8) = C0.template select<8, 1>(c * 8) * s0 + C1.template select<8, 1>(c * 8) * s1;
                            }
                        } else {
                            C = esimd::xmx::dpas<8, R, int>(A, B);
                        }
#pragma unroll
                        for (int c = 0; c < R; ++c) {
                            simd<float, 8> f = C.template select<8, 1>(c * 8);
                            if constexpr (F == fmt::q6_k) { f = f * d; } else { f = f * ws; }
                            acc.template select<8, 1>((c0 + c) * 8) += f * float(yd[c0 + c]);
                            if constexpr (K45) { acc.template select<8, 1>((c0 + c) * 8) -= wm * float(ysum[c0 + c]); }
                        }
                    }
                }
            }
        }
#pragma unroll
        for (int c = 0; c < NC; ++c) {
            if (c < n) { esimd::block_store<float, 8>(dst + c * ldd + row0, acc.template select<8, 1>(c * 8), al<4>); }
        }
    }
};

// IQ4_XS with everything requested ahead: while a thread works on one half block, the next one is on its way into registers, and
// the activations of the next group too. Without this a thread waits for each load behind all weights its core has requested, and
// 32 columns take 1.35 times as long.
template <int NC> struct flow {
    static constexpr int P = kernel<fmt::iq4_xs, NC>::P;
    const uint8_t * w;
    const int8_t *  yq;
    const uint8_t * ys;
    float *         dst;
    int64_t         nrows, ldd;
    int             nb, n;

    auto get(sycl::ext::oneapi::experimental::properties_tag) const {
        return sycl::ext::oneapi::experimental::properties{sycl::ext::intel::experimental::grf_size<(NC > 8 ? 256 : 128)>};
    }

    void operator()(sycl::nd_item<1> it) const SYCL_ESIMD_KERNEL { rows((int64_t) it.get_global_id(0)); }

    ESIMD_INLINE void load_w(simd<uint32_t, 128> & v, const uint8_t * p) const {
        const int64_t step = (int64_t) nb * 128;
#pragma unroll
        for (int k = 0; k < 8; ++k) { v.template select<16, 1>(k * 16) = esimd::block_load<uint32_t, 16>((const uint32_t *) (p + k * step), al<64>); }
    }
    ESIMD_INLINE void load_rc(simd<uint32_t, 64> & v, const uint8_t * p) const {
        const int64_t step = (int64_t) nb * 8;
#pragma unroll
        for (int k = 0; k < 8; ++k) { v.template select<8, 1>(k * 8) = esimd::block_load<uint32_t, 8>((const uint32_t *) (p + k * step), al<8>); }
    }
    ESIMD_INLINE void load_y(simd<uint32_t, P * 8> & v, simd<uint32_t, P> & s, const int8_t * p, const uint8_t * q) const {
        constexpr int Q = P < 8 ? P : 8;
#pragma unroll
        for (int k = 0; k < P; k += Q) { v.template select<Q * 8, 1>(k * 8) = esimd::block_load<uint32_t, Q * 8>((const uint32_t *) (p + k * 32), al<32>); }
        s = esimd::block_load<uint32_t, P>((const uint32_t *) q, al<4>);
    }

    ESIMD_INLINE void rows(int64_t id) const {
        const int       cg   = (int) (id / (nrows / 8));
        const int64_t   row0 = (id - cg * (nrows / 8)) * 8, NB = nrows * nb;
        const int8_t *  py   = yq + (size_t) cg * P * nb * 256;
        const uint8_t * ps   = ys + (size_t) cg * P * nb * 32;
        const uint8_t * pw   = w + row0 * nb * 128;
        const uint8_t * pr   = w + NB * 128 + row0 * nb * 8;
        float *         dst  = this->dst + cg * NC * ldd;
        const int       n    = this->n - cg * NC;
        simd<float, NC * 8>  acc = 0.0f;
        simd<uint32_t, 128>  wv[2];
        simd<uint32_t, P * 8> yv[2];
        simd<uint32_t, P>     sv[2];
        simd<uint32_t, 64>   rn, rc;
        int                  base = 0;
        load_w(wv[0], pw);
        load_rc(rn, pr);
        load_y(yv[0], sv[0], py, ps);
        for (int b = 0; b < nb; ++b) {
            if ((b & 3) == 0) {
                base = b < nb - 4 ? b : nb - 4;
                rc   = rn;
                transpose8(rc);
                if (b + 4 < nb) { load_rc(rn, pr + (b + 4 < nb - 4 ? b + 4 : nb - 4) * 8); }
            }
            simd<uint32_t, 8>   w0 = rc.template select<8, 1>((b - base) * 16), w1 = rc.template select<8, 1>((b - base) * 16 + 8);
            simd<sycl::half, 8> dh = w0.template bit_cast_view<sycl::half>().template select<8, 2>(0);
            simd<float, 8>      d  = dh;
            w0 = w0 >> 16;
            const bool more = b + 1 < nb;
#pragma unroll
            for (int hb = 0; hb < 2; ++hb) {
                if (hb == 0) { load_w(wv[1], pw + b * 128 + 64); } else if (more) { load_w(wv[0], pw + b * 128 + 128); }
                simd<uint32_t, 64> tt[2];
#pragma unroll
                for (int k = 0; k < 8; ++k) {
                    tt[0].template select<8, 1>(k * 8) = wv[hb].template select<8, 1>(k * 16);
                    tt[1].template select<8, 1>(k * 8) = wv[hb].template select<8, 1>(k * 16 + 8);
                }
                transpose8(tt[0]);
                transpose8(tt[1]);
#pragma unroll
                for (int g = 0; g < 4; ++g) {
                    const int gg = hb * 4 + g;
                    if (gg < 7 || more) {
                        load_y(yv[(gg + 1) & 1], sv[(gg + 1) & 1], py + (size_t) (b * 8 + gg + 1) * P * 32, ps + (size_t) (b * 8 + gg + 1) * P * 4);
                    }
                    simd<int8_t, 256>    A;
                    simd<uint32_t, 32>  v32 = tt[g / 2].template select<32, 1>((g % 2) * 32);
                    simd<uint8_t, 128>  v   = v32.template bit_cast_view<uint8_t>();
                    simd<uint16_t, 128> lo = v & uint8_t(15), hi = v >> uint8_t(4);
                    A.template select<128, 1>(0)   = iq4_value<128>(lo);
                    A.template select<128, 1>(128) = iq4_value<128>(hi);
                    simd<int, 8>   ls = ((w1 >> (4 * gg)) & 15u) | (((w0 >> (2 * gg)) & 3u) << 4);
                    simd<float, 8> ws = d * simd<float, 8>(ls - 32);
                    simd<uint32_t, P>       yr = sv[gg & 1];
                    simd<sycl::half, 2 * P> yh = yr.template bit_cast_view<sycl::half>();
                    simd<float, NC>         yd = yh.template select<NC, NC == 1 ? 1 : 2>(0);
#pragma unroll
                    for (int c0 = 0; c0 < NC; c0 += 8) {
                        constexpr int R = NC < 8 ? NC : 8;
                        simd<uint32_t, R * 8> Bd = yv[gg & 1].template select<R * 8, 1>(c0 * 8);
                        simd<int8_t, R * 32>  B  = Bd.template bit_cast_view<int8_t>();
                        simd<int, R * 8>      C  = esimd::xmx::dpas<8, R, int>(A, B);
#pragma unroll
                        for (int c = 0; c < R; ++c) {
                            simd<float, 8> f = C.template select<8, 1>(c * 8);
                            f = f * ws;
                            acc.template select<8, 1>((c0 + c) * 8) += f * float(yd[c0 + c]);
                        }
                    }
                }
            }
        }
#pragma unroll
        for (int c = 0; c < NC; ++c) {
            if (c < n) { esimd::block_store<float, 8>(dst + c * ldd + row0, acc.template select<8, 1>(c * 8), al<4>); }
        }
    }
};

// scratch memory for the repacked activations of one queue, which runs its kernels in order
inline uint8_t * scratch(sycl::queue & q, size_t size) {
    static std::unordered_map<sycl::queue *, std::pair<uint8_t *, size_t>> pool;
    auto & p = pool[&q];
    if (p.second < size) {
        q.wait();
        if (p.first) { sycl::free(p.first, q); }
        p.second = size + size / 2;
        p.first  = sycl::aligned_alloc_device<uint8_t>(64, p.second, q);
    }
    return p.first;
}

// one of several matrices that are multiplied with the same activations
struct item {
    fmt             f;
    const uint8_t * w;
    float *         dst;
    int64_t         nrows, ldd;
};

// up to 4 matrices (IQ4_XS or Q5_K) in one launch, so that the chip does not run empty after each of them
template <int NC, bool MIXED> struct batch {
    item            it[4];
    int64_t         end[4];   // threads up to and including each matrix
    const int8_t *  yq;
    const uint8_t * ys;
    int             nb, n;

    auto get(sycl::ext::oneapi::experimental::properties_tag) const {
        return sycl::ext::oneapi::experimental::properties{sycl::ext::intel::experimental::grf_size<(NC > 8 ? 256 : 128)>};
    }

    void operator()(sycl::nd_item<1> nd) const SYCL_ESIMD_KERNEL {
        const int64_t id = nd.get_global_id(0);
        const bool      a = id < end[0], b = id < end[1], c = id < end[2];
        const uint8_t * w = a ? it[0].w : b ? it[1].w : c ? it[2].w : it[3].w;
        float *         d = a ? it[0].dst : b ? it[1].dst : c ? it[2].dst : it[3].dst;
        const int64_t   r = a ? it[0].nrows : b ? it[1].nrows : c ? it[2].nrows : it[3].nrows;
        const int64_t   l = a ? it[0].ldd : b ? it[1].ldd : c ? it[2].ldd : it[3].ldd;
        const int64_t   s = a ? 0 : b ? end[0] : c ? end[1] : end[2];
        if constexpr (MIXED) {
            const fmt f = a ? it[0].f : b ? it[1].f : c ? it[2].f : it[3].f;
            if (f == fmt::q5_k) {
                kernel<fmt::q5_k, NC>{w, yq, ys, d, r, l, nb, n}.rows(id - s);
                return;
            }
        }
        flow<NC>{w, yq, ys, d, r, l, nb, n}.rows(id - s);
    }
};

template <int NC> struct prepared { int8_t * yq; uint8_t * ys; };

// rounds n columns of activations to int8, one scale per 32 like q8_1, and lays them out for kernels with NC columns
template <int NC> prepared<NC> repack(sycl::queue & q, const float * y, int ne00, int n, int64_t stride_y) {
    constexpr int P = kernel<fmt::iq4_xs, NC>::P;
    const int     nb = ne00 / 256, G = (n + NC - 1) / NC;
    int8_t *      yq = (int8_t *) scratch(q, (size_t) G * P * ne00 * 9 / 8 + 128);
    uint8_t *     ys = (uint8_t *) yq + (size_t) G * P * ne00;
    q.parallel_for(sycl::range<1>((size_t) nb * n), [=](sycl::id<1> i) SYCL_ESIMD_KERNEL {
        const int     col = i[0] / nb, b = i[0] % nb, c = col % NC, cg = col / NC;
        const float * s  = y + col * stride_y + b * 256;
        int8_t *      yg = yq + (size_t) cg * P * ne00;
        simd<float, 256> v;
#pragma unroll
        for (int k = 0; k < 4; ++k) { v.template select<64, 1>(k * 64) = esimd::block_load<float, 64>(s + k * 64, al<4>); }
        simd<float, 16> ds;
#pragma unroll
        for (int g = 0; g < 8; ++g) {
            simd<float, 32>  x = v.template select<32, 1>(g * 32);
            simd<float, 32>  a = esimd::abs(x);
            const float      m = esimd::hmax<float>(a), d = m / 127.f, id = m > 0 ? 127.f / m : 0.f;
            x = x * id;
            x = esimd::rnde<float>(x);
            simd<int8_t, 32> e = x;
            esimd::block_store<int8_t, 32>(yg + ((size_t) (b * 8 + g) * P + c) * 32, e, al<32>);
            ds[g * 2]     = d;
            ds[g * 2 + 1] = d * esimd::reduce<float>(x, std::plus<>());
        }
        simd<sycl::half, 16> dh  = ds;
        simd<uint32_t, 8>    du  = dh.template bit_cast_view<uint32_t>();
        simd<uint32_t, 8>    off = simd<uint32_t, 8>({0, 1, 2, 3, 4, 5, 6, 7}) * uint32_t(P * 4) + uint32_t((b * 8 * P + c) * 4);
        esimd::scatter<uint32_t, 8>((uint32_t *) (ys + (size_t) cg * P * nb * 32), off, du);
    });
    return {yq, ys};
}

template <fmt F, int NC>
void launch(sycl::queue & q, const uint8_t * w, const float * y, float * dst, int ne00, int64_t nrows, int n, int64_t stride_y, int64_t ldd) {
    using K = std::conditional_t<F == fmt::iq4_xs, flow<NC>, kernel<F, NC>>;
    const int  nb = ne00 / 256, G = (n + NC - 1) / NC;
    const auto p  = repack<NC>(q, y, ne00, n, stride_y);
    q.parallel_for(sycl::nd_range<1>(nrows / 8 * G, 1), K{w, p.yq, p.ys, dst, nrows, ldd, nb, n});
}

inline int64_t & split_rows() {
    static int64_t n = 1024;
    return n;
}

// nc activation columns, up to 32 at a time
inline void run(fmt f, sycl::queue & q, const uint8_t * w, const float * y, float * dst, int ne00, int64_t nrows, int64_t nc, int64_t stride_y, int64_t ldd) {
    for (int64_t c = 0; c < nc;) {
        const int       n  = (int) std::min<int64_t>(32, nc - c);
        const float *   yc = y + c * stride_y;
        float *         dc = dst + c * ldd;
        auto            go = [&](auto k) {
            constexpr int NC = decltype(k)::value;
            switch (f) {
                case fmt::iq4_xs: launch<fmt::iq4_xs, NC>(q, w, yc, dc, ne00, nrows, n, stride_y, ldd); break;
                case fmt::q6_k:   launch<fmt::q6_k, NC>(q, w, yc, dc, ne00, nrows, n, stride_y, ldd); break;
                case fmt::q4_k:   launch<fmt::q4_k, NC>(q, w, yc, dc, ne00, nrows, n, stride_y, ldd); break;
                case fmt::q5_k:   launch<fmt::q5_k, NC>(q, w, yc, dc, ne00, nrows, n, stride_y, ldd); break;
            }
        };
        const int cols = nrows <= split_rows() ? 1 : n;   // too few rows to fill the chip: every column gets its own threads
        if (cols == 1)    { go(std::integral_constant<int, 1>()); }
        else if (cols == 2)  { go(std::integral_constant<int, 2>()); }
        else if (cols <= 4)  { go(std::integral_constant<int, 4>()); }
        else if (cols <= 8)  { go(std::integral_constant<int, 8>()); }
        else if (cols <= 16) { go(std::integral_constant<int, 16>()); }
        else              { go(std::integral_constant<int, 32>()); }
        c += n;
    }
}

template <int NC> void launch_batch(sycl::queue & q, const item * m, int count, int64_t first, const float * y, int ne00, int n, int64_t stride_y) {
    const auto p = repack<NC>(q, y, ne00, n, stride_y);
    auto       go = [&](auto b) {
        int64_t at = 0;
        for (int i = 0; i < 4; ++i) {
            b.it[i] = m[i < count ? i : count - 1];
            b.it[i].dst += first * b.it[i].ldd;
            if (i < count) { at += m[i].nrows / 8; }
            b.end[i] = at;
        }
        b.yq = p.yq; b.ys = p.ys; b.nb = ne00 / 256; b.n = n;
        q.parallel_for(sycl::nd_range<1>(at, 1), b);
    };
    if (std::any_of(m, m + count, [](const item & i) { return i.f != fmt::iq4_xs; })) { go(batch<NC, true>()); } else { go(batch<NC, false>()); }
}

// the same activations times 2 to 4 matrices, the smallest matrices first
inline void run_batch(sycl::queue & q, item * m, int count, const float * y, int ne00, int64_t nc, int64_t stride_y) {
    std::stable_sort(m, m + count, [](const item & a, const item & b) { return a.nrows < b.nrows; });
    for (int64_t c = 0; c < nc;) {
        const int       n  = (int) std::min<int64_t>(32, nc - c);
        const float *   yc = y + c * stride_y;
        if (n == 1)       { launch_batch<1>(q, m, count, c, yc, ne00, n, stride_y); }
        else if (n == 2)  { launch_batch<2>(q, m, count, c, yc, ne00, n, stride_y); }
        else if (n <= 4)  { launch_batch<4>(q, m, count, c, yc, ne00, n, stride_y); }
        else if (n <= 8)  { launch_batch<8>(q, m, count, c, yc, ne00, n, stride_y); }
        else if (n <= 16) { launch_batch<16>(q, m, count, c, yc, ne00, n, stride_y); }
        else              { launch_batch<32>(q, m, count, c, yc, ne00, n, stride_y); }
        c += n;
    }
}
}  // namespace muse_xmx
