# The Min-API's headers with one fault of its messages corrected, for the externals and their unit tests.
# The root CMakeLists.txt includes this file before it adds the objects; the Min-API submodule stays as it is.
#
# A message<> that comes from the scheduler (e.g. metro with Overdrive on) waits in a queue for the main thread. The
# queue has room for 3 messages of a kind, and try_enqueue() drops every further one without a word (measured
# 2026-12-17). enqueue(), as Min's own outlets use it, makes the queue larger instead: nothing is lost, and the order and
# the thread stay the same. Test: "messages from the scheduler" in tap.scale_test.cpp.

set(_from ${CMAKE_CURRENT_LIST_DIR}/../source/min-api/include)
set(_to ${CMAKE_BINARY_DIR}/min-api/include)
file(COPY ${_from}/ DESTINATION ${_to} PATTERN c74_min_message.h EXCLUDE)

file(READ ${_from}/c74_min_message.h _text)
string(REGEX MATCHALL "m_deferred_messages\\.try_enqueue\\(m\\)" _found "${_text}")
list(LENGTH _found _count)
if (NOT _count EQUAL 2)
    message(FATAL_ERROR "scripts/min_messages.cmake: the Min-API's c74_min_message.h has changed (${_count} places, not 2), look whether this is still needed")
endif ()
string(REPLACE "m_deferred_messages.try_enqueue(m)" "m_deferred_messages.enqueue(m)" _text "${_text}")
string(APPEND _text "\n#define TAP_MIN_MESSAGES_GROW // the unit test of tap.scale asks for it, on every platform\n")
file(CONFIGURE OUTPUT ${_to}/c74_min_message.h CONTENT "${_text}" @ONLY)     # written only if it changed
set_property(DIRECTORY ${CMAKE_SOURCE_DIR} APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${_from}/c74_min_message.h)

# Found before the folder of the submodule, which the objects add themselves
include_directories(BEFORE ${_to})
