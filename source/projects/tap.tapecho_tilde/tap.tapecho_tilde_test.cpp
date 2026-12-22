/// @file
/// @brief      Unit tests for tap.tapecho~ (the multi-head tape echo).
/// @details    Wrapper-level pins only — the kernel's own suite (taptools tests/tapecho_test.cpp)
///             carries the DSP promises, including the bitwise null test against delay.h. Here:
///             documented defaults, the attribute clamps forwarding into the kernel (in
///             particular that regen is allowed *past* unity, unlike tap.discreet~), the head
///             layout reaching the tape through the wrapper, and clear as the eject button. The
///             kernel slews over 20 ms by default, so scenarios zero the smooth attribute first.
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2026 Timothy Place.

#include <cmath>
#include <vector>

#include "c74_min_unittest.h"    // required unit-test header (defines main via Catch)
#include "tap.tapecho_tilde.cpp" // include the object source so we can instantiate it

namespace {

    constexpr double k_mock_sr = 44100.0; // the mock kernel's sys_getsr()

    long samples_for_ms(double ms) {
        return static_cast<long>(ms * 0.001 * k_mock_sr);
    }

} // namespace

SCENARIO("tap.tapecho~ instantiates with the documented defaults") {
    ext_main(nullptr);

    GIVEN("a default instance") {
        test_wrapper<tapecho> an_instance;
        tapecho&              my_object = an_instance;

        THEN("a 4 s tape, a 375 ms motor, four heads, and the stock wear and transport") {
            REQUIRE(static_cast<double>(my_object.maxspan) == 4.0);
            REQUIRE(static_cast<double>(my_object.span) == 375.0);
            REQUIRE(static_cast<int>(my_object.heads) == 4);
            REQUIRE(static_cast<double>(my_object.regen) == 0.2);
            REQUIRE(static_cast<double>(my_object.darken) == 4000.0);
            REQUIRE(static_cast<double>(my_object.drive) == 0.5);
            REQUIRE(static_cast<double>(my_object.input) == 1.0);
            REQUIRE(static_cast<double>(my_object.mix) == 35.0);
        }
        THEN("the default head layout is four evenly spaced ratios") {
            const std::vector<number>& r = my_object.ratios;
            REQUIRE(r.size() == 4);
            REQUIRE(r[0] == 0.25);
            REQUIRE(r[1] == 0.5);
            REQUIRE(r[2] == 0.75);
            REQUIRE(r[3] == 1.0);
        }
    }
}

// The wrapper-visible half of the kernel's design statement: unlike tap.discreet~, which clamps
// regen at exactly 1.0, this object accepts values past unity — that is the self-oscillating
// regime, and the drive saturator is what makes it legal.
SCENARIO("tap.tapecho~ accepts regeneration past unity, unlike tap.discreet~") {
    ext_main(nullptr);

    GIVEN("a default instance") {
        test_wrapper<tapecho> an_instance;
        tapecho&              my_object = an_instance;

        THEN("1.4 is kept, not clamped to 1") {
            my_object.regen = 1.4;
            REQUIRE(static_cast<double>(my_object.regen) == 1.4);
        }
        THEN("the ceiling is the kernel's driven maximum") {
            my_object.regen = 9.0;
            REQUIRE(static_cast<double>(my_object.regen) == 1.5);
        }
        THEN("a negative regen floors at 0") {
            my_object.regen = -0.3;
            REQUIRE(static_cast<double>(my_object.regen) == 0.0);
        }
    }
}

SCENARIO("tap.tapecho~ clamps the head count to the four slots") {
    ext_main(nullptr);

    GIVEN("a default instance") {
        test_wrapper<tapecho> an_instance;
        tapecho&              my_object = an_instance;

        THEN("more heads than slots reports back as four") {
            my_object.heads = 9;
            REQUIRE(static_cast<int>(my_object.heads) == 4);
        }
        THEN("none is a legal count") {
            my_object.heads = 0;
            REQUIRE(static_cast<int>(my_object.heads) == 0);
        }
    }
}

SCENARIO("tap.tapecho~ puts a head's return where its ratio says, through the wrapper") {
    ext_main(nullptr);

    GIVEN("one head at half a 200 ms span, wet-only, transport parked") {
        test_wrapper<tapecho> an_instance;
        tapecho&              my_object = an_instance;
        my_object.smooth                = 0.0;
        my_object.wow                   = atoms{0.0, 0.0};
        my_object.flutter               = atoms{0.0, 0.0};
        my_object.regen                 = 0.0;
        my_object.heads                 = 1;
        my_object.ratios                = atoms{0.5};
        my_object.pans                  = atoms{-1.0}; // hard left: the return lands on one bus only
        my_object.span                  = 200.0;
        my_object.mix                   = 100.0;

        WHEN("an impulse is processed") {
            const long          at = samples_for_ms(100.0); // 0.5 of a 200 ms span
            std::vector<double> left(static_cast<size_t>(at) + 8, 0.0);
            std::vector<double> right(static_cast<size_t>(at) + 8, 0.0);
            for (size_t i = 0; i < left.size(); ++i) {
                const auto y = my_object(i == 0 ? 1.0 : 0.0);
                left[i]      = y[0];
                right[i]     = y[1];
            }

            THEN("the return is the recorded impulse itself, bit for bit, at 100 ms") {
                REQUIRE(left[static_cast<size_t>(at)] == 1.0);
            }
            THEN("and the far bus is bitwise silent throughout") {
                bool silent = true;
                for (double v : right) {
                    silent = silent && (v == 0.0);
                }
                REQUIRE(silent);
            }
        }
    }
}

SCENARIO("tap.tapecho~ mix 0 is bitwise dry on both outlets") {
    ext_main(nullptr);

    GIVEN("mix 0 with the echo otherwise live") {
        test_wrapper<tapecho> an_instance;
        tapecho&              my_object = an_instance;
        my_object.smooth                = 0.0;
        my_object.mix                   = 0.0;
        my_object.regen                 = 0.9;

        THEN("both outputs are the input, bitwise") {
            bool exact = true;
            for (int i = 0; i < 512; ++i) {
                const double x = 0.001 * static_cast<double>(i % 100) - 0.05;
                const auto   y = my_object(x);
                exact          = exact && (y[0] == x) && (y[1] == x);
            }
            REQUIRE(exact);
        }
    }
}

SCENARIO("tap.tapecho~ clear is the eject button") {
    ext_main(nullptr);

    GIVEN("a short span holding an impulse") {
        test_wrapper<tapecho> an_instance;
        tapecho&              my_object = an_instance;
        my_object.smooth                = 0.0;
        my_object.wow                   = atoms{0.0, 0.0};
        my_object.flutter               = atoms{0.0, 0.0};
        my_object.heads                 = 1;
        my_object.ratios                = atoms{1.0};
        my_object.span                  = 150.0;
        my_object.mix                   = 100.0;
        my_object(1.0);

        WHEN("clear is sent before the return comes due") {
            my_object.clear();

            THEN("the tape is silent") {
                bool silent = true;
                for (long i = 0; i < samples_for_ms(300.0); ++i) {
                    const auto y = my_object(0.0);
                    silent       = silent && (y[0] == 0.0) && (y[1] == 0.0);
                }
                REQUIRE(silent);
            }
        }
    }
}

SCENARIO("tap.tapecho~ plays the span that its attribute shows") {
    ext_main(nullptr);

    GIVEN("an instance whose span has not been set") {
        test_wrapper<tapecho> an_instance;
        tapecho&              my_object = an_instance;
        my_object.wow                   = atoms{0.0, 0.0};
        my_object.flutter               = atoms{0.0, 0.0};
        my_object.smooth                = 0.0;
        my_object.heads                 = 1;
        my_object.ratios                = atoms{1.0};
        my_object.mix                   = 100.0;

        // Where the echo of an impulse is loudest, in samples.
        const auto delay_of_impulse = [&my_object](double ms) {
            long   at   = -1;
            double peak = 0.0;
            for (long i = 0; i < samples_for_ms(ms) + 100; ++i) {
                const auto y = my_object(i == 0 ? 1.0 : 0.0);
                if (std::abs(y[0]) > peak) {
                    peak = std::abs(y[0]);
                    at   = i;
                }
            }
            return at;
        };

        THEN("the echo comes after the default 375 ms") {
            REQUIRE(std::abs(delay_of_impulse(375.0) - samples_for_ms(375.0)) <= 2);
        }
        THEN("a span longer than the tape is reached once there is enough tape") {
            my_object.maxspan = 0.1;
            my_object.dspsetup();
            my_object.span    = 500.0;
            my_object.maxspan = 1.0;
            my_object.dspsetup();
            REQUIRE(std::abs(delay_of_impulse(500.0) - samples_for_ms(500.0)) <= 2);
        }
    }
}

// The user's test T1-03 (2026-12-22): a click into a new tap.tapecho~ never stopped and got deeper
// and louder. Every head feeds back at its level, so the four default heads returned 4 x 0.35 =
// 1.4 times each pass. The default is now 0.2; a click must die away.
namespace {
    // RMS of the left outlet over each of `windows` windows of `seconds`, after one click.
    std::vector<double> click_rms(tapecho& echo, int windows, double seconds) {
        std::vector<double> rms;
        const long          n     = static_cast<long>(seconds * k_mock_sr);
        bool                first = true;
        for (int w = 0; w < windows; ++w) {
            double sum = 0.0;
            for (long i = 0; i < n; ++i) {
                const auto y = echo(first ? 1.0 : 0.0);
                first        = false;
                sum += y[0] * y[0];
            }
            rms.push_back(std::sqrt(sum / static_cast<double>(n)));
        }
        return rms;
    }
} // namespace

SCENARIO("tap.tapecho~ at its defaults lets a click die away") {
    ext_main(nullptr);

    GIVEN("a new object, nothing set") {
        test_wrapper<tapecho> an_instance;
        tapecho&              my_object = an_instance;

        WHEN("one click goes in and 12 s are played") {
            const auto rms = click_rms(my_object, 6, 2.0);

            THEN("the echo is there at first, and gone after 10 s") {
                REQUIRE(rms[0] > 0.001);
                REQUIRE(rms[5] < 1e-4);
                REQUIRE(rms[5] < rms[0] * 0.01);
            }
        }
    }
}

// At drive 0 there is no saturator: the kernel's cap of 1.0 holds for one head only, and four heads
// at level 1 grew without bound (regen 1.0: numbers beyond 1e50 after 20 s). The wrapper caps the
// kernel's regen at 1 / the sum of the head levels; the attribute keeps its value.
SCENARIO("tap.tapecho~ at drive 0 cannot grow, whatever regen and the heads say") {
    ext_main(nullptr);

    GIVEN("four heads at level 1, drive 0, regen 1.0") {
        test_wrapper<tapecho> an_instance;
        tapecho&              my_object = an_instance;
        my_object.smooth                = 0.0;
        my_object.drive                 = 0.0;
        my_object.regen                 = 1.0;
        my_object.levels                = atoms{1.0, 1.0, 1.0, 1.0};

        THEN("the attribute keeps its value") {
            REQUIRE(static_cast<double>(my_object.regen) == 1.0);
        }
        WHEN("one click goes in and 20 s are played") {
            const auto rms = click_rms(my_object, 10, 2.0);

            THEN("the echo stays bounded: it never grows past its first seconds") {
                for (double r : rms) {
                    REQUIRE(std::isfinite(r));
                    REQUIRE(r <= rms[0] * 1.5 + 1e-9);
                }
            }
        }
        WHEN("drive comes back, the stored regen takes effect again") {
            my_object.drive = 0.5;
            const auto rms  = click_rms(my_object, 5, 2.0);

            THEN("it self-oscillates, bounded by the saturator") {
                REQUIRE(rms[4] > rms[0]);
                REQUIRE(rms[4] < 4.0);
            }
        }
    }
}
