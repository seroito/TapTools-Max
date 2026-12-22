/// @file
/// @brief      tap.pack — collect single items into a list, with any inlet able to trigger the output.
/// @details    Restored 2026 from the last source in this repository's history
///             (`source/tap.pack/tap.pack.cpp`, parent of commit a2d3a6d, 2014), where it was retired
///             in favour of Max's join. Help patchers of this package and old patchers still use it, so
///             it is back with the same behaviour:
///             - argument 1 (int) is the number of inlets, 2 without one; every item starts as 0;
///             - an int, a float, a symbol or the first element of a list replaces the inlet's item. Of
///               a message only the selector is kept, so a bang is stored as the symbol "bang";
///             - an inlet whose flag in `triggers` is on sends the whole list; by default the left one.
///               Flags beyond a shorter `triggers` list stay as they were;
///             - a list that begins with something else than a number is reported at the dumpout outlet,
///               changes nothing and still triggers.
///             Guarded here, as the original read or wrote outside its 250 items: an argument below 1 or
///             above 250, and an empty list.
///
///             Self-contained in this wrapper: plain message logic, in this fork only.
/// @author     Timothy Place
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2001-2026 Timothy Place.

#include <algorithm>
#include <array>
#include <memory>
#include <vector>

#include "c74_min.h"

using namespace c74::min;

class pack : public object<pack> {
  public:
    static constexpr int k_max_items{250};

  private:
    // State the attribute setters below write: declared before them, since their setters run while the object
    // is made and C++ builds the members in this order (check_min_args.py, 2026-12-22).
    std::array<bool, k_max_items> m_triggers{true};

  public:
    MIN_DESCRIPTION{"A better pack object: collect items of any type into a list. The argument sets how "
                    "many, and any inlet can trigger the output."};
    MIN_TAGS{"list processing"};
    MIN_AUTHOR{"Timothy Place"};
    MIN_RELATED{"tap.unpack, join, pack, pak"};

    // The dumpout outlet is also the one Max answers "gettriggers" through (see setup).
    struct dumpout : public outlet<> {
        using outlet<>::outlet;
        void* handle() { return m_instance; }
    };

    outlet<> m_out{this, "(list) the collected items"};
    dumpout  m_dump{this, "dumpout"};

    explicit pack(const atoms& args = {}) {
        int count = 2;
        if (!args.empty() && args[0].a_type == c74::max::A_LONG) {
            count = static_cast<int>(std::clamp<c74::max::t_atom_long>(
                args[0].a_w.w_long, 1, static_cast<c74::max::t_atom_long>(k_max_items)));
        }
        for (int i = 0; i < count; ++i) {
            m_inlets.push_back(std::make_unique<inlet<>>(this, "(int, float, symbol) item of the list"));
        }
        m_items.assign(static_cast<size_t>(count), atom{0});
    }

    attribute<std::vector<int>> triggers{this, "triggers", std::vector<int>{1},
                                         setter{MIN_FUNCTION{
                                             const auto count = std::min(args.size(), m_triggers.size());
                                             for (size_t i = 0; i < count; ++i) {
                                                 m_triggers[i] = static_cast<int>(args[i]) != 0;
                                             }
                                             return args;
                                         }},
                                         description{"Which inlets trigger the output: one flag (1 or 0) per inlet, "
                                                     "from the left. By default only the first inlet does."}};

    // Threadsafe "yes": as in the original a message is answered at once, also one from the scheduler.
    message<threadsafe::yes> int_msg{this, "int", "Store an int; the list is sent if this inlet triggers.",
                                     MIN_FUNCTION{
                                         store(args, inlet);
                                         return {};
                                     }};

    message<threadsafe::yes> float_msg{this, "float", "Store a float; the list is sent if this inlet triggers.",
                                       MIN_FUNCTION{
                                           store(args, inlet);
                                           return {};
                                       }};

    message<threadsafe::yes> list_msg{
        this, "list", "Store the first element, which must be a number; the list is sent if this inlet triggers.",
        MIN_FUNCTION{
            if (!args.empty() && (args[0].a_type == c74::max::A_LONG || args[0].a_type == c74::max::A_FLOAT)) {
                store(args, inlet);
            }
            else {
                m_dump.send(atoms{symbol("error - unrecognised 1st element for list")});
                trigger(inlet);
            }
            return {};
        }};

    // Min passes the selector as the first atom of an 'anything' message.
    message<threadsafe::yes> anything_msg{this, "anything",
                                          "Store the symbol; the list is sent if this inlet triggers.",
                                          MIN_FUNCTION{
                                              store(args, inlet);
                                              return {};
                                          }};

    /// Does this inlet send the list?
    bool is_trigger(long an_inlet) const {
        return an_inlet >= 0 && an_inlet < k_max_items && m_triggers[static_cast<size_t>(an_inlet)];
    }

  private:
    std::vector<std::unique_ptr<inlet<>>> m_inlets;
    atoms                                 m_items;

    void store(const atoms& args, int an_inlet) {
        const auto index = static_cast<size_t>(an_inlet);
        if (args.empty() || an_inlet < 0 || index >= m_items.size()) {
            return;
        }
        m_items[index] = args[0];
        trigger(an_inlet);
    }

    void trigger(int an_inlet) {
        if (!is_trigger(an_inlet)) {
            return;
        }
        // Always the selector "list", also when the first item is a symbol. Sent from a copy: a patch cord
        // back into an inlet may change the items meanwhile.
        atoms list;
        if (m_items[0].a_type == c74::max::A_SYM) {
            list.push_back(symbol("list"));
        }
        list.insert(list.end(), m_items.begin(), m_items.end());
        m_out.send(list);
    }

    // Max asks which inlets are hot (0) or cold (1), to draw them.
    static void inletinfo(c74::max::t_object* x, void* /*b*/, long an_inlet, char* cold) {
        *cold = wrapper_find_self<pack>(x)->m_min_object.is_trigger(an_inlet) ? 0 : 1;
    }

    message<> m_maxclass_setup{this, "maxclass_setup",
                               MIN_FUNCTION{
                                   c74::max::t_class* c = args[0];
                                   c74::max::class_addmethod(c, reinterpret_cast<c74::max::method>(inletinfo),
                                                             "inletinfo", c74::max::A_CANT, 0);
                                   return {};
                               }};

    message<> m_setup{this, "setup",
                      MIN_FUNCTION{
                          c74::max::object_obex_storeflags(maxobj(), c74::max::gensym("dumpout"),
                                                           static_cast<c74::max::t_object*>(m_dump.handle()),
                                                           c74::max::OBJ_FLAG_REF);
                          return {};
                      }};
};

MIN_EXTERNAL(pack);
