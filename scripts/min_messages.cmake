# The Min-API's headers with three faults corrected (its messages, its reference pages, the dumpout outlet), for the externals and their unit tests.
# The root CMakeLists.txt includes this file before it adds the objects; the Min-API submodule stays as it is.
#
# A message<> that comes from the scheduler (e.g. metro with Overdrive on) waits in a queue for the main thread. The
# queue has room for 3 messages of a kind, and try_enqueue() drops every further one without a word (measured
# 2026-12-17). enqueue(), as Min's own outlets use it, makes the queue larger instead: nothing is lost, and the order and
# the thread stay the same. Test: "messages from the scheduler" in tap.scale_test.cpp.

set(_from ${CMAKE_CURRENT_LIST_DIR}/../source/min-api/include)
set(_to ${CMAKE_BINARY_DIR}/min-api/include)
file(COPY ${_from}/ DESTINATION ${_to} PATTERN c74_min_message.h EXCLUDE PATTERN c74_min_doc.h EXCLUDE PATTERN c74_min_impl.h EXCLUDE)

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

# The reference pages (found 2026-12-21): when Max loads a class, Min writes docs/NAME.maxref.xml anew whenever the page is
# older than the external, and a copied package has such dates. That threw away the hand-written pages of 11 objects in the
# user's Max 9, and the generated one of tap.303~ was not even XML ("<pitch>" not escaped: the reference opened empty).
# Min now writes a page only where none exists.
file(READ ${_from}/c74_min_doc.h _text)
set(_old "if (!refpage_file || refpage_date < extern_date) {")
string(FIND "${_text}" "${_old}" _at)
string(REGEX MATCHALL "refpage_date < extern_date" _found "${_text}")
list(LENGTH _found _count)
if (_at EQUAL -1 OR NOT _count EQUAL 1)
    message(FATAL_ERROR "scripts/min_messages.cmake: the Min-API's c74_min_doc.h has changed, look whether this is still needed")
endif ()
string(REPLACE "${_old}" "(void)refpage_date; (void)extern_date;   // TapTools: never over a page that exists\n        if (!refpage_file) {" _text "${_text}")
string(APPEND _text "\n#define TAP_MIN_DOCS_KEPT // the hand-written reference pages stay\n")
file(CONFIGURE OUTPUT ${_to}/c74_min_doc.h CONTENT "${_text}" @ONLY)
set_property(DIRECTORY ${CMAKE_SOURCE_DIR} APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${_from}/c74_min_doc.h)

# The dumpout outlet (found 2026-12-22): Max answers "getdelay", "getmode" etc. through the outlet stored in the object's obex
# under "dumpout" (Max SDK: object_obex_store(x, _sym_dumpout, outlet_new(x, NULL))). Min creates such outlets but never
# stores one, so every get-query in the helps (tap.verb~, tap.colorspace, tap.route, ...) answered nothing. After Min has
# made the outlets, the last one whose description names "dumpout" is stored, without being freed by the obex (it stays
# Min's). Jitter objects are not touched: Min's Jitter path never calls create_outlets(), Jitter makes its own dumpout.
file(READ ${_from}/c74_min_impl.h _text)
set(_old "        (*outlet)->create();\n    }\n")
string(FIND "${_text}" "${_old}" _at)
if (_at EQUAL -1)
    message(FATAL_ERROR "scripts/min_messages.cmake: the Min-API's c74_min_impl.h has changed, look whether this is still needed")
endif ()
string(REPLACE "${_old}" "${_old}    for (auto outlet = m_outlets.rbegin(); outlet != m_outlets.rend(); ++outlet) { // TapTools: the dumpout
        if ((*outlet)->m_instance && (*outlet)->description().find(\"dumpout\") != string::npos) {
            max::object_obex_storeflags(maxobj(), max::gensym(\"dumpout\"),
                                        static_cast<max::t_object*>((*outlet)->m_instance), max::OBJ_FLAG_REF);
            break;
        }
    }
" _text "${_text}")
string(APPEND _text "\n#define TAP_MIN_DUMPOUT // the dumpout outlet is stored for Max's get-queries\n")
file(CONFIGURE OUTPUT ${_to}/c74_min_impl.h CONTENT "${_text}" @ONLY)
set_property(DIRECTORY ${CMAKE_SOURCE_DIR} APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${_from}/c74_min_impl.h)

# Found before the folder of the submodule, which the objects add themselves
include_directories(BEFORE ${_to})
