/// @file
/// @brief      Unit tests for tap.convolve~.
/// @details    The user's Max 9 crashed in qelem_set whenever a tap.convolve~ was made (two crash dumps, 2026-12-22):
///             the "normalize" setter, which the Min-API runs while the object is being built, set the m_rebuild
///             queue, declared 130 lines further down and so not built yet. The mock kernel's qelem_set does nothing
///             and it has no buffer~ functions, so here (Linux) the test program replaces qelem_new/qelem_set and adds
///             the buffer~ functions buffer_reference needs, with no buffer behind them.
// SPDX-License-Identifier: BSD-3-Clause

#include <set>

#include "c74_min_unittest.h"     // required unit-test header (defines main via Catch)
#include "tap.convolve_tilde.cpp" // include the object source so we can instantiate it

// The buffer~ functions buffer_reference calls, missing from the mock kernel: no buffer~ behind them, as when the
// named buffer~ does not exist (rebuild_ir() then keeps its IR). Not in the mock's library, so on every platform.
namespace c74::max {
    extern "C" t_buffer_ref* buffer_ref_new(t_object* /*self*/, t_symbol* /*name*/) {
        return nullptr;
    }
    extern "C" void      buffer_ref_set(t_buffer_ref* /*x*/, t_symbol* /*name*/) {}
    extern "C" t_max_err buffer_ref_notify(t_buffer_ref* /*x*/, t_symbol* /*s*/, t_symbol* /*msg*/, void* /*sender*/,
                                           void* /*data*/) {
        return 0;
    }
    extern "C" void        buffer_view(t_buffer_obj* /*buffer_object*/) {}
    extern "C" t_atom_long buffer_getchannelcount(t_buffer_obj* /*buffer_object*/) {
        return 0;
    }
    extern "C" t_atom_long buffer_getframecount(t_buffer_obj* /*buffer_object*/) {
        return 0;
    }
} // namespace c74::max

#ifdef __linux__ // only there does a function of the program replace the one in the mock kernel's library
namespace {
    std::set<void*> s_qelems;     // made by qelem_new
    int             s_unmade = 0; // qelem_set on one that qelem_new never made (a queue not built yet)
} // namespace

namespace c74::max {
    extern "C" t_qelem* qelem_new(void* /*obj*/, method /*fn*/) {
        auto* q = reinterpret_cast<t_qelem*>(new char[1]);
        s_qelems.insert(q);
        return q;
    }
    extern "C" void qelem_free(t_qelem* q) {
        s_qelems.erase(q);
        delete[] reinterpret_cast<char*>(q);
    }
    extern "C" void qelem_set(t_qelem* q) {
        if (!s_qelems.count(q)) {
            ++s_unmade;
        }
    }
} // namespace c74::max

SCENARIO("a new tap.convolve~ sets only queues that exist") {
    ext_main(nullptr);
    s_unmade = 0;
    {
        test_wrapper<convolve> an_instance;
        convolve&              my_object = an_instance;
        my_object.normalize              = false; // a setter that sets the queue, after construction too
    }
    REQUIRE(s_unmade == 0);
}
#endif

SCENARIO("tap.convolve~ instantiates with its documented defaults") {
    ext_main(nullptr);
    test_wrapper<convolve> an_instance;
    convolve&              my_object = an_instance;
    REQUIRE(static_cast<double>(my_object.mix) == 100.0);
    REQUIRE(static_cast<double>(my_object.gain) == 0.0);
    REQUIRE(static_cast<bool>(my_object.normalize) == true);
    REQUIRE(static_cast<int>(my_object.blocksize) == 512);
    REQUIRE(static_cast<int>(my_object.maxsize) == 131072);
}
