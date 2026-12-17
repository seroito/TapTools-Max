/// @file
/// @brief      Unit tests for tap.unpack.
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2001-2026 Timothy Place.

#include "c74_min_unittest.h" // required unit-test header (defines main via Catch)
#include "tap.unpack.cpp"     // include the object source so we can instantiate it

namespace {

    // In the mock kernel attr_args_offset() is always 0, so wrapper_new() drops every argument. This
    // subclass (no members of its own, so the same size) hands them to the constructor all the same.
    class with_args : public unpack {
      public:
        static inline atoms s_args;
        explicit with_args(const atoms& /*dropped*/ = {})
            : unpack{s_args} {}
    };
    static_assert(sizeof(with_args) == sizeof(unpack));

    class an_object {
      public:
        explicit an_object(const atoms& args = {}) {
            with_args::s_args = args;
            m_wrap            = wrapper_new<with_args>(symbol("dummy"), 0, nullptr);
        }
        ~an_object() { c74::max::object_free(m_wrap); }
        an_object(const an_object&)            = delete;
        an_object& operator=(const an_object&) = delete;

        unpack& object() { return m_wrap->m_min_object; }

        c74::max::t_sequence& out(int index) { return *c74::max::object_getoutput(object().maxobj(), index); }

      private:
        minwrap<with_args>* m_wrap;
    };

    const symbol k_too_many{"error not enough outlets for list"};

} // namespace

SCENARIO("tap.unpack sends every item with its own type and then done") {
    ext_main(nullptr);
    an_object t{atoms{5}};
    REQUIRE(t.object().outlets().size() == 6);

    t.object().list_msg(atoms{-6, 0.5, symbol("rock on")});
    REQUIRE(static_cast<symbol>(t.out(0).back()[0]) == symbol("int"));
    REQUIRE(static_cast<long>(t.out(0).back()[1]) == -6);
    REQUIRE(static_cast<symbol>(t.out(1).back()[0]) == symbol("float"));
    REQUIRE(static_cast<double>(t.out(1).back()[1]) == 0.5);
    REQUIRE(t.out(2).back().size() == 1);
    REQUIRE(static_cast<symbol>(t.out(2).back()[0]) == symbol("rock on"));
    REQUIRE(t.out(3).empty());
    REQUIRE(t.out(4).empty());
    REQUIRE(t.out(5).size() == 1);
    REQUIRE(static_cast<symbol>(t.out(5).back()[0]) == symbol("done"));
}

SCENARIO("tap.unpack takes the selector of a message as its first item") {
    ext_main(nullptr);
    an_object t{atoms{4}};

    // the example of the help: Cranberry "daniel 2 3.17" hambone 9.149
    t.object().anything_msg(atoms{symbol("Cranberry"), symbol("daniel 2 3.17"), symbol("hambone"), 9.149});
    REQUIRE(static_cast<symbol>(t.out(0).back()[0]) == symbol("Cranberry"));
    REQUIRE(static_cast<symbol>(t.out(1).back()[0]) == symbol("daniel 2 3.17"));
    REQUIRE(static_cast<symbol>(t.out(2).back()[0]) == symbol("hambone"));
    REQUIRE(static_cast<double>(t.out(3).back()[1]) == 9.149);
    REQUIRE(t.out(4).size() == 1);
}

SCENARIO("tap.unpack reports every item that has no outlet") {
    ext_main(nullptr);
    an_object t;
    REQUIRE(t.object().outlets().size() == 3); // two items and dumpout

    t.object().list_msg(atoms{1, 2, 3, 4, 5});
    REQUIRE(static_cast<long>(t.out(0).back()[1]) == 1);
    REQUIRE(static_cast<long>(t.out(1).back()[1]) == 2);
    REQUIRE(t.out(2).size() == 4);
    for (size_t i = 0; i < 3; ++i) {
        REQUIRE(static_cast<symbol>(t.out(2)[i][0]) == k_too_many);
    }
    REQUIRE(static_cast<symbol>(t.out(2).back()[0]) == symbol("done"));
}

SCENARIO("tap.unpack limits its argument to the original's 250 outlets") {
    ext_main(nullptr);
    REQUIRE(an_object{atoms{0}}.object().outlets().size() == 2);
    REQUIRE(an_object{atoms{-1}}.object().outlets().size() == 2);
    REQUIRE(an_object{atoms{1000}}.object().outlets().size() == 251);
    REQUIRE(an_object{atoms{symbol("x")}}.object().outlets().size() == 3);
}
