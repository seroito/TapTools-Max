#!/usr/bin/env python3
"""Check that edited patchers are still whole: valid JSON, unique box ids, every cord between boxes of its
own (sub)patcher, no umenu item number sent as a target name.

Usage:  check_patcher_structure.py [--known FILE] FILE_OR_DIR...
        check_patcher_structure.py --self-test

Run it after editing .maxpat/.maxhelp files as text. Written after a cord meant for a help patch's top
level landed in a nested subpatcher (the first "lines" in a file can belong to a subpatcher; the top-level
list is the last one). Also flags a umenu's left outlet (the item number) wired into "prepend target":
jcom.send~/jcom.receive~ help sent "target 0" instead of the module name (user test 3, 2026-12-10); the
name comes out of the middle outlet. Exit status 1 when something is wrong that FILE (port-tools/known/
patcher_structure.known, one problem per line as printed; # comments) does not list.
"""
import json
import os
import sys


def check(patcher, where, problems):
    ids = [b['box']['id'] for b in patcher.get('boxes', [])]
    if len(ids) != len(set(ids)):
        problems.append('%s: duplicate box ids' % where)
    known = set(ids)
    boxes = {b['box']['id']: b['box'] for b in patcher.get('boxes', [])}
    for line in patcher.get('lines', []):
        src = line['patchline']['source'][0]
        dst = line['patchline']['destination'][0]
        if src not in known or dst not in known:
            problems.append('%s: cord %s -> %s leaves this patcher' % (where, src, dst))
            continue
        if (boxes[src].get('maxclass') == 'umenu' and line['patchline']['source'][1] == 0
                and str(boxes[dst].get('text', '')).split()[:2] == ['prepend', 'target']):
            problems.append('%s: umenu %s sends its item number to "prepend target" %s (use outlet 1)'
                            % (where, src, dst))
    for b in patcher.get('boxes', []):
        if 'patcher' in b['box']:
            check(b['box']['patcher'], where + ' > ' + b['box'].get('text', b['box']['id']), problems)


def files(args):
    for a in args:
        if os.path.isdir(a):
            for dp, dn, fn in os.walk(a):
                for f in sorted(fn):
                    if f.endswith(('.maxpat', '.maxhelp')):
                        yield os.path.join(dp, f)
        else:
            yield a


def self_test():
    def patcher(ids, src, dst):
        return {'boxes': [{'box': {'id': i, 'maxclass': 'umenu' if i == 'u' else 'newobj', 'text': 'prepend target'}} for i in ids],
                'lines': [{'patchline': {'source': [src, 0], 'destination': [dst, 0]}}]}
    cases = [(patcher('ab', 'a', 'b'), 0), (patcher('aab', 'a', 'b'), 1), (patcher('ab', 'a', 'c'), 1), (patcher('ub', 'u', 'b'), 1),
             ({'boxes': [{'box': {'id': 'x', 'patcher': patcher('ab', 'c', 'b')}}]}, 1)]
    bad = 0
    for p, want in cases:
        problems = []
        check(p, 'self-test', problems)
        if len(problems) != want:
            bad += 1
            print('self-test: expected %d, got %r' % (want, problems))
    print('self-test: %d examples, %d wrong' % (len(cases), bad))
    return 1 if bad else 0


def main():
    args = sys.argv[1:]
    if args == ['--self-test']:
        return self_test()
    if not args or any(a.startswith('-') and a != '--known' for a in args):
        print(__doc__)
        return 2
    known = set()
    if args[:1] == ['--known']:
        known = {l.strip() for l in open(args[1], encoding='utf-8') if l.strip() and not l.startswith('#')}
        args = args[2:]
    bad = 0
    for path in files(args):
        problems = []
        try:
            doc = json.load(open(path, encoding='utf-8'))
            check(doc['patcher'], os.path.basename(path), problems)
        except ValueError as e:
            problems.append('%s: not valid JSON (%s)' % (os.path.basename(path), e))
        problems = [p for p in problems if p not in known]
        for p in problems:
            print(p)
        bad += bool(problems)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
