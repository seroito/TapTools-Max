/// @file
/// @brief      tap.decibels~ — convert between amplitude, decibels, fader millimeters and MIDI.
/// @details    Restored 2026 from the last source in this repository's history
///             (`source/tap.decibels~/tap.decibels~.cpp`, parent of commit f29e81d, Nov 2014), where
///             it was retired because atodb~/dbtoa~ cover most of it. Old patchers still use it, so it
///             is back with the same interface: one signal/float inlet, a signal outlet, a float
///             outlet (for float or int input) and dumpout, and the mode attribute. As in the
///             original, mode also accepts the TapTools 1.x mode numbers (0-7), and the first
///             argument may be such a number.
///
///             The formulas are the ttblue tt_audio_base helpers the original called (same
///             history), kept exactly, including the -inf of amp2db at 0 and the 0 it returns for a
///             negative amplitude. The fader scale (mm) is the old Mackie-style 100 mm fader:
///             0 mm = -200 dB, 100 mm = +10 dB. xmidi: 127 = unity gain, 0.6 dB per step.
///
///             Self-contained in this wrapper (no kernel header): a few lines of unit conversion,
///             restored for old patchers in this fork only.
/// @author     Timothy Place
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2001-2026 Timothy Place.

#include <array>
#include <cmath>

#include "c74_min.h"

using namespace c74::min;

namespace decibels_detail {

    inline double amplitude_to_decibels(double value) {
        if (value >= 0) {
            return 20. * std::log10(value);
        }
        return 0;
    }

    inline double decibels_to_amplitude(double value) {
        return std::pow(10., value / 20.);
    }

    inline double decibels_to_millimeters(double value) {
        if (value >= 10.) {
            value = 0.;
        }
        else if (value > -10.) {
            value = -12. / 5. * (value - 10.);
        }
        else if (value > -40.) {
            value = 48. - (12. / 10. * (value + 10.));
        }
        else if (value > -60.) {
            value = 84. - (12. / 20. * (value + 40.));
        }
        else if (value > -200.) {
            value = 96. - (1. / 35. * (value + 60.));
        }
        else {
            value = 100.;
        }
        return 100. - value;
    }

    inline double millimeters_to_decibels(double value) {
        if (value <= 0.) {
            return -200.0;
        }
        if (value < 4.0) {
            return -60. - (35. * (-(value - 100) - 96.));
        }
        if (value < 16.) {
            return -40. - (20. / 12. * (-(value - 100) - 84.));
        }
        if (value < 52.) {
            return -10. - (10. / 12. * (-(value - 100) - 48.));
        }
        if (value < 100.) {
            return 10.0 - (5.0 / 12.0 * -(value - 100));
        }
        return 10.0;
    }

    inline double xmidi_to_decibels(double value) {
        return (value - 127) * 0.6;
    }

    inline double decibels_to_xmidi(double value) {
        return (value * 1.66666667) + 127;
    }

    // The modes, in the order of the TapTools 1.x mode numbers.
    constexpr std::array<const char*, 8> k_mode_names{"amp2db", "db2amp", "mm2db",   "db2mm",
                                                      "mm2amp", "amp2mm", "db2midi", "midi2db"};

    inline double convert(int mode, double value) {
        switch (mode) {
        case 1:
            return decibels_to_amplitude(value);
        case 2:
            return millimeters_to_decibels(value);
        case 3:
            return decibels_to_millimeters(value);
        case 4:
            return decibels_to_amplitude(millimeters_to_decibels(value));
        case 5:
            return decibels_to_millimeters(amplitude_to_decibels(value));
        case 6:
            return decibels_to_xmidi(value);
        case 7:
            return xmidi_to_decibels(value);
        case 0:
        default:
            return amplitude_to_decibels(value);
        }
    }

    inline int mode_number(const std::string& name) {
        for (auto i = 0u; i < k_mode_names.size(); ++i) {
            if (name == k_mode_names[i]) {
                return static_cast<int>(i);
            }
        }
        return -1;
    }

} // namespace decibels_detail

class decibels : public object<decibels>, public sample_operator<1, 1> {
  private:
    // Declared first: the mode setter below writes it while the attribute is constructed.
    int m_mode_number{0};

    // A mode number (bwc) becomes its name; the cached number follows the name.
    atoms mode_from(const atoms& args) {
        if (args.empty()) {
            return args;
        }
        symbol name = symbol(decibels_detail::k_mode_names[0]);
        if (args[0].type() == message_type::int_argument || args[0].type() == message_type::float_argument) {
            const int n = static_cast<int>(args[0]);
            if (n >= 0 && n < static_cast<int>(decibels_detail::k_mode_names.size())) {
                name = symbol(decibels_detail::k_mode_names[static_cast<std::size_t>(n)]);
            }
        }
        else {
            name = static_cast<symbol>(args[0]);
        }
        const int n = decibels_detail::mode_number(std::string(name.c_str()));
        if (n < 0) {
            cerr << "invalid mode specified" << endl;
            return {symbol(decibels_detail::k_mode_names[static_cast<std::size_t>(m_mode_number)])};
        }
        m_mode_number = n;
        return {name};
    }

  public:
    MIN_DESCRIPTION{"Convert between amplitude, decibels, fader millimeters and extended MIDI units, at "
                    "signal rate or for single numbers."};
    MIN_TAGS{"math, audio"};
    MIN_AUTHOR{"Timothy Place"};
    MIN_RELATED{"atodb~, dbtoa~, atodb, dbtoa"};

    inlet<>  m_in{this, "(signal/float) input value to convert"};
    outlet<> m_out_sig{this, "(signal) Output", "signal"};
    outlet<> m_out_float{this, "(float) Output (for float or int input)"};
    outlet<> m_dump{this, "dumpout"};

    attribute<symbol> mode{
        this,
        "mode",
        "amp2db",
        range{"amp2db", "db2amp", "mm2db", "db2mm", "mm2amp", "amp2mm", "db2midi", "midi2db"},
        description{"The conversion. The TapTools 1.x mode numbers 0-7 (in this order) are accepted too."},
        setter{MIN_FUNCTION{ return mode_from(args); }}};

    argument<atom> mode_arg{this, "mode", "Initial mode: a TapTools 1.x mode number (0-7) or a mode name.",
                            MIN_ARGUMENT_FUNCTION{ mode = mode_from(atoms{arg}); }};

    // Threadsafe "yes": as in the original a message is answered at once, also one from the scheduler (Overdrive).
    // Min would put it off, and lose messages when more than three wait.
    message<threadsafe::yes> number{
        this, "number", "Convert a single value and output it as a float.",
        MIN_FUNCTION{
            m_out_float.send(decibels_detail::convert(m_mode_number, static_cast<double>(args[0])));
            return {};
        }};

    sample operator()(sample x) { return decibels_detail::convert(m_mode_number, x); }
};

MIN_EXTERNAL(decibels);
