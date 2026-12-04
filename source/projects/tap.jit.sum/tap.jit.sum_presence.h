/// @file
/// @brief      tap.jit.sum's original char-matrix analysis: how much of the matrix is "on", and where.
/// @details    Plain C++ (no Max / Jitter dependency) so it can be unit-tested without a Jitter mock.
///             Faithful to the original object's default mode for char matrices
///             (`source/tap.jit.sum/tap.jit.sum.cpp`, parent of b62bba8; the same in
///             `implementations/MaxMSP/tap.jit.sum`, 2013): a cell counts when its first plane is
///             non-zero (the original tested plane 0 once per plane and divided by the plane count, which
///             reduces to exactly this). It outputs
///               - quantity: share of counted cells, 0..1;
///               - location: mean column / width and mean row / height of the counted cells (0 0 when
///                 none is counted), as the original computed them.
/// @author     Timothy Place
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2002-2026 Timothy Place.

#pragma once

namespace jit_sum_detail {

    struct presence {
        double quantity{0.0};
        double x{0.0};
        double y{0.0};
    };

    /// Analyze a char matrix of width × height cells. `row_stride` and `cell_stride` are Jitter's
    /// dimstride[1] and dimstride[0] in bytes; plane 0 of a cell is its first byte.
    inline presence analyze_char(const unsigned char* data, long width, long height, long row_stride,
                                 long cell_stride) {
        presence result;
        if (data == nullptr || width < 1 || height < 1) {
            return result;
        }

        double count   = 0.0;
        double row_sum = 0.0;
        double col_sum = 0.0;
        for (long y = 0; y < height; ++y) {
            const unsigned char* row = data + (y * row_stride);
            for (long x = 0; x < width; ++x) {
                if (row[x * cell_stride] != 0) {
                    count += 1.0;
                    row_sum += static_cast<double>(y);
                    col_sum += static_cast<double>(x);
                }
            }
        }

        result.quantity = count / (static_cast<double>(width) * static_cast<double>(height));
        if (count != 0.0) {
            result.x = (col_sum / count) / static_cast<double>(width);
            result.y = (row_sum / count) / static_cast<double>(height);
        }
        return result;
    }

} // namespace jit_sum_detail
