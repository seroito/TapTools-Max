/// @file
/// @brief      tap.path — report the paths of useful system folders.
/// @details    Port of the original (source/tap.path/tap.path.cpp, parent of dba5251), deleted in 2014
///             because its folder lookup used macOS Carbon calls. Same interface: one inlet; the
///             messages bang/home, docs, prefs, temp and startup/boot each send that folder's path out
///             of the left outlet as a message (the path is the selector, as the original's
///             outlet_anything did); right outlet dumpout. The folders are found portably in
///             tap.path_folders.h and converted with path_nameconform() to a Max-style absolute path,
///             as before. Restored for old patchers (fork only, REVIVAL.md section 10).
/// @author     Timothy Place
// SPDX-License-Identifier: BSD-3-Clause
// Copyright 2002-2026 Timothy Place.

#include "c74_min.h"
#include "tap.path_folders.h"

using namespace c74::min;
namespace mx = c74::max;

class tap_path : public object<tap_path> {
  public:
    MIN_DESCRIPTION{"Report the paths of useful system folders: home, documents, preferences, temporary "
                    "files and the startup disk."};
    MIN_TAGS{"utility"};
    MIN_AUTHOR{"Timothy Place"};
    MIN_RELATED{"absolutepath, conformpath, relativepath"};

    inlet<>  m_in{this, "(bang/home/docs/prefs/temp/startup/boot) folder to report"};
    outlet<> m_out{this, "(symbol) path of the folder"};
    outlet<> m_dump{this, "(anything) dumpout"};

    message<> bang_msg{this, "bang", "Report the home folder.",
                       MIN_FUNCTION{
                           report("home");
                           return {};
                       }};
    message<> home{this, "home", "Report the home folder of the current user.",
                   MIN_FUNCTION{
                       report("home");
                       return {};
                   }};
    message<> docs{this, "docs", "Report the Documents folder of the current user.",
                   MIN_FUNCTION{
                       report("docs");
                       return {};
                   }};
    message<> prefs{
        this, "prefs",
        "Report the preferences folder of the current user (macOS ~/Library/Preferences, Windows AppData/Roaming).",
        MIN_FUNCTION{
            report("prefs");
            return {};
        }};
    message<> temp{this, "temp", "Report the folder for temporary files.",
                   MIN_FUNCTION{
                       report("temp");
                       return {};
                   }};
    message<> startup{this, "startup", "Report the startup disk (macOS /, Windows the system drive).",
                      MIN_FUNCTION{
                          report("boot");
                          return {};
                      }};
    message<> boot{this, "boot", "Same as startup.",
                   MIN_FUNCTION{
                       report("boot");
                       return {};
                   }};

  private:
    void report(const std::string& which) {
        const std::string native =
            path_detail::folder(which, path_detail::k_this_platform, path_detail::current_environment());
        if (native.empty()) {
            cerr << "cannot find the " << which << " folder" << endl;
            return;
        }
        char conformed[mx::MAX_PATH_CHARS] = {0};
        mx::path_nameconform(const_cast<char*>(native.c_str()), conformed, mx::PATH_STYLE_MAX, mx::PATH_TYPE_ABSOLUTE);
        m_out.send(symbol(conformed));
    }
};

MIN_EXTERNAL(tap_path);
