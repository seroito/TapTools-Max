/// @file
/// @brief      Unit tests for tap.scale.
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2026 Timothy Place.

#include "c74_min_unittest.h" // required unit-test header (defines main via Catch)
#include "tap.scale.cpp"      // include the object source so we can instantiate it

SCENARIO("tap.scale instantiates with the expected defaults") {
    ext_main(nullptr); // configure the class (required once per test executable)

    GIVEN("a default instance") {
        test_wrapper<scalesnap> an_instance;
        scalesnap&              my_object = an_instance;

        THEN("it defaults to C major pentatonic — the scale where nothing sounds wrong") {
            REQUIRE(static_cast<int>(my_object.root) == 0);
            REQUIRE(static_cast<int>(my_object.scalemode) == kernel::scale_major_pentatonic);
        }
    }
}

SCENARIO("tap.scale wraps the root and clamps the scale") {
    ext_main(nullptr);

    GIVEN("an instance") {
        test_wrapper<scalesnap> an_instance;
        scalesnap&              my_object = an_instance;

        THEN("a root outside 0..11 wraps into the pitch classes") {
            my_object.root = 14;
            REQUIRE(static_cast<int>(my_object.root) == 2);
        }
        THEN("an out-of-range scale is clamped rather than left dangling") {
            my_object.scalemode = 99;
            REQUIRE(static_cast<int>(my_object.scalemode) == kernel::k_num_scales - 1);
        }
    }
}

#ifndef TAP_MIN_MESSAGES_GROW
#error "built with the Min-API's own c74_min_message.h: see scripts/min_messages.cmake"
#endif
#ifndef TAP_MIN_DOCS_KEPT
#error "built with the Min-API's own c74_min_doc.h, which overwrites the reference pages: see scripts/min_messages.cmake"
#endif

#ifdef __linux__ // only there does a function of the program replace the one in the mock kernel's library

namespace {
    bool                                                          s_main_thread = true;
    std::vector<std::pair<c74::max::method, c74::max::t_symbol*>> s_deferred;
    c74::max::t_object*                                           s_deferred_for = nullptr;
} // namespace

namespace c74::max {
    extern "C" short systhread_ismainthread(void) {
        return s_main_thread;
    }

    extern "C" void* defer(void* ob, method fn, t_symbol* sym, short /*argc*/, t_atom* /*argv*/) {
        s_deferred_for = static_cast<t_object*>(ob);
        s_deferred.emplace_back(fn, sym);
        return nullptr;
    }
} // namespace c74::max

SCENARIO("messages from the scheduler all arrive, in order") {
    // Min's own headers lose the fourth one that waits; scripts/min_messages.cmake corrects them for every object.
    ext_main(nullptr);
    test_wrapper<scalesnap> an_instance;
    scalesnap&              my_object = an_instance;
    my_object.scalemode               = kernel::scale_chromatic;

    constexpr int k_count = 1000;
    s_main_thread         = false;
    for (int i = 0; i < k_count; ++i) {
        if (i % 2 == 0) {
            my_object.number(atoms{i % 128});
        }
        else {
            my_object.list(atoms{i % 128, i}); // another message, with a queue of its own
        }
    }
    s_main_thread = true;

    auto& output = *c74::max::object_getoutput(my_object.maxobj(), 0);
    REQUIRE(output.empty()); // still put off to the main thread
    for (const auto& [function, message] : s_deferred) {
        reinterpret_cast<void (*)(c74::max::t_object*, c74::max::t_symbol*, long, c74::max::t_atom*)>(function)(
            s_deferred_for, message, 0, nullptr);
    }

    REQUIRE(output.size() == static_cast<size_t>(k_count));
    for (int i = 0; i < k_count; ++i) {
        const auto& got = output[static_cast<size_t>(i)];
        REQUIRE(static_cast<double>(got[i % 2 == 0 ? 1 : 0]) == i % 128);
        if (i % 2 != 0) {
            REQUIRE(static_cast<int>(got[1]) == i);
        }
    }
}

#endif
