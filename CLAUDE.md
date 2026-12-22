# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

TapTools is a collection of Max/MSP externals (roots back to 1999), revived in 2026 off a dead
toolchain (old Jamoma C++ library, Ruby/Xcode build, Travis CI, Intel-only binaries) onto a modern
one (Min SDK + CMake + GitHub Actions). The bulk of the port is done and consolidated on `main`:
Tiers 1–3, infrastructure, and all 5 Jitter objects. **`REVIVAL.md` is the authoritative roadmap** —
read it for the per-object status, the tier plan (Tier 1 utility → Tier 2 simple DSP → Tier 3
complex DSP → Jitter), the remaining frontiers (the spectral resurrection candidates —
`tap.vocoder~`/`tap.nr~`/`tap.spectra~` — and runtime validation in Max), and the rationale behind
the decisions below. Keep its
progress log current as objects land.

## Repo layout & branches

This is the **TapTools-Max** repository — the Max/MSP wrapper package. The portable DSP kernel
now lives in its **own repository** (`tap/taptools`, the TapTools library), pinned here as the
`submodules/taptools` submodule — the AmbiTap / AmbiTap-Max split. `main` is the consolidated
modern package; the legacy Jamoma-era tree has been pruned. What matters here:

- **`submodules/taptools/`** — the portable DSP library (header-only, plain C++, no Max/Min
  dependency), pinned as a submodule: one self-contained header per object under
  `submodules/taptools/include/taptools/`, in the `tap::tools` namespace, plus the kernel's own
  Catch2 tests, render tools, C ABI, notebooks, and benchmarks. It is a standalone CMake project
  with its own CI; develop the DSP there (or against a sibling checkout via `TAPTOOLS_KERNEL_DIR`).
  See `submodules/taptools/README.md`. Most externals consume only the kernel headers, but some
  also link `tap::dsp` — the shared DspTap primitives (real FFT, YIN, PSOLA, phase vocoder),
  pinned at the kernel's own nested `submodules/dsptap`: the spectral trio
  (`tap.convolve~`/`tap.nr~`/`tap.spectra~`) and `tap.tune~`. The root `CMakeLists.txt` exposes
  that target and those objects (and their min-tests) link it. The root also forces
  C++20 on every object and test target centrally (Min otherwise pins C++17).
- **`source/projects/<name>/`** — the Min-based externals (one folder per object: a `.cpp` + a
  `CMakeLists.txt`), thin wrappers over the kernel headers where the DSP has been extracted.
- **`source/min-api/`** — the Min SDK submodule.
- **`scripts/extract-kernel-repo.sh`** — the git-filter-repo recipe used to carve the kernel out
  of this repo's history into `tap/taptools`; kept for provenance (runs against pre-split history).

The historical material lives on branches, not in the working tree:

- **`legacy`** (and `windows`) — the original Jamoma-era source (`Core/`, `build.rb`, the old
  `tap.*` wrappers, etc.). Use it as a *behavioral reference* to recover the exact DSP a Jamoma
  object wrapped — `git show legacy:source/tap.NAME~/tap.NAME~.cpp`.
- **`taptools-min`** — an archived 2016–2019 Cycling '74 Min port (deleted upstream; preserved
  here). Independent history. Source of `tap.sustain~` and several prototypes — see `REVIVAL.md` §8.

## Porting philosophy (non-obvious, load-bearing)

- **Jamoma is cut.** Reimplement each object's DSP/logic directly. Do not reintroduce a dependency
  on Jamoma or any other dead library.
- **Min is a thin wrapper only.** Use `min-api` (`#include "c74_min.h"`) for the Max plumbing —
  inlets/outlets, attributes, messages, the perform loop. Write **all DSP as plain portable C++**
  with **no dependency on `min-lib`** (min-lib is the under-maintained piece; keeping DSP portable
  makes the wrapper a small swappable shim). Substantial DSP belongs in a **kernel header** in the
  kernel repo (`submodules/taptools/include/taptools/<name>.h`, namespace `tap::tools`, C++ stdlib
  only) with the wrapper `.cpp` doing only Min glue — a growing set of objects follow this today
  (see `REVIVAL.md` for the current list).
  New/changed DSP is committed in the kernel repo, then the submodule pin is bumped here. Within
  `source/projects/`, no shared global lookup tables — each object is self-contained; sharing
  between kernels is allowed (and encouraged) inside the kernel repo.
- **Port faithfully.** Match the original Jamoma object's behavior, including magic constants (e.g.
  `tap.dcblock~` keeps `R = 0.9997` from Jamoma's `TTDCBlock`). Document the provenance in a comment.
- **C++20** everywhere.
- Targets: **macOS universal (arm64 + x86_64)** and **Windows x64**. The old binaries were
  Intel-only and ran on nothing modern — never ship a non-universal macOS build.
- **Minimum macOS is 11.0** (tracking Max 9; also required by `std::filesystem`). It's set globally
  via a `-mmacosx-version-min=11.0` compile/link flag in the root `CMakeLists.txt`, because Min's
  `min-pretarget.cmake` force-pins `CMAKE_OSX_DEPLOYMENT_TARGET` to 10.11 and CMake has no per-target
  deployment property. `max_version_min` is `9.0`.

## Build

Requires the `min-api` submodule. After cloning or pulling:

```sh
git submodule update --init --recursive
```

macOS (universal by default — the root `CMakeLists.txt` forces `arm64;x86_64`):

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
```

Windows:

```sh
cmake -S . -B build -A x64
cmake --build build --config Release
```

- Built externals land in **`externals/`** (`*.mxo` on macOS, `*.mxe64` on Windows) — gitignored.
- The root `CMakeLists.txt` auto-discovers every folder under `source/projects/` that has a
  `CMakeLists.txt` (via `SUBDIRLIST`) and builds it. Adding an object is just adding a folder; no
  central list to edit.
- `package-info.json` is generated from `package-info.json.in` by the Min package machinery and is
  gitignored — edit the `.in`, not the output.
- A local `_build/` directory may exist from prior runs; CI and `.gitignore` standardize on `build/`.
- The externals find the kernel headers via `TAPTOOLS_KERNEL_DIR` (defaults to the pinned
  `submodules/taptools` submodule; override with `-DTAPTOOLS_KERNEL_DIR=/path/to/kernel` to build
  against a sibling dev checkout). Run `git submodule update --init --recursive` after cloning. The
  kernel also builds/tests standalone in its own repo (`cmake -S submodules/taptools -B build-kernel
  && ctest --test-dir build-kernel`), and has its own CI there.

CI (`.github/workflows/build.yml`) checks out submodules recursively, builds Windows on every push (in this
fork macOS only when started by hand with "Also build for macOS", user 2026-12-16), and **fails the macOS job if any `.mxo` is not universal** (checked with `lipo`). DSP
correctness is gated by the kernel repo's own CI, not here. A style workflow additionally gates
**clang-format and clang-tidy** on `source/projects/` (plus a drift check that `.clang-format` /
`.clang-tidy` / `.pre-commit-config.yaml` match the canonical taphouse copies — never hand-edit
those). Run `pre-commit install` once per clone so commits format themselves; on Claude Code web
the checked-in SessionStart hook (`.claude/hooks/session-start.sh`) initializes submodules and
installs the hook automatically. Note clang-tidy compiles with a *clang* front end: wrapper code
that GCC's mock-kernel test build accepts can still fail there (e.g. ambiguous Min `attribute`
conversions), so treat tidy as a second compiler.

## Adding / porting an object

1. Create `source/projects/tap.NAME/` containing `tap.NAME.cpp` and a `CMakeLists.txt`. Copy the
   `CMakeLists.txt` from an existing port (e.g. `source/projects/tap.dcblock_tilde/`) — it is pure
   boilerplate. **C++20 is set for every object and test target centrally** in the root
   `CMakeLists.txt` (which re-forces it after `add_subdirectory`, since Min's posttarget and the
   unit-test harness both pin C++17), so no per-object `CXX_STANDARD` override is needed.
2. **Tilde (`~`) objects:** name the folder *and* the `.cpp` with the `_tilde` suffix — e.g.
   `source/projects/tap.dcblock_tilde/tap.dcblock_tilde.cpp`. The SDK's `max-pretarget.cmake` maps
   `_tilde` → `~` in the output binary name, so it still loads in Max as `tap.dcblock~`. The Max-side
   class name passed to `MIN_EXTERNAL`, and the `docs/`/`help/` filenames, keep the literal `~`.
3. Ship the full vertical slice, not just the binary: add a reference page
   `docs/tap.NAME.maxref.xml` and a help patcher `help/tap.NAME.maxhelp`. Port these from the legacy
   package where they exist. The repo root is the Max package (`externals/`, `docs/`, `help/`,
   generated `package-info.json`).

### Min object idioms

See `source/projects/tap.dcblock_tilde/tap.dcblock_tilde.cpp` for the canonical small DSP object.
The shape: a class deriving `object<T>` (and `sample_operator<ins, outs>` for per-sample DSP, or
`sample_operator<0, 1>` for generators); `MIN_DESCRIPTION/TAGS/AUTHOR/RELATED` metadata; `inlet<>` /
`outlet<>` members; `attribute<>` for state (e.g. `bypass`, `mute`); `message<>` for commands (e.g.
`clear`); the DSP in `sample operator()(...)`; and a final `MIN_EXTERNAL(classname);`. Multichannel
is handled by users wrapping the object in `mc.` — objects stay single-channel.

## Testing

Two test layers:

**Kernel tests** (in the kernel repo, `submodules/taptools/tests/`) — plain Catch2 (FetchContent),
no Max/min-api/mock kernel. They drive the kernel headers directly and run via `ctest` in the
kernel repo's own CI. DSP correctness tests belong there, at full C++ (no mock-harness constraints).

**Wrapper tests** (min-api harness) — for Min-level behavior (attribute defaults, clamping,
message plumbing). To add tests to an object, drop a
`tap.NAME_test.cpp` next to its source and add this line to the object's `CMakeLists.txt` (after the
`min-posttarget` include):

```cmake
include(${C74_MIN_API_DIR}/test/min-object-unittest.cmake)
```

The test file does `#include "c74_min_unittest.h"` then `#include "tap.NAME.cpp"`, and uses
`test_wrapper<classname>` to instantiate the object (call `ext_main(nullptr)` once per scenario). The
canonical example is `source/projects/tap.sift_tilde/tap.sift_tilde_test.cpp`. Tests build against a
mock kernel and run via `ctest --test-dir build`; **CI runs `ctest` on Windows and macOS**. The harness pins the
test target to C++17, but the root re-forces C++20 on it (as on every object), so tests may use
C++20 features.

Beyond unit tests, "tested" still also means: builds on both platforms, the macOS binary is
universal (enforced in CI via `lipo`), and it loads/behaves correctly in Max against its help patcher
— the DSP objects in particular still need runtime validation in Max.

For that in-Max validation there is now a **runtime-test harness** under `runtime-tests/`:
Cycling '74's [`max-test`](https://github.com/Cycling74/max-test) (vendored as a submodule) plus our
own `*.maxtest.maxpat` patchers in `runtime-tests/patchers/` (generate starters with
`runtime-tests/make_maxtest.py`). Unlike the Catch tests (mock kernel), these load the real objects
in Max and assert on actual behavior via `test.assert`/`test.sample~`/`test.terminate`, automatable
over OSC with the bundled Ruby runner. It requires a **licensed Max install**, so it's a local on-Mac
gate, not CI. See `runtime-tests/README.md`.

## This fork (seroito/TapTools-Max, branch `dev`)

This clone is the user's fork. It serves the user's old Max 4-era patchers (TapTools 1.x/2.x),
worked on in a separate old-patcher project (oldbus): objects those patchers still use come back
here. All TapTools work for them happens in this repository.

- **Push only to `origin` (the fork).** Never to `upstream` (tap/TapTools-Max), never into the
  kernel submodule. Nothing here is proposed upstream.
- **Follow only `upstream/main`** (user's decision, 2026-12-04). When it moves: `git fetch upstream`,
  merge `upstream/main` into `dev`, let CI build. The other upstream branches are not forked or
  built: on 2026-12-04 every 2026 branch was found fully contained in `main` (each file version they
  produce is in `main`'s history), and `windows` (2016 jamoma2/AppVeyor experiment with
  `tap.fourpole~` and `tap.rotate`) and `legacy` hold nothing `main` has not ported.
- **What and why:** `REVIVAL.md` §10 — restored objects (table), §10.1 help fixes, §10.2 what the
  user tests in Max 9, §10.3 what is still missing and the way for each. Keep it current with every
  change; it is the handoff between sessions.
- **"prepare for restart"** (user, 2026-12-17, as in LitterPower, Jamoma and ag.granular):
  1. Tools: useful scripts from the scratchpad go into `scripts/` (local-only ones into `build/local/`); every solved problem has a check.
  2. Knowledge: problems and solutions into REVIVAL.md §10, lasting facts into this file; the current state only into
     `notes/restart-prompt.md`, "State now" (at most 12 lines; mid-task: the last step done and the exact next step). Memory updated.
  3. `python3 scripts/check_restart_prompt.py` (exit code 0; also in `run_checks.py` and CI).
  4. Git: list what is not committed or pushed. Commit and push only if the user says so (e.g. "prepare for restart, commit and push");
     otherwise the changes stay in the working tree, which survives a reboot, and "State now" names them. A push stops a running build.
  5. List running CI runs and background tasks (a reboot ends the local ones; start no long ones now, wait for none) and packages the user
     still needs. Move what is needed out of the scratchpad.
  6. Put the whole content of `notes/restart-prompt.md` into the reply text itself, in a fenced code block, ready to paste. Never only
     through a tool (`cat`, Read): tool output is not shown to the user (the prompt was missed twice, 2026-12-22).
- **"save state"**: steps 1-3 only, nothing printed. Claude also does it on its own when the conversation gets long or before a risky step.
- **Package layout** (beyond upstream): abstractions in `patchers/`, old-name mappings in
  `init/taptools-objectmappings.txt`, Java classes for `mxj` in `java-classes/`, `js`/`jsui` scripts in
  `javascript/` (tested without Max by `scripts/check_jsui.py`, needs node; its sketch stand-in has the names of Max 9's sketch,
  the originals in `scripts/known/jsui-original/` must fail), pictures they load in `media/` (PNG or TIFF: Max 9 cannot read PICT).
- **Inventory:** `python3 scripts/legacy-inventory/tap_inventory.py "<DATA>/DATA/DEV/MAX/projects/_!weitermachen"`
  lists every `tap.*` box in the old patchers as HAVE / MAPPED / LOCAL / MISSING. It only reads them;
  the old patchers are never changed from here (replacing objects inside them is oldbus work).
- **All checks and tests in one command** (2026-12-17): `python3 scripts/run_checks.py` before every push (in the background: it also
  builds and runs every unit test with AddressSanitizer, Linux, in `build/local/asan`; `--quick` without them); CI runs the same
  (`fork-checks.yml`, a file of the fork). At the start of a session also `scripts/check_injection.py --claude`. A finding is either fixed
  or goes with its reason into `scripts/known/`. A new check goes into the list in `run_checks.py`.
  Externals and tests are built with a corrected copy of the Min-API's headers (`scripts/min_messages.cmake`, included by the root CMakeLists.txt):
  a queue that lost scheduler messages. If it stops after a Min-API update, look whether Min has corrected it.
  The memory checks use a copy of the Min-API's test clock with two faults corrected (`scripts/mock_clock.cmake`); CI's Windows unit tests use
  the original, which can rarely abort a test of an object with a timer.
  - Shared by all the user's Max projects, keep the copies the same: check_injection, check_workflow, check_links, check_method_types,
    patcher_text, patcher_design, check_cli, check_windows, check_fonts, check_media_refs (JamomaCore `port-tools/`); check_argc, check_alloc_pairs,
    check_patcher_structure (the fuller ones of LitterPower `tools/`).
  - This project's own: `check_min_args.py` (a Min message that reads a value that may not have been sent, a timer that is not stopped; also in JamomaMax3), `check_package.py` (help, reference
    page and unit test per object; tap.* boxes and files that do not exist; `known/package.known`), `check_java.py` (below).
  - `style.yml` is upstream's and stays as it is. After a merge from upstream pin changed actions again.
  - Not taken over: the look and layout checks of the user's own packages (light style, package layout, bent cords): this package has upstream's look.
    But every text must be readable in every Max 9 theme (user, 2026-12-18): `fix_help_contrast.py` (check without `--write`, in `run_checks.py`;
    themes in `scripts/known/max9-themes.json`). The user's Max shows dark-lazurite (its preferences also hold `followlivetheme 1`; not follow-live).
- **Package for the user** (2026-12-17): `python3 scripts/get_package.py RUN` puts the externals of a green "build" run together with the help,
  docs etc. of its commit, checks it and makes it the current one: always `build/ci-package/TapTools-Max`, `STATUS.txt` beside it names
  the build, the ones before are in `build/ci-package/old/<run>`. Windows off the screen and Mac-only fonts are corrected in this copy only.
  Other local builds are in `build/local/`. The user must move the old package out of Max's `Packages` before copying: on 2026-12-09 the new
  one was merged into the old one and 98 of 103 externals stayed old.
- **Test case workbook = the centre of the user tests** (2026-12-17, as for Jamoma057 and LitterPower): `build/local/testcases/test-cases-taptools.ods`
  (gitignored, never commit: tester names). One row per behaviour, one build number (CI run) per row; a retest replaces the older row. TU = the user's
  findings, T1 = test 1, BL = backlog. The user fills Actual result, Status, Test date; the .ods is then the master: change it only after the user has
  saved and closed it: copy it into `old/`, remove it (the tool refuses to overwrite), `make_test_cases.py --merge old/COPY.ods` beside it (its `CURRENT` = the run to test), then the four checks below. Layout
  as in the user's other projects (user, 2026-12-17), the Jamoma057 workbook is the model: first row and first two columns fixed, the same columns,
  widths, colours, dropdowns and Overview sheet; about 10 empty TU rows; a retest goes into the Notes of the same row. Checks after every rebuild:
  `check_clean.py OLD NEW`, `check_layout.py FILE JAMOMA_FILE` (same layout; JAMOMA_FILE = JamomaCore's `build/local/testcases/test-cases-jamoma057.ods`, not a backup there), `check_rows.py FILE` (no text cut off; if one is, shorten the text),
  all beside the workbook, and JamomaCore's `port-tools/check_view.py FILE` (fixed panes). New things to test go into the table; REVIVAL §10.2 is the short list behind it.
- **Java classes** (mxj): source in `source/java/` (tests and stand-ins for Max's max.jar beside it), compiled for Java 8 into
  `java-classes/`. After a change `python3 scripts/check_java.py --write`, then without `--write`. tap_xml_sax has no source.
- **Patch tools:** `scripts/legacy-inventory/patch_tools.py` — `objects FILE...` (object classes in a
  patcher), `wiring FILE [--name NAME]` (patch cords, JSON and Max 4 patchers), `strip-electrotap SRC
  DST` (old help without the dead electrotap.com menu). Old files come from the git history
  (`git show <commit>^:<path>`); REVIVAL §10 names the commit for each object.
- **Building and testing on this Linux machine** (no Max, so externals compile but do not link):
  `cmake -S . -B <scratch>/build -G Ninja -DCMAKE_EXPORT_COMPILE_COMMANDS=ON`; wrapper tests with
  `ninja -C <scratch>/build tap.NAME_test` and `./tests/tap.NAME_test` (GCC + mock kernel); an object
  compiles with `ninja -C <scratch>/build source/projects/tap.NAME/CMakeFiles/tap.NAME.dir/tap.NAME.cpp.o`.
  The CI style versions are not installed system-wide: `python3 -m venv <scratch>/venv &&
  <scratch>/venv/bin/pip install clang-format==18.1.3 clang-tidy==18.1.8`, then `clang-format -i`
  and `clang-tidy -p <scratch>/build -header-filter='.*/source/projects/.*' <file>` as in
  `.github/workflows/style.yml`. clang-format 18 for `run_checks.py` lives in `build/local/venv` (same pip line there). The mock kernel has no Jitter and no path functions: keep such
  logic in a Max-free header and test that (see tap.jit.sum, tap.path). Windows-only code first
  compiles in CI.
- **Testing:** the user tests in Max 9 on Windows first, then macOS, with the externals from the
  fork's Build workflow artifacts. The user copies the package into Max's `Packages` folder by hand;
  only give the steps. "Builds" or "passes unit tests" is not "works in Max".
- **Old reference material:** the old TapTools releases (2.1.0 to 4.0.0-beta.3) lie unpacked in the
  oldbus project under `externals/TapToolsOldVersion/` (not versioned).
- **Private data:** never commit local paths, machine or user names (use the `<DATA>`,
  `<WINDOWS>`, `<user>` placeholders). Local hooks in `.git/hooks` check every commit and push.
