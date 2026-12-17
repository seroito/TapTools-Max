/// @file
/// @brief      tap.colorspace — convert colors between color spaces.
/// @details    Restored 2026 from the last source in this repository's history
///             (`source/tap.colorspace/tap.colorspace.cpp`, parent of commit 1d12788, Nov 2014),
///             where the object had been retired in favour of Jamoma's j.unit. Jamoma is dormant
///             now, and old patchers (Max 4.5 / TapTools 2 onwards) still use tap.colorspace, so it
///             is back with the same interface: three inlets, three int outlets plus dumpout, and the
///             attributes mode, outputtype and autopack.
///
///             The conversion routines are kept as they were (integer in, integer out, truncation
///             by casting), including the quirks of the original, so that old patchers behave the
///             same. Two exceptions, where the original code could not work on any current machine:
///             - hsv2rgb indexed its six-entry table with the hue in degrees (0-359, as rgb2hsv
///               outputs it) and read far outside the table for every hue from 11 on
///               (undefined behaviour). It now takes the sector as hue / 60, as the routine it was
///               taken from (Rafael Santos' toolkit, hue in sixths) intended.
///             - the cube root used a hand-made cbrt() whose constants were 16-bit words read as
///               a double; that gives wrong constants with 32-bit ints. std::cbrt() is used instead.
///             Kept although odd: rgb2lab reads the red component for all three inputs.
///
///             Self-contained in this wrapper (no kernel header): color conversion is plain integer
///             logic, not DSP, and the restored legacy objects stay in this fork only.
/// @author     Timothy Place
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2002-2026 Timothy Place.
//
// Conversion routines from Luke Dubois' Percolate/Nato 242.colorspace (2001), most of them taken
// from Rafael Santos' color image processing toolkit (Copyright (C) 1996, Rafael Santos, Ejima Lab,
// Kyushu Institute of Technology). Ported to Jamoma by T. Lossius (2006).

#include <array>
#include <cmath>

#include "c74_min.h"

using namespace c74::min;

namespace colorspace_detail {

    using triple = std::array<int, 3>;
    using matrix = std::array<double, 9>;

    // Tristimulus product used for the matrix conversions.
    inline std::array<double, 3> product(const matrix& m, const std::array<double, 3>& in) {
        std::array<double, 3> out{};
        for (int f = 0; f < 3; ++f) {
            out[f] = in[0] * m[(f * 3) + 0] + in[1] * m[(f * 3) + 1] + in[2] * m[(f * 3) + 2];
        }
        return out;
    }

    inline triple to_int(const std::array<double, 3>& v) {
        return {static_cast<int>(v[0]), static_cast<int>(v[1]), static_cast<int>(v[2])};
    }

    inline triple to_int_255(const std::array<double, 3>& v) {
        return {static_cast<int>(v[0] * 255.), static_cast<int>(v[1] * 255.), static_cast<int>(v[2] * 255.)};
    }

    // Matrices, as in the original (sources noted there: Jain 71, Pratt 66/67/73).
    constexpr matrix k_rgb_xyz{0.60700, 0.17400, 0.20100, 0.29900, 0.58700, 0.11400, 0.00000, 0.06600, 1.11700};
    constexpr matrix k_xyz_rgb{1.91036, -0.53375, -0.28929, -0.98438, 1.99838, -0.02682, 0.05816, -0.11808, 0.89684};
    constexpr matrix k_rgb_uvw{0.40500, 0.11600, 0.13300, 0.29900, 0.58700, 0.11400, 0.14500, 0.82700, 0.62700};
    constexpr matrix k_uvw_rgb{2.43104, 0.33085, -0.57583, -1.51794, 2.08365, -0.05686, 1.43993, -2.82480, 1.80306};
    constexpr matrix k_xyz_cone{0.00000, 1.00000, 0.00000, -0.46000, 1.35900, 0.10100, 0.00000, 0.00000, 1.00000};
    constexpr matrix k_cone_xyz{2.95435, -2.17391, 0.21957, 1.00000, 0.00000, 0.00000, 0.00000, 0.00000, 1.00000};
    constexpr matrix k_rgb_yiq{0.29900, 0.58700, 0.11400, 0.59600, -0.27400, -0.32200, 0.21100, -0.52300, 0.31200};
    constexpr matrix k_yiq_rgb{1.00000, 0.95617, 0.62143, 1.00000, -0.27269, -0.64681, 1.00000, -1.10374, 1.70062};
    constexpr matrix k_rgb_cie{1.16675, -0.14580, -0.15136, 0.11377, 0.75243, 0.15874, -0.00165, 0.05918, 1.12839};
    constexpr matrix k_cie_rgb{0.84200, 0.15600, 0.09100, -0.12900, 1.32000, -0.20300, 0.00800, -0.06900, 0.89700};
    constexpr matrix k_rgb_smpte{1.60900, -0.44700, -0.10400, -0.05800, 0.97700, 0.05100, -0.02500, -0.03700, 1.16200};
    constexpr matrix k_smpte_rgb{0.63268, 0.29113, 0.04385, 0.03679, 1.03877, -0.04230, 0.01478, 0.03934, 0.86018};

    inline std::array<double, 3> as_double(const triple& v) {
        return {static_cast<double>(v[0]), static_cast<double>(v[1]), static_cast<double>(v[2])};
    }

    inline std::array<double, 3> as_unit(const triple& v) {
        return {v[0] / 255., v[1] / 255., v[2] / 255.};
    }

    inline triple matrix_convert(const matrix& m, const triple& v) {
        return to_int(product(m, as_double(v)));
    }

    inline triple rgb2cmy(const triple& v) {
        return {255 - v[0], 255 - v[1], 255 - v[2]};
    }

    // Hue 0-359, saturation and value 0-100.
    inline triple rgb2hsv(const triple& v) {
        const double r  = v[0] / 255.0;
        const double g  = v[1] / 255.0;
        const double b  = v[2] / 255.0;
        const double mx = std::max({r, g, b});
        const double mn = std::min({r, g, b});
        const double s  = (mx != 0) ? (mx - mn) / mx : 0.;
        if (s == 0) {
            return {0, 0, static_cast<int>(mx * 100)};
        }
        const double r1 = (mx - r) / (mx - mn);
        const double g1 = (mx - g) / (mx - mn);
        const double b1 = (mx - b) / (mx - mn);
        double       h  = 0.;
        if (r == mx) {
            h = (g == mn) ? 5. + b1 : 1. - g1;
        }
        else if (g == mx) {
            h = (b == mn) ? r1 + 1. : 3. - b1;
        }
        else {
            h = (r == mn) ? 3. + g1 : 5. - r1;
        }
        h = h * 60.;
        if (h >= 360.) {
            h = h - 360.;
        }
        return {static_cast<int>(h), static_cast<int>(s * 100.), static_cast<int>(mx * 100.)};
    }

    // See the file comment: sector = hue / 60, as the Santos routine intended (hue in sixths); the
    // original used the hue in degrees as the table index and read outside its table.
    inline triple hsv2rgb(const triple& v) {
        const double s  = v[1] / 100.0;
        const double vv = v[2] / 100.0;
        double       h1 = std::fmod(static_cast<double>(v[0]), 360.) / 60.;
        if (h1 < 0) {
            h1 += 6.;
        }
        const double q = std::floor(h1);
        const double f = h1 - q;
        const double p = vv * (1 - s);
        const double t = vv * (1 - (s * f));       // falling
        const double u = vv * (1 - (s * (1 - f))); // rising
        double       r = vv;
        double       g = u;
        double       b = p;
        switch (static_cast<int>(q)) {
        case 0:
            r = vv;
            g = u;
            b = p;
            break;
        case 1:
            r = t;
            g = vv;
            b = p;
            break;
        case 2:
            r = p;
            g = vv;
            b = u;
            break;
        case 3:
            r = p;
            g = t;
            b = vv;
            break;
        case 4:
            r = u;
            g = p;
            b = vv;
            break;
        default:
            r = vv;
            g = p;
            b = t;
            break;
        }
        return {static_cast<int>(r * 255.), static_cast<int>(g * 255.), static_cast<int>(b * 255.)};
    }

    inline triple rgb2cone(const triple& v) {
        const auto xyz  = product(k_rgb_xyz, as_unit(v));
        const auto cone = product(k_xyz_cone, xyz);
        // The original passed `output` (the XYZ values) to the output scaling, not the cone values.
        (void)cone;
        return to_int_255(xyz);
    }

    inline triple cone2rgb(const triple& v) {
        const auto xyz = product(k_cone_xyz, as_unit(v));
        const auto rgb = product(k_xyz_rgb, xyz);
        // As in the original: the result scaled is the intermediate (XYZ) vector.
        (void)rgb;
        return to_int_255(xyz);
    }

    inline triple rgb2lab(const triple& v) {
        constexpr double x0 = 0.982;
        constexpr double y0 = 1.000;
        constexpr double z0 = 1.183;
        // As in the original: the red component is used for all three inputs.
        const auto   xyz = product(k_rgb_xyz, {v[0] / 255., v[0] / 255., v[0] / 255.});
        const double ls  = (25 * std::cbrt(100 * xyz[1] / y0)) - 16.;
        const double x3  = std::cbrt(xyz[0] / x0);
        const double y3  = std::cbrt(xyz[1] / y0);
        const double z3  = std::cbrt(xyz[2] / z0);
        const double as  = 500 * (x3 - y3);
        const double bs  = 200 * (y3 - z3);
        return {static_cast<int>(((ls + 16.) / 116.04) * 255.), static_cast<int>(((as + 137.82) / 234.) * 255.),
                static_cast<int>(((bs + 99.23) / 232.97) * 255.)};
    }

    inline triple lab2rgb(const triple& v) {
        constexpr double x0    = 0.982;
        constexpr double y0    = 1.000;
        constexpr double z0    = 1.183;
        const double     l     = ((v[0] / 255.) * 116.04) - 16.;
        const double     a     = ((v[1] / 255.) * 234.) - 137.82;
        const double     b     = ((v[2] / 255.) * 232.97) - 99.23;
        const double     ltemp = (l + 16.) / 25.;
        const double     xtemp = x0 * std::pow((a / 500.) + (std::cbrt(0.01) * ltemp), 3.);
        const double     ytemp = y0 * std::pow(ltemp, 3.) / 100.;
        const double     ztemp = z0 * std::pow((std::cbrt(0.01) * ltemp) - (b / 200.), 3.);
        return to_int_255(product(k_xyz_rgb, {xtemp, ytemp, ztemp}));
    }

    inline double hls_value(double n1, double n2, double hue) {
        if (hue > 360.0) {
            hue -= 360.;
        }
        if (hue < 0.0) {
            hue += 360.;
        }
        if (hue < 60.) {
            return n1 + ((n2 - n1) * hue / 60.);
        }
        if (hue < 180.) {
            return n2;
        }
        if (hue < 240.) {
            return n1 + ((n2 - n1) * (240 - hue) / 60.);
        }
        return n1;
    }

    // Hue 0-359, then saturation and lightness 0-100 (order of the result: h, s, l).
    inline std::array<double, 3> hsl_parts(const triple& v) {
        const double r  = v[0] / 255.0;
        const double g  = v[1] / 255.0;
        const double b  = v[2] / 255.0;
        const double mx = std::max({r, g, b});
        const double mn = std::min({r, g, b});
        const double l  = (mx + mn) / 2.0;
        double       s  = 0.;
        double       h  = 0.;
        if (mx != mn) {
            const double delta = mx - mn;
            s                  = (l < 0.5) ? delta / (mx + mn) : delta / (2.0 - mx - mn);
            if (r == mx) {
                h = (g - b) / delta;
            }
            else if (g == mx) {
                h = 2.0 + ((b - r) / delta);
            }
            else {
                h = 4.0 + ((r - g) / delta);
            }
        }
        h *= 60.;
        if (h < 0) {
            h += 360.;
        }
        return {h, s * 100., l * 100.};
    }

    inline triple rgb2hsl(const triple& v) {
        const auto p = hsl_parts(v);
        return {static_cast<int>(p[0]), static_cast<int>(p[1]), static_cast<int>(p[2])};
    }

    inline triple rgb2hls(const triple& v) {
        const auto p = hsl_parts(v);
        return {static_cast<int>(p[0]), static_cast<int>(p[2]), static_cast<int>(p[1])};
    }

    inline triple hsl_to_rgb(int h, int s, int l) {
        const double hue        = static_cast<float>(h);
        const double saturation = static_cast<float>(s) / 100.0;
        const double lightness  = static_cast<float>(l) / 100.0;
        const double m2 =
            (lightness <= 0.5) ? lightness * (1.0 + saturation) : lightness + saturation - (lightness * saturation);
        const double m1 = (2.0 * lightness) - m2;
        double       tr = lightness;
        double       tg = lightness;
        double       tb = lightness;
        if (saturation != 0.0) {
            tr = hls_value(m1, m2, hue + 120.);
            tg = hls_value(m1, m2, hue);
            tb = hls_value(m1, m2, hue - 120.);
        }
        return {static_cast<int>(tr * 255.), static_cast<int>(tg * 255.), static_cast<int>(tb * 255.)};
    }

    inline triple hsl2rgb(const triple& v) {
        return hsl_to_rgb(v[0], v[1], v[2]);
    }

    inline triple hls2rgb(const triple& v) {
        return hsl_to_rgb(v[0], v[2], v[1]);
    }

    using conversion = triple (*)(const triple&);

    struct mode_entry {
        const char* name;
        conversion  function;
    };

    // clang-format off
constexpr std::array<mode_entry, 22> k_modes{{
    {"rgb2hsl", rgb2hsl},
    {"hsl2rgb", hsl2rgb},
    {"rgb2cmy", rgb2cmy},
    {"cmy2rgb", rgb2cmy}, // the same operation both ways
    {"rgb2hsv", rgb2hsv},
    {"hsv2rgb", hsv2rgb},
    {"rgb2xyz", [](const triple& v) { return matrix_convert(k_rgb_xyz, v); }},
    {"xyz2rgb", [](const triple& v) { return matrix_convert(k_xyz_rgb, v); }},
    {"rgb2uvw", [](const triple& v) { return matrix_convert(k_rgb_uvw, v); }},
    {"uvw2rgb", [](const triple& v) { return matrix_convert(k_uvw_rgb, v); }},
    {"rgb2retinalcone", rgb2cone},
    {"retinalcone2rgb", cone2rgb},
    {"rgb2lab", rgb2lab},
    {"lab2rgb", lab2rgb},
    {"rgb2yiq", [](const triple& v) { return matrix_convert(k_rgb_yiq, v); }},
    {"yiq2rgb", [](const triple& v) { return matrix_convert(k_yiq_rgb, v); }},
    {"rgb2hls", rgb2hls},
    {"hls2rgb", hls2rgb},
    {"rgb2rgbcie", [](const triple& v) { return matrix_convert(k_rgb_cie, v); }},
    {"rgbcie2rgb", [](const triple& v) { return matrix_convert(k_cie_rgb, v); }},
    {"rgb2rgbsmpte", [](const triple& v) { return matrix_convert(k_rgb_smpte, v); }},
    {"rgbsmpte2rgb", [](const triple& v) { return matrix_convert(k_smpte_rgb, v); }},
}};
    // clang-format on

    inline triple convert(const std::string& mode, const triple& v) {
        for (const auto& entry : k_modes) {
            if (mode == entry.name) {
                return entry.function(v);
            }
        }
        return v; // no_transform
    }

} // namespace colorspace_detail

class colorspace : public object<colorspace> {
  public:
    MIN_DESCRIPTION{"Convert colors between color spaces (RGB, HSL, HSV, HLS, CMY, XYZ, UVW, L*a*b*, YIQ, "
                    "retinal cone, CIE and SMPTE RGB). Integer values in, integer values out."};
    MIN_TAGS{"utilities, video"};
    MIN_AUTHOR{"Timothy Place"};
    MIN_RELATED{"swatch, jit.colorspace, jit.rgb2hsl, jit.hsl2rgb"};

    inlet<>  m_in1{this, "(int/list/bang) first value, or all three as a list; bang outputs"};
    inlet<>  m_in2{this, "(int) second value"};
    inlet<>  m_in3{this, "(int) third value"};
    outlet<> m_out1{this, "(int/list) first converted value, or all three (outputtype packed)"};
    outlet<> m_out2{this, "(int) second converted value"};
    outlet<> m_out3{this, "(int) third converted value"};
    outlet<> m_dump{this, "dumpout"};

    attribute<symbol> mode{this, "mode", "rgb2hsl",
                           range{"no_transform",    "rgb2cmy", "cmy2rgb",    "rgb2hsv",    "hsv2rgb",
                                 "rgb2xyz",         "xyz2rgb", "rgb2uvw",    "uvw2rgb",    "rgb2retinalcone",
                                 "retinalcone2rgb", "rgb2lab", "lab2rgb",    "rgb2yiq",    "yiq2rgb",
                                 "rgb2hls",         "hls2rgb", "rgb2rgbcie", "rgbcie2rgb", "rgb2rgbsmpte",
                                 "rgbsmpte2rgb",    "rgb2hsl", "hsl2rgb"},
                           description{"The conversion to perform."}};

    attribute<symbol> outputtype{this, "outputtype", "split", range{"split", "packed"},
                                 description{"split: three ints from three outlets (right to left); packed: one "
                                             "list from the left outlet."}};

    attribute<bool> autopack{this, "autopack", true,
                             description{"When on, a value in any inlet converts and outputs. When off, only "
                                         "bang (or a list) outputs."}};

    // Threadsafe "yes": as in the original a message is answered at once, also one from the scheduler (Overdrive).
    // Min would put it off, and lose messages when more than three wait.
    message<threadsafe::yes> bang_msg{this, "bang", "Convert the stored values and output the result.",
                                      MIN_FUNCTION{
                                          output();
                                          return {};
                                      }};

    message<threadsafe::yes> int_msg{this, "int", "Set the value of this inlet.",
                                     MIN_FUNCTION{
                                         set_value(inlet, static_cast<int>(args[0]));
                                         return {};
                                     }};

    message<threadsafe::yes> float_msg{this, "float", "Set the value of this inlet (truncated to an int).",
                                       MIN_FUNCTION{
                                           set_value(inlet, static_cast<int>(static_cast<double>(args[0])));
                                           return {};
                                       }};

    message<threadsafe::yes> list_msg{this, "list", "Set all three values (any inlet) and output.",
                                      MIN_FUNCTION{
                                          for (auto i = 0u; i < args.size() && i < 3; ++i) {
                                              m_values[i] = static_cast<int>(static_cast<double>(args[i]));
                                          }
                                          if (autopack) {
                                              output();
                                          }
                                          return {};
                                      }};

    // Values at creation, as in the original.
    colorspace_detail::triple m_values{1, 1, 1};

  private:
    void set_value(int inlet_index, int value) {
        if (inlet_index >= 0 && inlet_index < 3) {
            m_values[static_cast<std::size_t>(inlet_index)] = value;
        }
        if (autopack) {
            output();
        }
    }

    void output() {
        const symbol m      = mode;
        const auto   result = colorspace_detail::convert(std::string(m.c_str()), m_values);
        const symbol type   = outputtype;
        if (std::string(type.c_str()) == "packed") {
            m_out1.send(atoms{result[0], result[1], result[2]});
        }
        else {
            m_out3.send(result[2]);
            m_out2.send(result[1]);
            m_out1.send(result[0]);
        }
    }
};

MIN_EXTERNAL(colorspace);
