/// @file
/// @brief      Unit tests for tap.verb~ (focus: the oversampling stage and seeded determinism).
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2003-2026 Timothy Place.

#include <vector>

#include "c74_min_unittest.h" // required unit-test header (defines main via Catch)
#include "tap.verb_tilde.cpp" // include the object source so we can instantiate it

// Run `count` samples of an impulse (first sample = 1.0, rest = 0.0) through the object's
// per-sample operator and collect the left-channel output. The reverb cores deviate their
// delays through a seeded LCG (seed attribute, default 1), so runs are reproducible by
// construction — no global RNG state to arrange.
static std::vector<double> run_impulse(verb& v, int count) {
    std::vector<double> out;
    out.reserve(count);
    for (int i = 0; i < count; ++i) {
        const double x = (i == 0) ? 1.0 : 0.0;
        auto         y = v(x, x);
        out.push_back(y[0]);
    }
    return out;
}

SCENARIO("tap.verb~ oversampling defaults to off and 1x is unchanged") {
    ext_main(nullptr); // configure the class (required once per test executable)

    GIVEN("a default instance") {
        test_wrapper<verb> an_instance;
        verb&              my_object = an_instance;

        THEN("oversampling defaults to 1 (off)") {
            REQUIRE(static_cast<int>(my_object.oversampling) == 1);
        }
        THEN("seed defaults to 1") {
            REQUIRE(static_cast<int>(my_object.seed) == 1);
        }
    }

    GIVEN("two default instances") {
        // The deviated comb tuning is a pure function of (seed, parameters, sample rate), so two
        // default instances must produce bit-identical output for the same input — no srand()
        // arrangement required (the pre-seed wrapper drew from std::rand()).
        // Run long enough to clear the 100-sample limiter look-ahead latency and the ~4 ms first
        // early reflection so the reverb tail actually reaches the output.
        test_wrapper<verb> wrap_a;
        verb&              obj_a = wrap_a;
        auto               out_a = run_impulse(obj_a, 2048);

        test_wrapper<verb> wrap_b;
        verb&              obj_b = wrap_b;
        auto               out_b = run_impulse(obj_b, 2048);

        THEN("the 1x output is deterministic and identical across the two runs") {
            REQUIRE(out_a.size() == out_b.size());
            for (size_t i = 0; i < out_a.size(); ++i) {
                REQUIRE(out_a[i] == out_b[i]);
            }
        }
        THEN("the impulse produces a non-silent reverb tail") {
            double energy = 0.0;
            for (double s : out_a) {
                energy += s * s;
            }
            REQUIRE(energy > 0.0);
        }
    }

    GIVEN("an instance with oversampling raised to 4") {
        test_wrapper<verb> an_instance;
        verb&              my_object = an_instance;
        my_object.oversampling       = 4;

        THEN("the value snaps to the allowed factor set and stays 4") {
            REQUIRE(static_cast<int>(my_object.oversampling) == 4);
        }
        THEN("processing remains finite (no NaN/Inf from the resampling path)") {
            auto out = run_impulse(my_object, 64);
            for (double s : out) {
                REQUIRE(std::isfinite(s));
            }
        }
    }

    GIVEN("an instance fed an out-of-range oversampling value") {
        test_wrapper<verb> an_instance;
        verb&              my_object = an_instance;
        my_object.oversampling       = 3; // not in {1,2,4,8}

        THEN("it rounds down to the nearest allowed factor (2)") {
            REQUIRE(static_cast<int>(my_object.oversampling) == 2);
        }
    }
}

SCENARIO("tap.verb~ is deterministic per seed — a seed is a serial number") {
    ext_main(nullptr);

    GIVEN("two instances with the same non-default seed") {
        test_wrapper<verb> wrap_a;
        verb&              obj_a = wrap_a;
        obj_a.seed               = 42;
        test_wrapper<verb> wrap_b;
        verb&              obj_b = wrap_b;
        obj_b.seed               = 42;

        THEN("their impulse responses are bit-identical") {
            auto out_a = run_impulse(obj_a, 2048);
            auto out_b = run_impulse(obj_b, 2048);
            for (size_t i = 0; i < out_a.size(); ++i) {
                REQUIRE(out_a[i] == out_b[i]);
            }
        }
    }

    GIVEN("two instances with different seeds") {
        test_wrapper<verb> wrap_a;
        verb&              obj_a = wrap_a;
        obj_a.seed               = 1;
        test_wrapper<verb> wrap_b;
        verb&              obj_b = wrap_b;
        obj_b.seed               = 2;

        THEN("their rooms differ (the deviated prime layouts are decorrelated)") {
            auto out_a          = run_impulse(obj_a, 4096);
            auto out_b          = run_impulse(obj_b, 4096);
            bool any_difference = false;
            for (size_t i = 0; i < out_a.size(); ++i) {
                if (out_a[i] != out_b[i]) {
                    any_difference = true;
                    break;
                }
            }
            REQUIRE(any_difference);
        }
    }

    GIVEN("one instance whose seed is re-set to the same value after processing") {
        test_wrapper<verb> wrap_a;
        verb&              obj_a = wrap_a;
        obj_a.seed               = 7;
        obj_a.dcblock            = false; // clear() resets the reverb + limiter but not the DC
                                          // blocker's one-pole state, so bit-compare without it
        auto first = run_impulse(obj_a, 2048);

        THEN("clearing and re-seeding reproduces the identical tail") {
            obj_a.seed = 7; // re-deviates from the same serial number
            obj_a.clear();
            auto again = run_impulse(obj_a, 2048);
            for (size_t i = 0; i < first.size(); ++i) {
                REQUIRE(first[i] == again[i]);
            }
        }
    }
}

// ---- The original's third outlet, its old attribute name and getlicense (help tap.verb~, 2026-12-22) ----

#ifndef TAP_MIN_DUMPOUT
#error                                                                                                                 \
    "built with the Min-API's own c74_min_impl.h (the dumpout outlet is never stored): see scripts/min_messages.cmake"
#endif

#ifdef __linux__ // only there does a function of the program replace the one in the mock kernel's library
namespace {
    std::vector<std::pair<c74::max::t_symbol*, c74::max::t_object*>> s_stored;
} // namespace

namespace c74::max {
    extern "C" t_max_err object_obex_storeflags(void* /*x*/, t_symbol* key, t_object* val, long /*flags*/) {
        s_stored.emplace_back(key, val);
        return 0;
    }
} // namespace c74::max

SCENARIO("tap.verb~ stores its dumpout outlet, so Max answers get-queries there") {
    // Min's own c74_min_impl.h never stores one: "getdelay" in the help answered nothing.
    ext_main(nullptr);
    s_stored.clear();
    test_wrapper<verb> an_instance;
    size_t             dumpouts = 0;
    for (auto& [key, val] : s_stored) {
        if (key == c74::max::gensym("dumpout")) {
            ++dumpouts;
            REQUIRE(val != nullptr);
        }
    }
    REQUIRE(dumpouts == 1);
}
#endif

SCENARIO("tap.verb~ has the original's three outlets") {
    ext_main(nullptr);
    test_wrapper<verb> an_instance;
    verb&              my_object = an_instance;
    REQUIRE(my_object.outlets().size() == 3); // left, right, dumpout (the help wires all three)
    REQUIRE(my_object.outlets()[2]->description().find("dumpout") != std::string::npos);
}

SCENARIO("tap.verb~ still takes the original's name use_early_reflections") {
    ext_main(nullptr);
    test_wrapper<verb> an_instance;
    verb&              my_object = an_instance;
    REQUIRE(static_cast<bool>(my_object.er) == true);

    my_object.use_early_reflections = false; // the help's toggle, old patchers' @use_early_reflections 0
    REQUIRE(static_cast<bool>(my_object.er) == false);

    my_object.er                    = true;
    my_object.use_early_reflections = true;
    REQUIRE(static_cast<bool>(my_object.er) == true);

    // and switching it changes the sound: without the reflections the impulse response differs
    my_object.use_early_reflections = false;
    const auto without              = run_impulse(my_object, 4000);
    my_object.clear();
    my_object.use_early_reflections = true;
    const auto with                 = run_impulse(my_object, 4000);
    REQUIRE(without != with);
}

SCENARIO("tap.verb~ answers getlicense at the dumpout") {
    ext_main(nullptr);
    test_wrapper<verb> an_instance;
    verb&              my_object = an_instance;
    my_object.getlicense();
    auto& out = *c74::max::object_getoutput(my_object.maxobj(), 2);
    REQUIRE(out.size() == 1);
    REQUIRE(static_cast<symbol>(out.back()[0]) == symbol("license"));
    REQUIRE(static_cast<symbol>(out.back()[1]) == symbol("BSD-3-Clause"));
}
