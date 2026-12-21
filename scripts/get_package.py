#!/usr/bin/env python3
"""Put the Max package of a build together, check it and make it the current one in the build folder.

    scripts/get_package.py RUN_ID          the externals of this GitHub run (workflow "build") + help, docs, ... of its commit
    scripts/get_package.py --self-test

The current package is always in the same place (user, 2026-12-17; as in LitterPower and JamomaCore):

    build/ci-package/TapTools-Max          copy this folder into "Max 9/Packages" (move the old one away first)
    build/ci-package/STATUS.txt            which build it is, and that its checks passed
    build/ci-package/old/RUN_ID/           the packages before it; nothing is deleted

Made in a new temporary folder. Checks before copying: sha256 of the download against GitHub's digest and
scripts/run_checks.py PACKAGE; after copying: every file again. The current package is only moved away when the new
one has passed everything. In the package copies of help/ and patchers/ only (the sources stay as upstream has them):
windows that would open partly off a Windows screen are moved, Mac-only fonts get their Windows counterpart
(check_windows.py --fix, check_fonts.py --fix; the same rules as in the user's Jamoma057 package). The reference pages
get a date after the externals: a Min external of an older build rewrites a page older than itself when Max loads it.
Windows only. Needs gh (logged in) and the commit of the build in the local repository.
"""
import argparse
import filecmp
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'seroito/TapTools-Max'
NAME, ARTIFACT = 'TapTools-Max', 'taptools-windows'
BASE = os.path.join(ROOT, 'build', 'ci-package')
PARTS = (NAME, 'STATUS.txt')
FROM_COMMIT = ['help', 'docs', 'patchers', 'init', 'java-classes', 'javascript', 'media', 'icon.png', 'LICENSE', 'README.md']


def files(top):
    return {os.path.relpath(os.path.join(d, f), top) for d, _, fs in os.walk(top) for f in fs}


def differences(a, b):
    """Names of files missing on one side or with other contents."""
    fa, fb = files(a), files(b)
    return sorted(fa ^ fb) + [f for f in sorted(fa & fb)
                              if not filecmp.cmp(os.path.join(a, f), os.path.join(b, f), shallow=False)]


def output(*args):
    return subprocess.run(args, check=True, capture_output=True).stdout


def gh(path):
    return output('gh', 'api', 'repos/%s/actions/%s' % (REPO, path))


def package_info(template, tag):
    """package-info.json as the Min-API's CMake scripts make it from the .in file."""
    numbers = re.findall(r'\d+', tag)[:3]
    for key, value in zip(('C74_PACKAGE_NAME', 'GIT_VERSION_MAJ', 'GIT_VERSION_MIN', 'GIT_VERSION_SUB'), [NAME] + numbers):
        template = template.replace('@%s@' % key, value)
    if '@' in template:
        sys.exit('package-info.json.in has a field this script does not know')
    json.loads(template)
    return template


def current_run(base):
    """The run number in STATUS.txt, or None without a current package."""
    if not any(os.path.lexists(os.path.join(base, p)) for p in PARTS):
        return None
    try:
        with open(os.path.join(base, 'STATUS.txt'), encoding='utf-8') as f:
            return re.search(r'\brun (\d+)', f.read()).group(1)
    except (OSError, AttributeError):
        sys.exit('%s: a package without a readable STATUS.txt; nothing done' % base)


def place(new, base, status):
    """Make the checked package in `new` the current one; the one before goes to old/RUN_ID."""
    old = current_run(base)
    keep = os.path.join(base, 'old', old) if old else None
    if keep and os.path.exists(keep):
        sys.exit('exists already, nothing done: ' + keep)
    os.makedirs(base, exist_ok=True)
    incoming = tempfile.mkdtemp(prefix='incoming-', dir=base)
    try:
        shutil.copytree(new, incoming, dirs_exist_ok=True)
        bad = differences(new, incoming)
        if bad:
            sys.exit('damaged copy in %s: %s' % (base, ', '.join(bad[:10])))
        with open(os.path.join(incoming, 'STATUS.txt'), 'w', encoding='utf-8') as f:
            f.write(status + '\n')
        if keep:
            os.makedirs(keep)
            for p in PARTS:
                if os.path.lexists(os.path.join(base, p)):
                    os.rename(os.path.join(base, p), os.path.join(keep, p))
        for p in PARTS:
            os.rename(os.path.join(incoming, p), os.path.join(base, p))
    finally:
        shutil.rmtree(incoming)


def pages_older(pkg):
    """Reference pages older than the newest external: a Min external writes such a page anew when Max loads it
    (the Min-API's doc_update(); fixed in our builds since 7adf24a, but the externals of older runs still do it)."""
    ext, docs = os.path.join(pkg, 'externals'), os.path.join(pkg, 'docs')
    if not os.path.isdir(ext) or not os.path.isdir(docs):
        return []
    newest = max([os.path.getmtime(os.path.join(ext, f)) for f in os.listdir(ext)] or [0.0])
    return sorted(f for f in os.listdir(docs) if f.endswith('.maxref.xml') and os.path.getmtime(os.path.join(docs, f)) <= newest)


def pages_after_externals(pkg):
    """Give every reference page a date after the newest external. Windows keeps a file's date when it copies it, so
    the pages stay newer in Max's Packages folder too (2026-12-21: 11 pages of the user's Max 9 had been overwritten)."""
    ext = os.path.join(pkg, 'externals')
    newest = max([os.path.getmtime(os.path.join(ext, f)) for f in os.listdir(ext)] or [0.0])
    when = max(time.time(), newest + 60.0)
    for f in pages_older(pkg):
        os.utime(os.path.join(pkg, 'docs', f), (when, when))


def get(run):
    if current_run(BASE) == str(run):
        sys.exit('run %d is the current package already, nothing done' % run)
    info = json.loads(gh('runs/%d' % run))
    if info['conclusion'] != 'success':
        sys.exit('run %d: %s' % (run, info['conclusion'] or info['status']))
    found = [a for a in json.loads(gh('runs/%d/artifacts' % run))['artifacts'] if a['name'] == ARTIFACT]
    if len(found) != 1 or not found[0].get('digest'):
        sys.exit('run %d: no %s artifact with a digest' % (run, ARTIFACT))
    data = gh('artifacts/%d/zip' % found[0]['id'])
    if 'sha256:' + hashlib.sha256(data).hexdigest() != found[0]['digest']:
        sys.exit('checksum differs from GitHub\'s; download again')
    commit = info['head_sha']
    with tempfile.TemporaryDirectory() as tmp:
        new = os.path.join(tmp, 'new')
        pkg = os.path.join(new, NAME)
        there = output('git', '-C', ROOT, 'ls-tree', '--name-only', commit).decode().split('\n')
        tar = output('git', '-C', ROOT, 'archive', commit, *[p for p in FROM_COMMIT if p in there])     # older commits have fewer
        tarfile.open(fileobj=io.BytesIO(tar)).extractall(pkg, filter='data')
        zipfile.ZipFile(io.BytesIO(data)).extractall(os.path.join(pkg, 'externals'))
        template = output('git', '-C', ROOT, 'show', commit + ':package-info.json.in').decode()
        tag = output('git', '-C', ROOT, 'describe', '--tags', '--abbrev=0', '--match', 'v[0-9]*', commit).decode()
        with open(os.path.join(pkg, 'package-info.json'), 'w', encoding='utf-8') as f:
            f.write(package_info(template, tag))
        for fix in ('check_windows.py', 'check_fonts.py'):
            for part in ('help', 'patchers'):
                subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'scripts', fix), '--fix', os.path.join(pkg, part)],
                               stdout=subprocess.DEVNULL)      # run_checks.py below judges the result
        pages_after_externals(pkg)
        if pages_older(pkg):
            sys.exit('reference pages older than the externals: %s' % ', '.join(pages_older(pkg)[:5]))
        if subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'scripts', 'run_checks.py'), pkg]).returncode:
            sys.exit('the checks of the package found problems; the current package stays')
        count = len(os.listdir(os.path.join(pkg, 'externals')))
        status = 'READY: run %d, commit %s, %d Windows externals, all checks passed, downloaded %s' % (
            run, commit[:7], count, time.strftime('%Y-%m-%d'))
        place(new, BASE, status)
    print('%s\n%s' % (os.path.join(BASE, NAME), status))


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        for d, text in (('a', 'one'), ('b', 'one'), ('c', 'two'), ('d', 'one')):
            os.mkdir(os.path.join(tmp, d))
            with open(os.path.join(tmp, d, 'f'), 'w') as f:
                f.write(text)
        with open(os.path.join(tmp, 'd', 'g'), 'w'):
            pass
        got = [differences(os.path.join(tmp, 'a'), os.path.join(tmp, x)) for x in 'bcd']
        # Two builds one after the other: the first one ends up in old/, the second one is current
        base = os.path.join(tmp, 'ci-package')
        for run in (111, 222):
            new = os.path.join(tmp, 'new%d' % run)
            os.makedirs(os.path.join(new, NAME))
            with open(os.path.join(new, NAME, 'x'), 'w') as f:
                f.write(str(run))
            place(new, base, 'READY: run %d, test' % run)
        # pages older than the externals (as git archive and the artifact give them) are found, and get a later date
        pkg = os.path.join(tmp, 'pkg')
        for part, name, when in (('docs', 'tap.a~.maxref.xml', 1000.0), ('externals', 'tap.a~.mxe64', 2000.0)):
            os.makedirs(os.path.join(pkg, part))
            with open(os.path.join(pkg, part, name), 'w'):
                pass
            os.utime(os.path.join(pkg, part, name), (when, when))
        dates = [pages_older(pkg)]
        pages_after_externals(pkg)
        dates.append(pages_older(pkg))
        seen = {}
        for name in sorted(files(base)):
            with open(os.path.join(base, name)) as f:
                seen[name.replace(os.sep, '/')] = f.read()[:15]
    want = {NAME + '/x': '222', 'STATUS.txt': 'READY: run 222,', 'old/111/%s/x' % NAME: '111', 'old/111/STATUS.txt': 'READY: run 111,'}
    info = package_info('{"name": "@C74_PACKAGE_NAME@", "version": "@GIT_VERSION_MAJ@.@GIT_VERSION_MIN@.@GIT_VERSION_SUB@"}', 'v4.0.1-beta.3')
    ok = (got == [[], ['f'], ['g']] and seen == want and json.loads(info) == {'name': NAME, 'version': '4.0.1'}
          and dates == [['tap.a~.maxref.xml'], []])
    print('self-test: ' + ('ok' if ok else 'FAILED %r %r %r %r' % (got, seen, info, dates)))
    return 0 if ok else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('run', type=int, nargs='?')
    parser.add_argument('--self-test', action='store_true')
    options = parser.parse_args()
    if options.self_test:
        sys.exit(self_test())
    if not options.run:
        parser.error('RUN_ID is needed')
    get(options.run)
