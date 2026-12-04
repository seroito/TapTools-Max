/// @file
/// @brief      Unit tests for tap.path's folder lookup.
/// @details    The Max path conversion (path_nameconform) is not part of the mock kernel, so these drive
///             the plain C++ lookup in tap.path_folders.h directly, for both platforms.
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2002-2026 Timothy Place.

#include "c74_min_unittest.h" // required unit-test header (defines main via Catch)
#include "tap.path_folders.h"

using path_detail::environment;
using path_detail::folder;
using path_detail::platform;

SCENARIO("tap.path finds the macOS folders the original asked FSFindFolder for") {
    environment env;
    env.home = "/Users/ann";
    env.temp = "/var/folders/xy/abc/T/";
    REQUIRE(folder("home", platform::mac, env) == "/Users/ann");
    REQUIRE(folder("docs", platform::mac, env) == "/Users/ann/Documents");
    REQUIRE(folder("prefs", platform::mac, env) == "/Users/ann/Library/Preferences");
    REQUIRE(folder("temp", platform::mac, env) == "/var/folders/xy/abc/T");
    REQUIRE(folder("boot", platform::mac, env) == "/");
}

SCENARIO("tap.path finds the corresponding Windows folders") {
    environment env;
    env.home         = "C:\\Users\\Ann";
    env.appdata      = "C:\\Users\\Ann\\AppData\\Roaming";
    env.temp         = "C:\\Users\\Ann\\AppData\\Local\\Temp\\";
    env.system_drive = "C:";
    REQUIRE(folder("home", platform::windows, env) == "C:/Users/Ann");
    REQUIRE(folder("docs", platform::windows, env) == "C:/Users/Ann/Documents");
    REQUIRE(folder("prefs", platform::windows, env) == "C:/Users/Ann/AppData/Roaming");
    REQUIRE(folder("temp", platform::windows, env) == "C:/Users/Ann/AppData/Local/Temp");
    REQUIRE(folder("boot", platform::windows, env) == "C:/");

    env.system_drive.clear();
    REQUIRE(folder("boot", platform::windows, env) == "C:/");
    env.system_drive = "D:";
    REQUIRE(folder("boot", platform::windows, env) == "D:/");
}

SCENARIO("tap.path reports nothing it cannot find") {
    const environment env;
    REQUIRE(folder("home", platform::mac, env).empty());
    REQUIRE(folder("docs", platform::windows, env).empty());
    REQUIRE(folder("prefs", platform::mac, env).empty());
    REQUIRE(folder("prefs", platform::windows, env).empty());
    REQUIRE(folder("temp", platform::mac, env).empty());
    REQUIRE(folder("getlicense", platform::mac, env).empty());
}

SCENARIO("tap.path reads the current user's values") {
    const auto env = path_detail::current_environment();
    REQUIRE_FALSE(env.temp.empty());
    const auto home = folder("home", path_detail::k_this_platform, env);
    REQUIRE_FALSE(home.empty());
    REQUIRE(home.back() != '/');
}
