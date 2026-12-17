/// @file
/// @brief      tap.unpack — split a list into its items, one outlet each.
/// @details    Restored 2026 from the last source in this repository's history
///             (`source/tap.unpack/tap.unpack.cpp`, parent of commit fde4dc7, 2014), where it was
///             retired in favour of Max's unjoin. Help patchers of this package and old patchers still
///             use it, so it is back with the same behaviour:
///             - argument 1 (int) is the number of outlets for items, 2 without one;
///             - the items go out from right to left, each with its own type;
///             - of a message the selector is the first item;
///             - every item without an outlet gives "error not enough outlets for list" at the dumpout
///               outlet, and "done" follows there after the last item (the help counts the two).
///             Guarded here, as the original wrote outside its 250 outlets: an argument below 1 or above
///             250.
///
///             Self-contained in this wrapper: plain message logic, in this fork only.
/// @author     Timothy Place
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2001-2026 Timothy Place.

#include <algorithm>
#include <memory>
#include <vector>

#include "c74_min.h"

using namespace c74::min;

class unpack : public object<unpack> {
  public:
    static constexpr int k_max_items{250};

    MIN_DESCRIPTION{"A better unpack object: send the items of a list, of any type, out of separate outlets. "
                    "The argument sets how many."};
    MIN_TAGS{"list processing"};
    MIN_AUTHOR{"Timothy Place"};
    MIN_RELATED{"tap.pack, unjoin, unpack"};

    inlet<> m_in{this, "(list) items to separate"};

    explicit unpack(const atoms& args = {}) {
        int count = 2;
        if (!args.empty() && args[0].a_type == c74::max::A_LONG) {
            count = static_cast<int>(std::clamp<c74::max::t_atom_long>(
                args[0].a_w.w_long, 1, static_cast<c74::max::t_atom_long>(k_max_items)));
        }
        for (int i = 0; i < count; ++i) {
            m_outlets_items.push_back(std::make_unique<outlet<>>(this, "(int, float, symbol) item of the list"));
        }
        m_dump = std::make_unique<outlet<>>(this, "dumpout");
    }

    attribute<std::vector<int>> triggers{
        this, "triggers", std::vector<int>{1},
        description{
            "No effect, as in the original, which had it from tap.pack. Kept so that patchers that set it load."}};

    // Threadsafe "yes": as in the original a message is answered at once, also one from the scheduler.
    message<threadsafe::yes> list_msg{this, "list", "Send each item out of its own outlet, from right to left.",
                                      MIN_FUNCTION{
                                          separate(args);
                                          return {};
                                      }};

    // Min passes the selector as the first atom of an 'anything' message, so it is the first item.
    message<threadsafe::yes> anything_msg{
        this, "anything", "Send the symbol and its arguments out of their own outlets, from right to left.",
        MIN_FUNCTION{
            separate(args);
            return {};
        }};

  private:
    std::vector<std::unique_ptr<outlet<>>> m_outlets_items;
    std::unique_ptr<outlet<>>              m_dump;

    void separate(const atoms& args) {
        const atoms items{args}; // a patch cord back into the inlet must not change what is still to be sent
        for (size_t i = items.size(); i-- > 0;) {
            if (i >= m_outlets_items.size()) {
                m_dump->send(atoms{symbol("error not enough outlets for list")});
                continue;
            }
            auto& out = *m_outlets_items[i];
            switch (items[i].a_type) {
            case c74::max::A_LONG:
                out.send(static_cast<size_t>(items[i].a_w.w_long)); // Min's only 64-bit int overload on Windows
                break;
            case c74::max::A_FLOAT:
                out.send(static_cast<double>(items[i].a_w.w_float));
                break;
            case c74::max::A_SYM:
                out.send(atoms{items[i]});
                break;
            default:
                m_dump->send(atoms{symbol("error unrecognised atom for list element")});
                break;
            }
        }
        m_dump->send(atoms{symbol("done")});
    }
};

MIN_EXTERNAL(unpack);
