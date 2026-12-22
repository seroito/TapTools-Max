#!/usr/bin/env python3
"""Every check and test of this fork in one command: before each push here, and on GitHub (fork-checks.yml).

Usage:  run_checks.py              sources, helps, tools, Java classes, then all unit tests with memory checks
        run_checks.py --quick      without the unit tests (seconds)
        run_checks.py PACKAGE      only the checks of a built package (get_package.py runs these)

Prints one line per command and the output of those that fail; exit status 1 if any fails. A script in scripts/ with
a --self-test is found by itself; a new check goes into CHECKS or PACKAGE. (User, 2026-12-16: all checks, also the
security check, are used always. Pattern: LitterPower's tools/run_checks.py.) The unit tests are built in
build/local/asan (Linux, GCC, AddressSanitizer + UndefinedBehaviorSanitizer; the first build takes some minutes, so
start it in the background). At the start of a session also: check_injection.py --claude.
"""
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = ['source/projects']
CHECKS = [
    ['check_injection.py'],                                         # hidden instructions, planted commands, unpinned actions
    ['check_method_types.py', '--none-ok', 'source'],               # plain Max handlers take what Max passes
    ['check_argc.py'] + SOURCES,                                    # plain Max handlers: no argument read that was not sent
    ['check_min_args.py'] + SOURCES,                                # the same for Min's messages
    ['check_alloc_pairs.py'] + SOURCES,                             # memory is freed by the family that allocated it
    ['check_package.py'],                                           # help, reference, unit test per object; tap.* boxes
    ['check_patcher_structure.py', '--known', 'scripts/known/patcher_structure.known', 'help', 'patchers', 'runtime-tests/patchers'],      # box ids, cords, text behind panels
    ['check_media_refs.py', '--known', 'scripts/known/media_refs.known', '--paths-only', 'help'],       # no path from someone's computer
    ['check_media_refs.py', '--paths-only', 'patchers'],
    ['check_links.py', 'help', 'docs', 'patchers'],
    ['fix_help_contrast.py', 'help', 'patchers', 'runtime-tests/patchers'],    # text readable in every Max 9 theme
    ['help_fixes.py', 'help', 'patchers'],                          # no tap.help.dac~ (a 2nd dac~), pulses that stop
    ['check_java.py'],                                              # Java classes: tests, made from their source
    ['check_jsui.py'],                                              # the jsui scripts, run without Max
    ['check_workflow.py', '.github/workflows/build.yml', '.github/workflows/fork-checks.yml', '.github/workflows/style.yml'],
    ['check_restart_prompt.py'],                                    # notes/restart-prompt.md: short, its files exist, no local path
    ['check_restart_prompt.py', '--staged'],                        # the same for what git commits (CI sees only that)
    ['check_cli.py', 'scripts', 'scripts/legacy-inventory'],        # unknown options are refused
]
PACKAGE = [['check_package.py'], ['check_patcher_structure.py', '--known', os.path.join(ROOT, 'scripts', 'known', 'patcher_structure.known')], ['check_links.py'], ['check_windows.py'], ['check_fonts.py']]
BUILD = os.path.join('build', 'local', 'asan')
FLAGS = '-fsanitize=address,undefined -fno-sanitize=vptr'     # vptr: the Min-API calls its objects while they are being made


def what_failed(text):
    """The end of the output; before it the lines that name the fault (a build prints many warnings after it)."""
    lines = text.splitlines()
    at = [i for i, line in enumerate(lines) if re.search(r'\berror:|FAILED|Failed\b|undefined reference|ERROR: ', line)]
    near = sorted({j for i in at[:20] for j in range(i, min(i + 4, len(lines)))})
    return '\n'.join([lines[j][:400] for j in near] + ['...'] * bool(near)) + '\n' + text[-3000:]


def run(args, env=None):
    start = time.time()
    r = subprocess.run(args, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors='replace',
                       env=dict(os.environ, **(env or {})))
    shown = ' '.join(a for a in args if a != sys.executable and a != '-I')
    print('%s %4d s  %s' % ('ok  ' if r.returncode == 0 else 'FAIL', time.time() - start, shown[:110]), flush=True)
    if r.returncode:
        print(what_failed(r.stdout + r.stderr), flush=True)
    return r.returncode != 0


def script(args):
    return run([sys.executable, '-I', os.path.join('scripts', args[0])] + args[1:])


def self_tests():
    for name in sorted(os.listdir(os.path.join(ROOT, 'scripts'))):
        if name.endswith('.py') and name != os.path.basename(__file__):
            with open(os.path.join(ROOT, 'scripts', name), encoding='utf-8') as f:
                if "'--self-test'" in f.read().replace('"', "'"):
                    yield [name, '--self-test']


def format_check():
    """style.yml's clang-format check (version 18), so it runs before a push too (2026-12-21: a long #error line failed only in CI).
    Local: build/local/venv (python3 -m venv build/local/venv && build/local/venv/bin/pip install clang-format==18.1.3)."""
    tool = next((t for t in (os.path.join(ROOT, 'build', 'local', 'venv', 'bin', 'clang-format'), shutil.which('clang-format-18'))
                 if t and os.path.exists(t)), None)
    if not tool:
        if os.environ.get('GITHUB_ACTIONS'):
            print('skip      clang-format: style.yml runs it in CI')
            return 0
        print('FAIL      clang-format 18 not found: ' + format_check.__doc__.split('Local: ')[1].strip())
        return 1
    files = subprocess.run(['git', 'ls-files', 'source/projects/*.cpp'], cwd=ROOT, capture_output=True, text=True).stdout.split()
    return run([tool, '--dry-run', '--Werror'] + files)


def unit_tests():
    """Build and run every *_test.cpp with the memory checks; also: does every one of them run?"""
    if run(['cmake', '-S', '.', '-B', BUILD, '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Debug', '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
            '-DCMAKE_PROJECT_TapTools_INCLUDE=' + os.path.join(ROOT, 'scripts', 'mock_clock.cmake'),
            '-DCMAKE_CXX_FLAGS=%s -fno-omit-frame-pointer -D_GLIBCXX_ASSERTIONS' % FLAGS, '-DCMAKE_C_FLAGS=' + FLAGS,
            '-DCMAKE_EXE_LINKER_FLAGS=' + FLAGS, '-DCMAKE_SHARED_LINKER_FLAGS=' + FLAGS]):
        return 1
    listed = subprocess.run(['ninja', '-C', BUILD, '-t', 'targets', 'all'], cwd=ROOT, capture_output=True, text=True).stdout
    targets = sorted(set(re.findall(r'^(tap[^:/\s]*_test): phony', listed, re.M)))
    sources = [f for _, _, fs in os.walk(os.path.join(ROOT, 'source', 'projects')) for f in fs if f.endswith('_test.cpp')]
    if len(targets) != len(sources):
        print('FAIL %d test programs for %d *_test.cpp (CMakeLists.txt without min-object-unittest?)' % (len(targets), len(sources)))
        return 1
    return run(['ninja', '-C', BUILD] + targets) or run(['ctest', '--test-dir', BUILD, '-j', str(os.cpu_count() or 2), '--output-on-failure'],
                                                        {'UBSAN_OPTIONS': 'halt_on_error=1:print_stacktrace=1',
                                                         'LSAN_OPTIONS': 'suppressions=' + os.path.join(ROOT, 'scripts', 'known', 'lsan.supp')})


def main(argv):
    quick = argv == ['--quick']
    if not quick and (len(argv) > 1 or any(a.startswith('-') or not os.path.isdir(a) for a in argv)):
        print(__doc__)
        return 2
    if argv and not quick:
        results = [script(c + [os.path.abspath(argv[0])]) for c in PACKAGE]
    else:
        results = [script(c) for c in list(self_tests()) + CHECKS] + [format_check()]
        if not quick:
            results.append(unit_tests())
    print('%d commands, %d failed' % (len(results), sum(map(bool, results))))
    return 1 if any(results) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
