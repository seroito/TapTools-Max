# The Min-API's stand-in for Max (mock_kernel, used by the unit tests only) with two faults of its clock corrected.
# run_checks.py gives this file to CMake (CMAKE_PROJECT_TapTools_INCLUDE); the Min-API submodule stays as it is.
#
#   1. The clock's thread was started before the locks it uses were made ("Invalid argument", abort).
#   2. "unset" emptied its two lists one after the other: an event moving from one to the other survived, and the timer
#      fired after its object was gone. Max's own clock_unset has no such gap.
# Under load 27 of 360 runs of the tests of tap.bloom, tap.gardener and tap.tune~ failed for these reasons (2026-12-17).

set(_from ${CMAKE_CURRENT_LIST_DIR}/../source/min-api/test/mock)
set(_to ${CMAKE_BINARY_DIR}/mock-source)
file(COPY ${_from}/ DESTINATION ${_to})

file(READ ${_from}/c74_mock_clock.h _text)
function (correct OLD NEW)
    string(FIND "${_text}" "${OLD}" _at)
    if (_at EQUAL -1)
        message(FATAL_ERROR "scripts/mock_clock.cmake: the Min-API's c74_mock_clock.h has changed, look whether this is still needed: ${OLD}")
    endif ()
    string(REPLACE "${OLD}" "${NEW}" _new "${_text}")
    set(_text "${_new}" PARENT_SCOPE)
endfunction ()
correct("t { &clock::tick, this };" "t;")
correct("run_thread.test_and_set();\n        }" "run_thread.test_and_set();\n            t = std::thread(&clock::tick, this);\n        }")
correct("                lock l(scheduled_events_mutex);\n                scheduled_events.clear();\n            }\n            {\n                lock l(pending_events_mutex);\n"
        "                std::scoped_lock l(pending_events_mutex, scheduled_events_mutex);\n                scheduled_events.clear();\n")
file(WRITE ${_to}/c74_mock_clock.h "${_text}")

set(C74_MOCK_TARGET_DIR ${CMAKE_CURRENT_LIST_DIR}/../tests)
add_subdirectory(${_to} ${CMAKE_BINARY_DIR}/mock-fixed)
