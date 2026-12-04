/// @file
/// @brief      tap.jit.sum — how much of a Jitter matrix is "on", and where.
/// @details    Receives a `jit_matrix` message and reads the named matrix through the Jitter API
///             (`c74::max`), since this is a matrix→value reduction rather than a matrix→matrix
///             operator. For char matrices (what the object is documented for) it outputs, like the
///             original's default mode, `quantity <0..1>` (share of non-zero cells) and then
///             `location <x> <y>` (their mean position, 0..1); see tap.jit.sum_presence.h.
///             `tap.jit.motion2` and the help patcher route these with `route quantity location`.
///             Other cell types (which the original only iterated cell by cell) output the plain sum
///             of all cell values across all planes, as the 2026 port did for every type.
/// @author     Timothy Place
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2002-2026 Timothy Place.

#include "c74_min.h"
#include "tap.jit.sum_presence.h"

using namespace c74::min;
namespace mx = c74::max;

class jit_sum : public object<jit_sum> {
  public:
    MIN_DESCRIPTION{"Analyze a Jitter matrix. For char data, outputs the share of non-zero cells "
                    "(quantity) and their mean position (location); for other types, the sum of all "
                    "cell values."};
    MIN_TAGS{"jitter"};
    MIN_AUTHOR{"Timothy Place"};
    MIN_RELATED{"jit.3m, jit.findbounds, jit.iter"};

    inlet<>  m_in{this, "(matrix) jit_matrix to analyze"};
    outlet<> m_out{this, "(quantity/location) char analysis, (int/float) sum for other types"};
    outlet<> m_dump{this, "(anything) dumpout"};

    message<> jit_matrix{
        this, "jit_matrix", "Analyze the named matrix and output the result.",
        MIN_FUNCTION{
            if (args.empty()) {
                return {};
            }

            auto* matrix = mx::jit_object_findregistered(args[0]);
            if (!matrix || !mx::jit_object_method(matrix, mx::gensym("class_jit_matrix"))) {
                return {};
            }

            const long savelock =
                reinterpret_cast<long>(mx::jit_object_method(matrix, mx::gensym("lock"), reinterpret_cast<void*>(1)));

            mx::t_jit_matrix_info info{};
            mx::jit_object_method(matrix, mx::gensym("getinfo"), &info);
            char* data = nullptr;
            mx::jit_object_method(matrix, mx::gensym("getdata"), &data);

            if (data && info.type == mx::gensym("char")) {
                const long height   = (info.dimcount > 1) ? info.dim[1] : 1;
                const auto presence = jit_sum_detail::analyze_char(reinterpret_cast<unsigned char*>(data), info.dim[0],
                                                                   height, info.dimstride[1], info.dimstride[0]);
                m_out.send("quantity", presence.quantity);
                m_out.send("location", presence.x, presence.y);
            }
            else if (data) {
                const double sum     = sum_matrix(info, data);
                const bool   integer = (info.type == mx::gensym("long"));
                if (integer) {
                    m_out.send(static_cast<int>(sum));
                }
                else {
                    m_out.send(sum);
                }
            }

            mx::jit_object_method(matrix, mx::gensym("lock"), reinterpret_cast<void*>(savelock));
            m_dump.send("done");
            return {};
        }};

  private:
    static double sum_matrix(const mx::t_jit_matrix_info& info, char* data) {
        const long width   = info.dim[0];
        const long height  = (info.dimcount > 1) ? info.dim[1] : 1;
        const long planes  = info.planecount;
        const long rstride = info.dimstride[1];
        const long cstride = info.dimstride[0];

        double sum = 0.0;
        for (long y = 0; y < height; ++y) {
            char* row = data + y * rstride;
            for (long x = 0; x < width; ++x) {
                char* cell = row + x * cstride;
                for (long p = 0; p < planes; ++p) {
                    if (info.type == mx::gensym("char")) {
                        sum += reinterpret_cast<unsigned char*>(cell)[p];
                    }
                    else if (info.type == mx::gensym("long")) {
                        sum += reinterpret_cast<mx::t_int32*>(cell)[p];
                    }
                    else if (info.type == mx::gensym("float32")) {
                        sum += reinterpret_cast<float*>(cell)[p];
                    }
                    else if (info.type == mx::gensym("float64")) {
                        sum += reinterpret_cast<double*>(cell)[p];
                    }
                }
            }
        }
        return sum;
    }
};

MIN_EXTERNAL(jit_sum);
