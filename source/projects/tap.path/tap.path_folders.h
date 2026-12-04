/// @file
/// @brief      tap.path's folder lookup: which native folder each message reports.
/// @details    Plain C++ (no Max dependency) so it can be unit-tested; tap.path.cpp only converts the
///             result to a Max path with path_nameconform(), as the original did.
///             The original (source/tap.path/tap.path.cpp, parent of dba5251) asked macOS's Carbon
///             FSFindFolder() for the user's folders, which is why it was deleted as Mac-only. The same
///             folders are found here portably:
///               home   macOS $HOME                     Windows %USERPROFILE%
///               docs   home + /Documents (as the original built it on both)
///               prefs  macOS ~/Library/Preferences     Windows %APPDATA% (the roaming settings folder)
///               temp   std::filesystem::temp_directory_path() (macOS $TMPDIR, as FSFindFolder gave)
///               boot   macOS /                         Windows the system drive, e.g. C:/
///             Paths use / and have no trailing separator, except a root (/ or C:/).
/// @author     Timothy Place
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2002-2026 Timothy Place.

#pragma once

#include <cstdlib>
#include <filesystem>
#include <string>
#include <system_error>

namespace path_detail {

    enum class platform { mac, windows };

#ifdef _WIN32
    constexpr platform k_this_platform = platform::windows;
#else
    constexpr platform k_this_platform = platform::mac;
#endif

    /// The values the folders are derived from (UTF-8; empty when unknown).
    struct environment {
        std::string home;
        std::string appdata;
        std::string temp;
        std::string system_drive;
    };

    /// / instead of \, and no trailing separator unless the path is a root (/ or C:/).
    inline std::string tidy(std::string p) {
        for (auto& c : p) {
            if (c == '\\') {
                c = '/';
            }
        }
        while (p.size() > 1 && p.back() == '/' && !(p.size() == 3 && p[1] == ':')) {
            p.pop_back();
        }
        return p;
    }

    /// The native folder for one of tap.path's messages, or "" if it cannot be found.
    inline std::string folder(const std::string& which, platform os, const environment& env) {
        const std::string home = tidy(env.home);
        if (which == "home") {
            return home;
        }
        if (which == "docs") {
            return home.empty() ? std::string{} : home + "/Documents";
        }
        if (which == "prefs") {
            if (os == platform::windows) {
                return tidy(env.appdata);
            }
            return home.empty() ? std::string{} : home + "/Library/Preferences";
        }
        if (which == "temp") {
            return tidy(env.temp);
        }
        if (which == "boot") {
            if (os == platform::windows) {
                return tidy((env.system_drive.empty() ? std::string{"C:"} : env.system_drive) + "/");
            }
            return "/";
        }
        return {};
    }

    /// A filesystem path as a UTF-8 string with generic separators.
    inline std::string utf8(const std::filesystem::path& p) {
        const auto u = p.generic_u8string();
        return {u.begin(), u.end()};
    }

#ifdef _WIN32
    /// A Windows environment variable as UTF-8 (wide API, so non-ASCII user names survive).
    inline std::string env_utf8(const wchar_t* name) {
        wchar_t*    value  = nullptr;
        std::size_t length = 0;
        if (_wdupenv_s(&value, &length, name) != 0 || value == nullptr) {
            return {};
        }
        const std::filesystem::path p(value);
        std::free(value);
        return utf8(p);
    }
#else
    inline std::string env_utf8(const char* name) {
        const char* value = std::getenv(name); // NOLINT(concurrency-mt-unsafe): read-only lookup
        return (value == nullptr) ? std::string{} : std::string{value};
    }
#endif

    /// The current user's values.
    inline environment current_environment() {
        environment     env;
        std::error_code ec;
        const auto      temp = std::filesystem::temp_directory_path(ec);
        if (!ec) {
            env.temp = utf8(temp);
        }
#ifdef _WIN32
        env.home         = env_utf8(L"USERPROFILE");
        env.appdata      = env_utf8(L"APPDATA");
        env.system_drive = env_utf8(L"SystemDrive");
#else
        env.home = env_utf8("HOME");
#endif
        return env;
    }

} // namespace path_detail
