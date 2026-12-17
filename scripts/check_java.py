#!/usr/bin/env python3
"""The Java classes written in this fork: tested without Max, and the shipped .class files made from their source.

Usage:  check_java.py            compile for Java 8 with stand-ins for Max, compare with java-classes/, run the tests
        check_java.py --write    put the newly compiled classes into java-classes/ (after a change of the source)

Sources: source/java/NAME.java; tests: source/java/tests/NAME_test.java, run with the shipped class; stand-ins for
Max's max.jar: source/java/stand-ins/ (the class is the same as compiled with the real one, checked 2026-12-17).
Compared is the code (javap), not the bytes: Java versions order their tables differently. Needs a JDK of 11 to 21
(javac, javap, java). tap_xml_sax has no source, only its old classes.
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAVA = os.path.join(ROOT, 'source', 'java')
SHIPPED = os.path.join(ROOT, 'java-classes')


def run(*args):
    r = subprocess.run(args, capture_output=True, text=True, errors='replace')
    if r.returncode:
        sys.exit('%s\n%s%s' % (' '.join(args[:1]), r.stdout, r.stderr))
    return r.stdout


def code(path):
    """Members and byte code without the numbers of the constant table."""
    return [' '.join(w for w in line.split() if not w.startswith('#')) for line in run('javap', '-p', '-c', path).splitlines()]


def main(argv):
    if argv not in ([], ['--write']):
        print(__doc__)
        return 2
    missing = [t for t in ('javac', 'javap', 'java') if not shutil.which(t)]
    if missing:
        sys.exit('not installed: ' + ', '.join(missing))
    bad = 0
    sources = sorted(glob.glob(os.path.join(JAVA, '*.java')))
    with tempfile.TemporaryDirectory() as tmp:
        new, tests = os.path.join(tmp, 'new'), os.path.join(tmp, 'tests')
        os.mkdir(new)
        os.mkdir(tests)
        stand_ins = glob.glob(os.path.join(JAVA, 'stand-ins', '**', '*.java'), recursive=True)
        run('javac', '--release', '8', '-Xlint:-options', '-d', tests, *stand_ins)
        run('javac', '--release', '8', '-Xlint:-options', '-cp', tests, '-d', new, *sources)
        for name in sorted(os.listdir(new)):
            shipped = os.path.join(SHIPPED, name)
            if argv:
                shutil.copy(os.path.join(new, name), shipped)
            elif not os.path.exists(shipped) or code(shipped) != code(os.path.join(new, name)):
                print('java-classes/%s is not made from the source as it is now: check_java.py --write' % name)
                bad += 1
        for source in sources:
            name = os.path.basename(source)[:-5]
            path = os.pathsep.join([SHIPPED, tests])
            run('javac', '--release', '8', '-Xlint:-options', '-cp', path, '-d', tests, os.path.join(JAVA, 'tests', name + '_test.java'))
            print(run('java', '-cp', path, name + '_test').strip())
    print('%d sources, %d classes differ' % (len(sources), bad))
    return 1 if bad or not sources else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
