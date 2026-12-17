/// @file
/// @brief      tap.typecheck~ — pass a signal through and route messages to outlets by their type.
/// @details    Restored 2026 from the last source in this repository's history
///             (`source/tap.typecheck~/tap.typecheck~.cpp`, parent of commit 06b8e26, Oct 2014),
///             where it was retired in favour of Max's typeroute~. Old patchers still use it, so it is
///             back with the same outlets, left to right:
///                 signal (the input signal, unchanged), bang, int, float, list (a message: a
///                 symbol followed by arguments), symbol (a symbol alone), legal list (a list
///                 message), dumpout.
///             Like the original, it works without audio for the messages.
///
///             Self-contained in this wrapper: plain message routing, restored for old patchers in
///             this fork only.
/// @author     Timothy Place
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2001-2026 Timothy Place.

#include "c74_min.h"

using namespace c74::min;

class typecheck_tilde : public object<typecheck_tilde>, public sample_operator<1, 1> {
  public:
    MIN_DESCRIPTION{"Pass a signal through unchanged, and route any message to an outlet by its type: "
                    "bang, int, float, a message with arguments, a single symbol, or a list."};
    MIN_TAGS{"utilities, audio"};
    MIN_AUTHOR{"Timothy Place"};
    MIN_RELATED{"typeroute~, route, tap.typecheck"};

    inlet<>  m_in{this, "Any Input"};
    outlet<> m_signal{this, "(signal) Output", "signal"};
    outlet<> m_bang{this, "(bang) Output"};
    outlet<> m_int{this, "(int) Output"};
    outlet<> m_float{this, "(float) Output"};
    outlet<> m_message{this, "(list) Output: a symbol followed by arguments"};
    outlet<> m_symbol{this, "(symbol) Output: a symbol alone"};
    outlet<> m_list{this, "(list) legal-list Output"};
    outlet<> m_dump{this, "dumpout"};

    // Threadsafe "yes": as in the original a message is answered at once, also one from the scheduler (Overdrive).
    // Min would put it off, and lose messages when more than three wait.
    message<threadsafe::yes> bang_msg{this, "bang", "Output a bang from the bang outlet.",
                                      MIN_FUNCTION{
                                          m_bang.send("bang");
                                          return {};
                                      }};

    message<threadsafe::yes> int_msg{this, "int", "Output the int from the int outlet.",
                                     MIN_FUNCTION{
                                         m_int.send(static_cast<long>(args[0]));
                                         return {};
                                     }};

    message<threadsafe::yes> float_msg{this, "float", "Output the float from the float outlet.",
                                       MIN_FUNCTION{
                                           m_float.send(static_cast<double>(args[0]));
                                           return {};
                                       }};

    message<threadsafe::yes> list_msg{this, "list", "Output the list from the legal-list outlet.",
                                      MIN_FUNCTION{
                                          send_list(m_list, args);
                                          return {};
                                      }};

    // Min passes the selector as the first atom of an 'anything' message.
    message<threadsafe::yes> anything_msg{this, "anything",
                                          "A symbol alone goes out the symbol outlet, a symbol with arguments "
                                          "out the list outlet.",
                                          MIN_FUNCTION{
                                              if (args.size() == 1) {
                                                  m_symbol.send(args);
                                              }
                                              else {
                                                  m_message.send(args);
                                              }
                                              return {};
                                          }};

    sample operator()(sample x) { return x; }

  private:
    // A list whose first element is a symbol must keep the selector "list".
    static void send_list(outlet<>& out, const atoms& args) {
        if (args.empty()) {
            return;
        }
        if (args[0].type() == message_type::symbol_argument) {
            atoms with_selector{symbol("list")};
            with_selector.insert(with_selector.end(), args.begin(), args.end());
            out.send(with_selector);
        }
        else {
            out.send(args);
        }
    }
};

MIN_EXTERNAL(typecheck_tilde);
