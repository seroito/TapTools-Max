#!/usr/bin/env python3
"""Which restyled helps need a look by hand? Compares each help with its original and counts what the user objected to.

Usage:  help_review.py ORIGINALS_DIR STYLED_DIR [--list N]
        help_review.py --self-test

For every NAME.maxhelp in STYLED_DIR (with an original of the same name in ORIGINALS_DIR):
  labels   a comment that sat right beside a box (in its row, at most 30 px to its right) or right above it (at most 12 px)
           in the original, and is no longer near it (user, prototype 4, 2026-12-22: tap.adsrui's R/G/B labels pulled
           away from their number boxes);
  across   shown cords that run through a box or a text that is neither their sender nor their receiver (tap.limi~:
           cords across the heading "Messages"); counted in the styled help, with the original's count beside it.
Sorted worst first; a help with no labels lost and no more cords across than its original counts as clean.
Exit status 0: it is a review aid, not a check.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rc = _load('route_cords')


def boxes(p):
    return {b['box']['id']: b['box'] for b in p.get('boxes', [])}


def rect(b):
    return [float(v) for v in b['patching_rect']]


def label_pairs(p):
    """(comment id, box id) of labels beside or above a box."""
    bs = {i: b for i, b in boxes(p).items() if not b.get('hidden')}
    pairs = set()
    for c in (b for b in bs.values() if b['maxclass'] == 'comment'):
        rc_ = rect(c)
        for b in bs.values():
            if b is c or b['maxclass'] in ('comment', 'panel'):
                continue
            r = rect(b)
            beside = abs(rc_[1] - r[1]) <= 8.0 and 0 <= rc_[0] - (r[0] + r[2]) <= 30.0
            above = 0 <= r[1] - (rc_[1] + rc_[3]) <= 12.0 and abs(rc_[0] - r[0]) <= 30.0
            if beside or above:
                pairs.add((c['id'], b['id']))
    return pairs


def near(p, ci, bi):
    bs = boxes(p)
    if ci not in bs or bi not in bs:
        return True         # gone on purpose (header, autohelp): not a label pulled away
    c, b = rect(bs[ci]), rect(bs[bi])
    beside = abs(c[1] - b[1]) <= 12.0 and -6.0 <= c[0] - (b[0] + b[2]) <= 45.0
    above = -6.0 <= b[1] - (c[1] + c[3]) <= 20.0 and abs(c[0] - b[0]) <= 45.0
    return beside or above


def across(p):
    bs = {i: b for i, b in boxes(p).items() if not b.get('hidden')}
    n = 0
    for l in (x['patchline'] for x in p.get('lines', [])):
        if l.get('hidden') or l['source'][0] not in bs or l['destination'][0] not in bs:
            continue
        others = [rect(b) for i, b in bs.items() if i not in (l['source'][0], l['destination'][0])
                  and b['maxclass'] not in ('panel', 'fpic') and not b.get('background')]
        if rc.through(rc.way(l, bs), others):
            n += 1
    return n


def review(orig, styled):
    o, s = orig['patcher'], styled['patcher']
    lost = sorted(c for c, b in label_pairs(o) if not near(s, c, b))
    return {'labels': len(lost), 'lost': lost, 'across': across(s), 'across_before': across(o)}


def self_test():
    errors = []

    def pat(label_x):
        return {'patcher': {'boxes': [
            {'box': {'id': 'obj-1', 'maxclass': 'flonum', 'patching_rect': [10.0, 10.0, 50.0, 23.0]}},
            {'box': {'id': 'obj-2', 'maxclass': 'comment', 'text': 'R', 'patching_rect': [label_x, 10.0, 20.0, 21.0]}},
            {'box': {'id': 'obj-3', 'maxclass': 'newobj', 'text': 'x', 'numinlets': 1, 'patching_rect': [10.0, 200.0, 50.0, 23.0]}},
            {'box': {'id': 'obj-4', 'maxclass': 'comment', 'text': 'Messages', 'patching_rect': [0.0, 100.0, 100.0, 24.0]}}],
            'lines': [{'patchline': {'source': ['obj-1', 0], 'destination': ['obj-3', 0]}}]}}
    r = review(pat(66.0), pat(66.0))
    if r['labels'] or r['across'] != 1:
        errors.append(f'same help: {r}')
    r = review(pat(66.0), pat(300.0))
    if r['labels'] != 1:
        errors.append(f'a label pulled 230 px away must count: {r}')
    print('self-test:', 'ok' if not errors else '\n'.join(errors))
    return 1 if errors else 0


def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    if argv == ['--self-test']:
        return self_test()
    top = None
    if '--list' in argv:
        i = argv.index('--list')
        if i + 1 >= len(argv) or not argv[i + 1].isdigit():
            print(__doc__)
            return 2
        top = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 2 or any(a.startswith('-') or not os.path.isdir(a) for a in argv):
        print(__doc__)
        return 2
    rows = []
    for f in sorted(os.listdir(argv[1])):
        o = os.path.join(argv[0], f)
        if not f.endswith('.maxhelp') or not os.path.exists(o):
            continue
        with open(o, encoding='utf-8') as h:
            orig = json.load(h)
        with open(os.path.join(argv[1], f), encoding='utf-8') as h:
            styled = json.load(h)
        rows.append((f[:-8], review(orig, styled)))
    rows.sort(key=lambda r: (-r[1]['labels'], -(r[1]['across'] - r[1]['across_before']), r[0]))
    clean = [n for n, r in rows if not r['labels'] and r['across'] <= r['across_before']]
    for n, r in rows[:top]:
        if n not in clean:
            print(f"{n:28s} labels lost {r['labels']:3d}   cords across {r['across']:3d} (original {r['across_before']})")
    print(f'{len(rows)} helps: {len(clean)} clean, {len(rows) - len(clean)} to look at')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
