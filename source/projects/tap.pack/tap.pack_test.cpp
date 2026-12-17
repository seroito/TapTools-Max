/// @file
/// @brief      Unit tests for tap.pack.
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2001-2026 Timothy Place.

#include "c74_min_unittest.h" // required unit-test header (defines main via Catch)
#include "tap.pack.cpp"       // include the object source so we can instantiate it

namespace {

    // In the mock kernel attr_args_offset() is always 0, so wrapper_new() drops every argument. This
    // subclass (no members of its own, so the same size) hands them to the constructor all the same.
    class with_args : public pack {
      public:
        static inline atoms s_args;
        explicit with_args(const atoms& /*dropped*/ = {})
            : pack{s_args} {}
    };
    static_assert(sizeof(with_args) == sizeof(pack));

    class an_object {
      public:
        explicit an_object(const atoms& args = {}) {
            with_args::s_args = args;
            m_wrap            = wrapper_new<with_args>(symbol("dummy"), 0, nullptr);
        }
        ~an_object() { c74::max::object_free(m_wrap); }
        an_object(const an_object&)            = delete;
        an_object& operator=(const an_object&) = delete;

        pack& object() { return m_wrap->m_min_object; }

        c74::max::t_sequence& out(int index) { return *c74::max::object_getoutput(object().maxobj(), index); }

      private:
        minwrap<with_args>* m_wrap;
    };

    // The mock logs a list without its selector, but a message with it.
    void require_list(const atoms& got, const atoms& items) {
        REQUIRE(got.size() == items.size());
        for (size_t i = 0; i < items.size(); ++i) {
            REQUIRE(got[i].a_type == items[i].a_type);
            if (items[i].a_type == c74::max::A_SYM) {
                REQUIRE(static_cast<symbol>(got[i]) == static_cast<symbol>(items[i]));
            }
            else {
                REQUIRE(static_cast<double>(got[i]) == static_cast<double>(items[i]));
            }
        }
    }

} // namespace

SCENARIO("tap.pack has two inlets without an argument and sends from the left one") {
    ext_main(nullptr);
    an_object t;
    REQUIRE(t.object().inlets().size() == 2);

    t.object().float_msg(atoms{0.5}, 1);
    REQUIRE(t.out(0).empty());
    t.object().int_msg(atoms{7}, 0);
    REQUIRE(t.out(0).size() == 1);
    require_list(t.out(0).back(), atoms{7, 0.5});
    REQUIRE(t.out(1).empty());
}

SCENARIO("tap.pack takes the number of inlets from its argument") {
    ext_main(nullptr);

    an_object five{atoms{5}};
    REQUIRE(five.object().inlets().size() == 5);
    five.object().int_msg(atoms{1}, 0);
    require_list(five.out(0).back(), atoms{1, 0, 0, 0, 0});

    // the original read or wrote outside its items with these
    REQUIRE(an_object{atoms{0}}.object().inlets().size() == 1);
    REQUIRE(an_object{atoms{-3}}.object().inlets().size() == 1);
    REQUIRE(an_object{atoms{1000}}.object().inlets().size() == 250);
    REQUIRE(an_object{atoms{symbol("three")}}.object().inlets().size() == 2);
}

SCENARIO("tap.pack triggers from the inlets the attribute names") {
    ext_main(nullptr);
    an_object t{atoms{3}};
    auto&     obj = t.object();

    obj.triggers.set(atoms{0, 1, 0}); // as in the help of tap.jit.proximity
    obj.int_msg(atoms{1}, 0);
    obj.int_msg(atoms{3}, 2);
    REQUIRE(t.out(0).empty());
    REQUIRE(!obj.is_trigger(0));
    REQUIRE(obj.is_trigger(1));
    obj.int_msg(atoms{2}, 1);
    require_list(t.out(0).back(), atoms{1, 2, 3});

    // a shorter list leaves the other flags as they were
    obj.triggers.set(atoms{1});
    REQUIRE(obj.is_trigger(0));
    REQUIRE(obj.is_trigger(1));
    REQUIRE(!obj.is_trigger(2));
    REQUIRE(!obj.is_trigger(-1));
    REQUIRE(!obj.is_trigger(250));
}

SCENARIO("tap.pack stores symbols, the selector of a message, and the first number of a list") {
    ext_main(nullptr);
    an_object t;
    auto&     obj = t.object();

    obj.anything_msg(atoms{symbol("yoyo"), 1, 2}, 0); // Min puts the selector first
    require_list(t.out(0).back(), atoms{symbol("yoyo"), 0});

    obj.anything_msg(atoms{symbol("bang")}, 1);
    REQUIRE(t.out(0).size() == 1);
    obj.list_msg(atoms{0.25, 9, 9}, 0);
    require_list(t.out(0).back(), atoms{0.25, symbol("bang")});
}

SCENARIO("tap.pack reports a list that does not begin with a number, and triggers all the same") {
    ext_main(nullptr);
    an_object t;
    auto&     obj = t.object();

    obj.int_msg(atoms{4}, 0);
    for (const auto& bad : {atoms{symbol("a"), 1}, atoms{}}) {
        const auto before = t.out(0).size();
        obj.list_msg(bad, 0);
        REQUIRE(t.out(0).size() == before + 1);
        require_list(t.out(0).back(), atoms{4, 0});
        REQUIRE(static_cast<symbol>(t.out(1).back()[0]) == symbol("error - unrecognised 1st element for list"));
    }
    REQUIRE(t.out(1).size() == 2);

    obj.list_msg(atoms{symbol("a")}, 1); // a cold inlet reports only
    REQUIRE(t.out(0).size() == 3);
    REQUIRE(t.out(1).size() == 3);
}
