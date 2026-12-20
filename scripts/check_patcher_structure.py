#!/usr/bin/env python3
"""Check that edited patchers are still whole: valid JSON, unique box ids, every cord between boxes of its
own (sub)patcher, no umenu item number sent as a target name, no visible text drawn behind a panel.

Usage:  check_patcher_structure.py [--known FILE] FILE_OR_DIR...
        check_patcher_structure.py --self-test

Run it after editing .maxpat/.maxhelp files as text. Written after a cord meant for a help patch's top
level landed in a nested subpatcher (the first "lines" in a file can belong to a subpatcher; the top-level
list is the last one). Also flags a umenu's left outlet (the item number) wired into "prepend target":
jcom.send~/jcom.receive~ help sent "target 0" instead of the module name (user test 3, 2026-12-10); the
name comes out of the middle outlet. Text behind a panel (2026-12-20, oldbus): Max 9 draws a box later in the
list further back (644 of 644 texts on a panel come before it in Max 9's own helps), and the "background" layer
behind all others; in all of Max 9's own files 1620 texts on a panel come before it and 53 after (see-through
panels, or wiring covered on purpose in devices: list such places in the known file); a converter that reversed the list hid the title and start/stop of smooth-biquad~'s help. Exit status 1 when something is wrong that FILE (port-tools/known/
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
    hidden_behind_panel(patcher, where, problems)
    for b in patcher.get('boxes', []):
        if 'patcher' in b['box']:
            check(b['box']['patcher'], where + ' > ' + b['box'].get('text', b['box']['id']), problems)


TEXT_CLASSES = ('comment', 'message', 'newobj', 'number', 'flonum', 'textbutton', 'umenu', 'live.comment')


def hidden_behind_panel(patcher, where, problems):
    """A visible text box inside an opaque panel that Max draws in front of it."""
    boxes = [b['box'] for b in patcher.get('boxes', [])]

    def inside(outer, inner):
        (x, y, w, h), (a, b, c, d) = outer[:4], inner[:4]
        return a >= x - 1 and b >= y - 1 and a + c <= x + w + 1 and b + d <= y + h + 1

    for i, p in enumerate(boxes):
        colour = p.get('bgcolor') or p.get('bgfillcolor') or [0, 0, 0, 1]
        if (p.get('maxclass') != 'panel' or p.get('hidden') or 'patching_rect' not in p
                or (isinstance(colour, list) and len(colour) == 4 and colour[3] == 0)):
            continue
        for j, t in enumerate(boxes):
            if j == i or t.get('maxclass') not in TEXT_CLASSES or t.get('hidden') or 'patching_rect' not in t:
                continue
            pb, tb = bool(p.get('background')), bool(t.get('background'))
            if ((tb and not pb) or (tb == pb and i < j)) and inside(p['patching_rect'], t['patching_rect']):
                problems.append('%s: %s %s "%s" is drawn behind panel %s' % (
                    where, t['maxclass'], t.get('id'), str(t.get('text', ''))[:40], p.get('id')))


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
    panel = {'id': 'p', 'maxclass': 'panel', 'patching_rect': [0, 0, 100, 100]}
    text = {'id': 't', 'maxclass': 'comment', 'text': 'title', 'patching_rect': [10, 10, 50, 20]}
    cases += [({'boxes': [{'box': text}, {'box': panel}]}, 0),                       # text first: in front (as Max 9 saves it)
              ({'boxes': [{'box': panel}, {'box': text}]}, 1),                       # panel first: the text is hidden
              ({'boxes': [{'box': dict(panel, background=1)}, {'box': text}]}, 0),   # background panel: always behind
              ({'boxes': [{'box': text}, {'box': dict(panel, background=0)}, {'box': dict(text, id='u', background=1)}]}, 1),
              ({'boxes': [{'box': dict(panel, bgcolor=[1, 1, 1, 0])}, {'box': text}]}, 0),   # see-through panel
              ({'boxes': [{'box': panel}, {'box': dict(text, hidden=1)}]}, 0),       # hidden when locked
              ({'boxes': [{'box': panel}, {'box': dict(text, patching_rect=[90, 90, 50, 20])}]}, 0)]   # only partly on it
    import tempfile
    with tempfile.TemporaryDirectory() as d:          # a .maxpat that is JSON but no patcher is skipped, not a crash
        open(os.path.join(d, 'presets.maxpat'), 'w').write('{"preset_data": []}')
        sys.argv[1:] = [d]
        cases_run = main()
    bad = 0 if cases_run == 0 else 1
    if bad:
        print('self-test: a JSON file without "patcher" was not skipped')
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
            if not isinstance(doc, dict) or 'patcher' not in doc:
                continue                    # JSON but no patcher (e.g. preset data saved as .maxpat)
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
