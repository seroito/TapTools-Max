/// @file
/// @brief      Unit tests for tap.decibels~.
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2001-2026 Timothy Place.

#include "c74_min_unittest.h"     // required unit-test header (defines main via Catch)
#include "tap.decibels_tilde.cpp" // include the object source so we can instantiate it

SCENARIO("tap.decibels~ formulas match the ttblue helpers of the original") {
    using decibels_detail::convert;

    REQUIRE(convert(0, 1.0) == APPROX(0.0));                        // amp2db
    REQUIRE(convert(0, 0.5) == APPROX(20. * std::log10(0.5)));      // amp2db
    REQUIRE(convert(0, -1.0) == APPROX(0.0));                       // amp2db: negative -> 0
    REQUIRE(convert(1, -6.0) == APPROX(std::pow(10., -6. / 20.)));  // db2amp
    REQUIRE(convert(2, 100.0) == APPROX(10.0));                     // mm2db: top of the fader
    REQUIRE(convert(2, 52.0) == APPROX(-10.0));                     // mm2db
    REQUIRE(convert(2, 0.0) == APPROX(-200.0));                     // mm2db: bottom
    REQUIRE(convert(3, -10.0) == APPROX(52.0));                     // db2mm
    REQUIRE(convert(3, 10.0) == APPROX(100.0));                     // db2mm
    REQUIRE(convert(4, 52.0) == APPROX(std::pow(10., -10. / 20.))); // mm2amp
    REQUIRE(convert(5, 1.0) == APPROX(100. - (-12. / 5. * -10.)));  // amp2mm: 0 dB
    REQUIRE(convert(6, 0.0) == APPROX(127.0));                      // db2midi: unity
    REQUIRE(convert(7, 0.0) == APPROX(-76.2));                      // midi2db
}

SCENARIO("tap.decibels~ modes by name and by TapTools 1.x number") {
    ext_main(nullptr);
    test_wrapper<decibels> an_instance;
    decibels&              my_object = an_instance;

    THEN("the default mode is amp2db") {
        const symbol m = my_object.mode;
        REQUIRE(std::string(m.c_str()) == "amp2db");
        REQUIRE(static_cast<double>(my_object(1.0)) == APPROX(0.0));
    }

    WHEN("mode is set by name") {
        my_object.mode = symbol("db2amp");
        THEN("the signal is converted accordingly") {
            REQUIRE(static_cast<double>(my_object(0.0)) == APPROX(1.0));
        }
    }

    WHEN("mode is set by a TapTools 1.x mode number") {
        my_object.mode.set(atoms{6});
        THEN("the number becomes the name") {
            const symbol m = my_object.mode;
            REQUIRE(std::string(m.c_str()) == "db2midi");
            REQUIRE(static_cast<double>(my_object(0.0)) == APPROX(127.0));
        }
    }

    WHEN("a float arrives") {
        my_object.mode = symbol("db2amp");
        auto* out      = c74::max::object_getoutput(my_object.maxobj(), 1);
        out->clear();
        my_object.number(atoms{-20.0});
        THEN("the result goes out the float outlet") {
            REQUIRE(out->size() == 1);
            REQUIRE(static_cast<double>(out->back()[1]) == APPROX(0.1));
        }
    }
}

// Answered at once, also from the scheduler: Min puts off (and may lose) messages that are not threadsafe::yes.
static_assert(std::is_same_v<decltype(decibels::number), message<threadsafe::yes>>);
