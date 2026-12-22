# Copyright 1999-2026 Timothy Place. Distributed under the New BSD License.

cmake_minimum_required(VERSION 3.19)

set(C74_MIN_API_DIR ${CMAKE_CURRENT_SOURCE_DIR}/../../min-api)
include(${C74_MIN_API_DIR}/script/min-pretarget.cmake)

#############################################################
# MAX EXTERNAL
#############################################################

include_directories("${C74_INCLUDES}")
# The portable DSP kernel (header-only), pinned as the submodules/taptools submodule.
include_directories("${TAPTOOLS_KERNEL_DIR}/include")

set(SOURCES
    ${PROJECT_NAME}.cpp
    ${TAPTOOLS_KERNEL_DIR}/include/taptools/conv_engine.h
)

add_library(
    ${PROJECT_NAME}
    MODULE
    ${SOURCES}
)

include(${C74_MIN_API_DIR}/script/min-posttarget.cmake)

# Catch-based unit tests (tap.convolve_tilde_test.cpp, run via ctest). The mock kernel has none of the buffer~ API
# buffer_reference calls; the test file brings its own stand-ins for those functions (no buffer~ behind them), which is
# enough to build the object and test what it does while it is made (2026-12-22: it crashed Max 9 there).
include(${C74_MIN_API_DIR}/test/min-object-unittest.cmake)

# The spectral kernel pulls its FFT from the shared DspTap library (tap::dsp): link the Ooura static
# lib into the external, and into the min-test target when present. (These need C++20 for DspTap's
# fft.h; the root sets C++20 on every object + test target centrally.)
target_link_libraries(${PROJECT_NAME} PRIVATE tap::dsp)
if (TARGET ${PROJECT_NAME}_test)
    target_link_libraries(${PROJECT_NAME}_test PUBLIC tap::dsp)
endif ()
