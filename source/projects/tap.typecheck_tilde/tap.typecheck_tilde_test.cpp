/// @file
/// @brief      Unit tests for tap.typecheck~.
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2001-2026 Timothy Place.

#include "c74_min_unittest.h"      // required unit-test header (defines main via Catch)
#include "tap.typecheck_tilde.cpp" // include the object source so we can instantiate it

namespace {

    // Outlet indices of the message outlets (after the signal outlet, if any).
    constexpr int k_first = 1;
    constexpr int k_bang  = k_first + 0;
    constexpr int k_int   = k_first + 1;
    constexpr int k_float = k_first + 2;
    constexpr int k_msg   = k_first + 3;
    constexpr int k_sym   = k_first + 4;
    constexpr int k_list  = k_first + 5;

    template <class T>
    void clear_outlets(T& obj) {
        for (int i = k_bang; i <= k_list; ++i) {
            c74::max::object_getoutput(obj.maxobj(), i)->clear();
        }
    }

    // The index of the one message outlet that received something (-1 if none or several did).
    template <class T>
    int receiving_outlet(T& obj) {
        int found = -1;
        for (int i = k_bang; i <= k_list; ++i) {
            if (!c74::max::object_getoutput(obj.maxobj(), i)->empty()) {
                if (found != -1) {
                    return -1;
                }
                found = i;
            }
        }
        return found;
    }

} // namespace

SCENARIO("tap.typecheck~ routes each message type to its own outlet") {
    ext_main(nullptr);
    test_wrapper<typecheck_tilde> an_instance;
    typecheck_tilde&              my_object = an_instance;

    clear_outlets(my_object);
    my_object.bang_msg();
    REQUIRE(receiving_outlet(my_object) == k_bang);

    clear_outlets(my_object);
    my_object.int_msg(atoms{42});
    REQUIRE(receiving_outlet(my_object) == k_int);
    REQUIRE(static_cast<long>(c74::max::object_getoutput(my_object.maxobj(), k_int)->back()[1]) == 42);

    clear_outlets(my_object);
    my_object.float_msg(atoms{0.25});
    REQUIRE(receiving_outlet(my_object) == k_float);

    clear_outlets(my_object);
    my_object.list_msg(atoms{1, 2, 3});
    REQUIRE(receiving_outlet(my_object) == k_list);

    clear_outlets(my_object);
    my_object.anything_msg(atoms{symbol("foo")});
    REQUIRE(receiving_outlet(my_object) == k_sym);

    clear_outlets(my_object);
    my_object.anything_msg(atoms{symbol("foo"), 1, 2});
    REQUIRE(receiving_outlet(my_object) == k_msg);
}

SCENARIO("tap.typecheck~ passes the signal through unchanged") {
    ext_main(nullptr);
    test_wrapper<typecheck_tilde> an_instance;
    typecheck_tilde&              my_object = an_instance;

    REQUIRE(static_cast<double>(my_object(0.5)) == APPROX(0.5));
    REQUIRE(static_cast<double>(my_object(-1.0)) == APPROX(-1.0));
}

// Answered at once, also from the scheduler: Min puts off (and may lose) messages that are not threadsafe::yes.
static_assert(std::is_same_v<decltype(typecheck_tilde::bang_msg), message<threadsafe::yes>>);
static_assert(std::is_same_v<decltype(typecheck_tilde::int_msg), message<threadsafe::yes>>);
static_assert(std::is_same_v<decltype(typecheck_tilde::float_msg), message<threadsafe::yes>>);
static_assert(std::is_same_v<decltype(typecheck_tilde::list_msg), message<threadsafe::yes>>);
static_assert(std::is_same_v<decltype(typecheck_tilde::anything_msg), message<threadsafe::yes>>);
