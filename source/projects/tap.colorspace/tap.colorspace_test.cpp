/// @file
/// @brief      Unit tests for tap.colorspace.
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2002-2026 Timothy Place.

#include "c74_min_unittest.h" // required unit-test header (defines main via Catch)
#include "tap.colorspace.cpp" // include the object source so we can instantiate it

using namespace c74;

namespace {

    // The last int sent from an outlet (the mock logs a single value as [selector, value]).
    int last_int(min::object<colorspace>& obj, int outlet_index) {
        auto* out = max::object_getoutput(obj.maxobj(), outlet_index);
        REQUIRE_FALSE(out->empty());
        return static_cast<int>(out->back()[1]);
    }

    colorspace_detail::triple last_split(min::object<colorspace>& obj) {
        return {last_int(obj, 0), last_int(obj, 1), last_int(obj, 2)};
    }

} // namespace

SCENARIO("tap.colorspace has the documented defaults") {
    ext_main(nullptr);
    test_wrapper<colorspace> an_instance;
    colorspace&              my_object = an_instance;

    const symbol mode = my_object.mode;
    const symbol type = my_object.outputtype;
    REQUIRE(std::string(mode.c_str()) == "rgb2hsl");
    REQUIRE(std::string(type.c_str()) == "split");
    REQUIRE(static_cast<bool>(my_object.autopack) == true);
}

SCENARIO("tap.colorspace converts between RGB and HSL as the original did") {
    using colorspace_detail::convert;
    using colorspace_detail::triple;

    REQUIRE(convert("rgb2hsl", triple{255, 0, 0}) == triple{0, 100, 50});
    REQUIRE(convert("rgb2hsl", triple{0, 255, 0}) == triple{120, 100, 50});
    REQUIRE(convert("rgb2hsl", triple{0, 0, 255}) == triple{240, 100, 50});
    REQUIRE(convert("hsl2rgb", triple{0, 100, 50}) == triple{255, 0, 0});
    REQUIRE(convert("hsl2rgb", triple{120, 100, 50}) == triple{0, 255, 0});
    REQUIRE(convert("hsl2rgb", triple{240, 100, 50}) == triple{0, 0, 255});
    // Truncation, not rounding: lightness 50 % of 255 = 127.5 -> 127.
    REQUIRE(convert("hsl2rgb", triple{0, 0, 50}) == triple{127, 127, 127});
    // rgb2hls is rgb2hsl with the last two values swapped, and back.
    REQUIRE(convert("rgb2hls", triple{0, 255, 0}) == triple{120, 50, 100});
    REQUIRE(convert("hls2rgb", triple{120, 50, 100}) == triple{0, 255, 0});
}

SCENARIO("tap.colorspace hsv2rgb inverts rgb2hsv (hue in degrees)") {
    using colorspace_detail::convert;
    using colorspace_detail::triple;

    REQUIRE(convert("rgb2hsv", triple{255, 0, 0}) == triple{0, 100, 100});
    REQUIRE(convert("rgb2hsv", triple{0, 255, 0}) == triple{120, 100, 100});
    REQUIRE(convert("hsv2rgb", triple{0, 100, 100}) == triple{255, 0, 0});
    REQUIRE(convert("hsv2rgb", triple{120, 100, 100}) == triple{0, 255, 0});
    REQUIRE(convert("hsv2rgb", triple{240, 100, 100}) == triple{0, 0, 255});
    REQUIRE(convert("hsv2rgb", triple{60, 100, 100}) == triple{255, 255, 0});
    REQUIRE(convert("rgb2cmy", triple{255, 0, 10}) == triple{0, 255, 245});
    REQUIRE(convert("no_transform", triple{1, 2, 3}) == triple{1, 2, 3});
}

SCENARIO("tap.colorspace inlets, autopack and output types") {
    ext_main(nullptr);
    test_wrapper<colorspace> an_instance;
    colorspace&              my_object = an_instance;

    GIVEN("autopack on (default): a value in any inlet outputs") {
        my_object.mode = symbol("hsl2rgb");
        my_object.int_msg(atoms{120}, 0);
        my_object.int_msg(atoms{100}, 1);
        my_object.float_msg(atoms{50.7}, 2); // truncated to 50
        REQUIRE(last_split(my_object) == colorspace_detail::triple{0, 255, 0});
    }

    GIVEN("a list sets all three values") {
        my_object.mode = symbol("rgb2hsl");
        my_object.list_msg(atoms{0, 0, 255}, 0);
        REQUIRE(last_split(my_object) == colorspace_detail::triple{240, 100, 50});
    }

    GIVEN("autopack off: only bang outputs") {
        my_object.mode     = symbol("rgb2hsl");
        my_object.autopack = false;
        auto* out          = max::object_getoutput(my_object.maxobj(), 0);
        out->clear();
        my_object.int_msg(atoms{255}, 0);
        my_object.int_msg(atoms{0}, 1);
        my_object.int_msg(atoms{0}, 2);
        REQUIRE(out->empty());
        my_object.bang_msg();
        REQUIRE(last_split(my_object) == colorspace_detail::triple{0, 100, 50});
    }

    GIVEN("outputtype packed: one list from the left outlet") {
        my_object.mode       = symbol("rgb2hsl");
        my_object.outputtype = symbol("packed");
        auto* out            = max::object_getoutput(my_object.maxobj(), 0);
        out->clear();
        my_object.list_msg(atoms{255, 0, 0}, 0);
        REQUIRE(out->size() == 1);
        const auto& msg = out->back();
        REQUIRE(msg.size() == 3);
        REQUIRE(static_cast<int>(msg[0]) == 0);
        REQUIRE(static_cast<int>(msg[1]) == 100);
        REQUIRE(static_cast<int>(msg[2]) == 50);
    }
}

// Answered at once, also from the scheduler: Min puts off (and may lose) messages that are not threadsafe::yes.
static_assert(std::is_same_v<decltype(colorspace::bang_msg), message<threadsafe::yes>>);
static_assert(std::is_same_v<decltype(colorspace::int_msg), message<threadsafe::yes>>);
static_assert(std::is_same_v<decltype(colorspace::float_msg), message<threadsafe::yes>>);
static_assert(std::is_same_v<decltype(colorspace::list_msg), message<threadsafe::yes>>);
