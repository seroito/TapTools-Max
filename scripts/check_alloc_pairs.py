#!/usr/bin/env python3
"""Find memory freed by a different allocator family than the one that allocated it (per file, by name).

Usage:  check_alloc_pairs.py [--known FILE] DIR... | --self-test

Families: sysmem (sysmem_newptr[clear]/resizeptr - sysmem_freeptr), getbytes (getbytes - freebytes),
getbytes16, jit (jit_getbytes - jit_freebytes), c (malloc/calloc/realloc - free), new (new - delete),
new[] (new T[n] - delete[]). On Windows each family may use another heap (Max's allocator, the
external's own CRT), so a mismatch corrupts the heap; on the old Mac builds it often went unnoticed.
Found in test 2 (2026-12-09): jcom.return freed a sysmem_newptr buffer with delete[] - Max crashed with
0xC0000374 when the suite's demo patcher opened.

Heuristic: a variable name is matched by its last component (x->foo, x.foo, foo) within one file, so
read every hit in context; a name allocated by two families in one file is reported only when freed by
a third. Exit status 1 when something is found that FILE does not list. FILE (port-tools/known/
alloc_pairs.known): one finding per line as printed, without the line number ("path: text"); # comments.
"""
import os
import re
import sys

ALLOC = re.compile(r'(\b[A-Za-z_][\w.\->\[\]]*)\s*=\s*(?:\([^;=]*?\)\s*)?'
                   r'(sysmem_newptrclear|sysmem_newptr|sysmem_resizeptr|NewPtrClear|NewPtr|jit_getbytes|getbytes16|getbytes|'
                   r'malloc|calloc|realloc|new\s*(?:\(\s*std::nothrow\s*\)\s*)?[\w:<>*\s]+?\[|new\b)')
FREE = re.compile(r'(sysmem_freeptr|DisposePtr|jit_freebytes|freebytes16|freebytes|\bfree\b|delete\s*\[\s*\]|\bdelete)'
                  r'\s*\(?\s*([A-Za-z_][\w.\->\[\]]*)')
A_KIND = {'NewPtr': 'sysmem', 'NewPtrClear': 'sysmem',     # old Mac names, Litter Power's MaxUtils.h
          'sysmem_newptr': 'sysmem', 'sysmem_newptrclear': 'sysmem', 'sysmem_resizeptr': 'sysmem',
          'getbytes': 'getbytes', 'getbytes16': 'getbytes16', 'jit_getbytes': 'jit',
          'malloc': 'c', 'calloc': 'c', 'realloc': 'c'}
F_KIND = {'DisposePtr': 'sysmem', 'sysmem_freeptr': 'sysmem', 'freebytes': 'getbytes', 'freebytes16': 'getbytes16',
          'jit_freebytes': 'jit', 'free': 'c'}


COMMENT = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"', re.S)


def code(src):
    """The source without comments and strings, with the same line numbers ("both freed it" is no call of free)."""
    return COMMENT.sub(lambda m: '""' if m.group(0)[0] == '"' else ' ' + '\n' * m.group(0).count('\n'), src)


def short(name):
    return re.sub(r'\[.*?\]', '', name).split('->')[-1].split('.')[-1]


def kind_of_alloc(a):
    if a in A_KIND:
        return A_KIND[a]
    return 'new[]' if a.endswith('[') else 'new'


def kind_of_free(f):
    f = f.replace(' ', '')
    if f in F_KIND:
        return F_KIND[f]
    return 'new[]' if f == 'delete[]' else 'new'


def check(path):
    return check_text(path, open(path, errors='replace').read())


def check_text(path, src):
    src = code(src)
    allocs = {}
    for m in ALLOC.finditer(src):
        allocs.setdefault(short(m.group(1)), set()).add(kind_of_alloc(m.group(2).strip()))
    hits = 0
    for m in FREE.finditer(src):
        var = short(m.group(2))
        fk = kind_of_free(m.group(1))
        if var in allocs and fk not in allocs[var]:
            line = src[:m.start()].count('\n') + 1
            text = '%s freed by %s, allocated by %s' % (var, m.group(1).replace(' ', ''), '/'.join(sorted(allocs[var])))
            if '%s: %s' % (path, text) in KNOWN:
                continue
            print('%s:%d: %s' % (path, line, text))
            hits += 1
    return hits


KNOWN = set()


def self_test():
    cases = [('x->buf = sysmem_newptr(4); delete[] x->buf;', 1),        # test 2: jcom.return
             ('m = new char[4]; delete m;', 1), ('m = new (std::nothrow) TTByte[n]; delete m;', 1),
             ('m = new (std::nothrow) TTByte[n]; delete[] m;', 0), ('m = new char[4]; delete[] m;', 0),
             ('d = new int[4]; // both freed d\ndelete[] d;', 0), ('o = new Thing; delete o;', 0),
             ('p = malloc(4); /* delete p */ free(p);', 0),
             ('p = (float*) NewPtr(40); free(p);', 1), ('p = (long*) NewPtrClear(40); DisposePtr((Ptr) p);', 0)]
    bad = [text for text, want in cases if check_text('self-test', text) != want]
    print('self-test: %s' % ('FAILED: %s' % bad if bad else 'passed (the hits above are expected)'))
    return 1 if bad else 0


def main():
    args = sys.argv[1:]
    if args == ['--self-test']:
        return self_test()
    if args[:1] == ['--known']:
        KNOWN.update(l.strip() for l in open(args[1], encoding='utf-8') if l.strip() and not l.startswith('#'))
        args = args[2:]
    if any(a.startswith('-') or not os.path.isdir(a) for a in args):   # no check that passes on nothing
        print(__doc__)
        return 2
    hits = 0
    for root in args or ['.']:
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in ('.git', 'build', 'libxml2', 'libsndfile')]
            for f in sorted(fn):
                if f.endswith(('.c', '.cpp', '.h', '.hpp')):
                    hits += check(os.path.join(dp, f))
    return 1 if hits else 0


if __name__ == '__main__':
    sys.exit(main())
