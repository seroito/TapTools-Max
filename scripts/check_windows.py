#!/usr/bin/env python3
"""Find (or fix) patcher windows that open off the screen on Windows.

Usage:  check_windows.py [--fix] FILE_OR_DIR...
        check_windows.py --self-test

Two things from the Mac originals (user test 6, 2026-12-11: the windows opened with "+" in the suite's
/control and /modulate had their title bar above the screen and could not be moved):
  - thispatcher objects that saved a window state (Max 4/5 "savewindow": `window flags ...`, `window size
    9 44 1392 783`, `window exec`, `savewindow 1`). Max replays it when the patcher loads; the size is in
    screen coordinates of the window's content, 44 px from the top fits below the Mac menu bar, but on
    Windows the window's own title and menu bar end above the screen. It also blocks resizing. The fix
    removes the saved state (the thispatcher keeps working; `#N thispatcher ; #Q end ;`), as LitterPower
    did (its CLAUDE.md item 17).
  - window rectangles ("rect", left top width height in every format) with the top edge above TOP px or the
    left edge left of LEFT px: moved to TOP / LEFT. Size unchanged. The rectangle is the patcher's page; Max 9
    draws the left toolbar and the window frame outside it (about 37 px left, 86 px above, 35 px below, 45 px
    right), so a help file saved at left 0 hung over onto the display to the left (user test 9, 2026-12-13).
  - window rectangles that end right of RIGHT or below BOTTOM (a 1920 x 1080 display with task bar and frame):
    moved left / up, never past LEFT / TOP. Size unchanged.
  - "defrect", Max 5's default window rectangle, wins over "rect" in Max 9 (user test 10, 2026-12-13: help pages
    were drawn 1162 and 378 pixels wide, their defrect, not the 1220 and 560 of their rect). Where both differ the
    defrect counts as the real one, and both get the same value.
Embedded bpatcher contents are not windows and are skipped.

Without --fix: lists them, exit status 1 when there are any (run it on a built package). With --fix:
writes the changes (used by make_package.py on the package copies only; the suite's
scripts/make_package.py has the same rule).
"""
import json
import os
import sys

TOP = 100.0
LEFT = 60.0
RIGHT, BOTTOM = 1870.0, 1000.0


def placed(r):
    """The window rectangle r, moved onto the display."""
    return [max(min(r[0], RIGHT - r[2]), LEFT), max(min(r[1], BOTTOM - r[3]), TOP), r[2], r[3]]


def real(patcher):
    """The rectangle Max opens the window with: defrect if there is one, else rect."""
    d = patcher.get('defrect')
    return d if isinstance(d, list) and len(d) == 4 and d[2] > 0 and d[3] > 0 else patcher.get('rect')


def saved_window_state(box):
    """True if a thispatcher box carries a saved window state."""
    save = box.get('save')
    return (str(box.get('text', '')).split()[:1] == ['thispatcher'] and isinstance(save, list)
            and any(str(x) in ('window', 'savewindow') for x in save))


def walk(patcher, where, found, window=True):
    r = real(patcher)
    if window and isinstance(r, list) and len(r) == 4 and (placed(r) != r or patcher.get('rect') != r):
        found.append(('rect', where, patcher))
    for e in patcher.get('boxes', []):
        b = e['box']
        if saved_window_state(b):
            found.append(('thispatcher', where + ' ' + b.get('id', ''), b))
        if 'patcher' in b:
            sub_window = b.get('maxclass') != 'bpatcher'
            walk(b['patcher'], where + ' > ' + str(b.get('text', b.get('id')))[:30], found, sub_window)


def fix(found):
    for kind, _, o in found:
        if kind == 'rect':
            new = placed(real(o))
            if 'defrect' in o:
                o['defrect'] = list(new)
            o['rect'] = new
        else:
            o['save'] = ['#N', 'thispatcher', ';', '#Q', 'end', ';']


def check_file(path, do_fix):
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    found = []
    if 'patcher' in data:
        walk(data['patcher'], os.path.basename(path), found)
    if do_fix and found:
        fix(found)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(data, f, indent='\t', ensure_ascii=False)
            f.write('\n')
    return found


def files(args):
    for a in args:
        if os.path.isdir(a):
            for dp, dn, fn in os.walk(a):
                for f in sorted(fn):
                    if f.endswith(('.maxpat', '.maxhelp')):
                        yield os.path.join(dp, f)
        else:
            yield a


def run(args, do_fix=False):
    counts = {'rect': 0, 'thispatcher': 0}
    nfiles = 0
    for path in files(args):
        try:
            found = check_file(path, do_fix)
        except ValueError:
            continue    # not JSON (Max 4 text patchers)
        if found:
            nfiles += 1
        for kind, where, o in found:
            counts[kind] += 1
            if not do_fix:
                if kind == 'rect':
                    print('%s: window at %s, rect %s' % (where, real(o), o.get('rect')))
                else:
                    print('%s: thispatcher with a saved window state' % where)
    return counts, nfiles


def self_test():
    errors = []
    for r, want in (([0.0, 100.0, 834.0, 726.0], [60.0, 100.0]),        # jcom.parameter help, test 9
                    ([9.0, 44.0, 400.0, 300.0], [60.0, 100.0]),         # Mac window, test 6
                    ([2934.0, 279.0, 220.0, 308.0], [1650.0, 279.0]),   # saved on the author's second display
                    ([64.0, 400.0, 1348.0, 818.0], [64.0, 182.0]), ([60.0, 100.0, 2000.0, 1300.0], [60.0, 100.0]),
                    ([162.0, 100.0, 378.0, 670.0], [162.0, 100.0])):
        found = []
        p = {'rect': list(r), 'boxes': [{'box': {'maxclass': 'bpatcher', 'patcher': {'rect': [0.0, 0.0, 9.0, 9.0]}}}]}
        walk(p, 't', found)
        if bool(found) != (want != r[:2]):
            errors.append(f'{r}: found {len(found)}')
        fix(found)
        if p['rect'] != want + r[2:] or placed(p['rect']) != p['rect']:
            errors.append(f'{r}: {p["rect"]}')
    p = {'rect': [119.0, 111.0, 1220.0, 836.0], 'defrect': [119.0, 111.0, 1162.0, 681.0], 'boxes': []}    # test 10
    found = []
    walk(p, 't', found)
    fix(found)
    again = []
    walk(p, 't', again)
    if len(found) != 1 or again or p['rect'] != [119.0, 111.0, 1162.0, 681.0] or p['defrect'] != p['rect']:
        errors.append(f'defrect: {len(found)} {len(again)} {p}')
    for e in errors:
        print('FAIL', e)
    print(f'self-test: {len(errors)} failed')
    return 1 if errors else 0


def main():
    sys.stdout.reconfigure(errors='replace')   # Windows console: file names with ≈
    args = sys.argv[1:]
    if args == ['--self-test']:
        return self_test()
    do_fix = args[:1] == ['--fix']
    if do_fix:
        args = args[1:]
    if not args:
        print(__doc__)
        return 2
    counts, nfiles = run(args, do_fix)
    print('%s %d windows partly off the screen, %d saved window states, in %d files'
          % ('fixed:' if do_fix else 'to fix:', counts['rect'], counts['thispatcher'], nfiles))
    return 1 if (counts['rect'] or counts['thispatcher']) and not do_fix else 0


if __name__ == '__main__':
    sys.exit(main())
