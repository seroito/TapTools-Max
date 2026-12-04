/// @file
/// @brief      Unit tests for tap.jit.sum's char-matrix analysis (quantity / location).
/// @details    The Jitter API is not part of the mock kernel, so these drive the plain C++ analysis in
///             tap.jit.sum_presence.h directly, against a transcription of the original's loop.
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2002-2026 Timothy Place.

#include <random>
#include <vector>

#include "c74_min_unittest.h" // required unit-test header (defines main via Catch)
#include "tap.jit.sum_presence.h"

namespace {

    using jit_sum_detail::analyze_char;
    using jit_sum_detail::presence;

    /// The original default-mode char loop (source/tap.jit.sum/tap.jit.sum.cpp, parent of b62bba8),
    /// transcribed: plane 0 tested once per plane, the count divided by width * height * planes.
    presence original(const std::vector<unsigned char>& m, long width, long height, long planes) {
        double sum     = 0.0;
        double row_acc = 0.0;
        double col_acc = 0.0;
        for (long i = 0; i < height; ++i) {
            const unsigned char* ip = m.data() + (i * width * planes);
            for (long j = 0; j < width; ++j) {
                for (long k = 0; k < planes; ++k) {
                    if (ip[j * planes] != 0) {
                        sum += 1.0;
                        row_acc += static_cast<double>(i);
                        col_acc += static_cast<double>(j);
                    }
                }
            }
        }
        if (sum != 0.0) {
            row_acc /= sum;
            col_acc /= sum;
        }
        const double divisor = static_cast<double>(width * height * planes);
        return {sum / divisor, col_acc / static_cast<double>(width), row_acc / static_cast<double>(height)};
    }

} // namespace

SCENARIO("tap.jit.sum reports nothing for an empty char matrix") {
    const std::vector<unsigned char> m(4 * 2, 0);
    const auto                       p = analyze_char(m.data(), 4, 2, 4, 1);
    REQUIRE(p.quantity == Approx(0.0));
    REQUIRE(p.x == Approx(0.0));
    REQUIRE(p.y == Approx(0.0));
}

SCENARIO("tap.jit.sum reports the share and mean position of the non-zero cells") {
    GIVEN("a 4 x 2 one-plane matrix with one cell on at column 3, row 1") {
        std::vector<unsigned char> m(4 * 2, 0);
        m[(1 * 4) + 3] = 255;
        const auto p   = analyze_char(m.data(), 4, 2, 4, 1);
        REQUIRE(p.quantity == Approx(1.0 / 8.0));
        REQUIRE(p.x == Approx(3.0 / 4.0));
        REQUIRE(p.y == Approx(1.0 / 2.0));
    }
    GIVEN("two cells on at (0, 0) and (2, 1)") {
        std::vector<unsigned char> m(4 * 2, 0);
        m[0]           = 1;
        m[(1 * 4) + 2] = 1;
        const auto p   = analyze_char(m.data(), 4, 2, 4, 1);
        REQUIRE(p.quantity == Approx(2.0 / 8.0));
        REQUIRE(p.x == Approx(1.0 / 4.0)); // mean column 1
        REQUIRE(p.y == Approx(0.5 / 2.0)); // mean row 0.5
    }
}

SCENARIO("tap.jit.sum decides by the first plane only, as the original did") {
    // 2 x 1, four planes: cell 0 has plane 0 on, cell 1 only plane 2.
    std::vector<unsigned char> m(2 * 4, 0);
    m[0]         = 9;
    m[4 + 2]     = 9;
    const auto p = analyze_char(m.data(), 2, 1, 2 * 4, 4);
    REQUIRE(p.quantity == Approx(0.5));
    REQUIRE(p.x == Approx(0.0));
}

SCENARIO("tap.jit.sum follows the row stride of padded matrices") {
    // 3 x 2, one plane, rows padded to 16 bytes; the padding must not count.
    std::vector<unsigned char> m(16 * 2, 7);
    for (long y = 0; y < 2; ++y) {
        for (long x = 0; x < 3; ++x) {
            m[(y * 16) + x] = 0;
        }
    }
    m[16 + 1]    = 1;
    const auto p = analyze_char(m.data(), 3, 2, 16, 1);
    REQUIRE(p.quantity == Approx(1.0 / 6.0));
    REQUIRE(p.x == Approx(1.0 / 3.0));
    REQUIRE(p.y == Approx(1.0 / 2.0));
}

SCENARIO("tap.jit.sum matches the original loop on random frames") {
    std::mt19937                       rng(1999);
    std::uniform_int_distribution<int> byte(0, 3); // many zeros, like a thresholded frame difference
    for (const long planes : {1L, 4L}) {
        const long                 width  = 8;
        const long                 height = 6;
        std::vector<unsigned char> m(static_cast<size_t>(width * height * planes));
        for (auto& v : m) {
            v = static_cast<unsigned char>(byte(rng));
        }
        const auto want = original(m, width, height, planes);
        const auto got  = analyze_char(m.data(), width, height, width * planes, planes);
        REQUIRE(got.quantity == Approx(want.quantity));
        REQUIRE(got.x == Approx(want.x));
        REQUIRE(got.y == Approx(want.y));
    }
}
