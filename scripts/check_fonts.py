#!/usr/bin/env python3
"""Fonts that only macOS has, in patchers that also run on Windows.

Usage:  check_fonts.py [--fix] PACKAGE_OR_FILE...
        check_fonts.py --self-test

Max 9 maps only the generic font names (resources/init/max-fontmappings.txt: "Sans Serif" -> Arial, ...); a
patcher font that Windows lacks (Helvetica, Helvetica Neue, Geneva, Lucida Grande) is drawn in a fallback Max
picks at run time, with other widths, so the text looks different on Windows and macOS. Jamoma 0.5.7 has 200
boxes and 7 patcher defaults in such fonts (2026-12-13; user: "please port them"), mostly help file examples.

The check lists every "fontname" / "default_fontname" (boxes, patchers, saved_object_attributes, styles) that
names a Mac-only font; exit status 1 when there is any. --fix (package copies only; make_package.py) replaces
them with fonts both systems have:
  Helvetica, Helvetica Neue (Light), Helvetica Bold -> Arial / Arial Bold: Arial has Helvetica's advance widths
      (and is narrower than Helvetica Neue), so no text gets longer;
  Geneva, Lucida Grande -> Verdana (close widths); where Verdana would make a box's text need more lines than
      the box has (widths from patcher_design.py, real Windows font metrics), Tahoma, Verdana's narrow sibling
      (on macOS too); if that does not fit either, Verdana and a note.
A Mac-only font not in the table is reported and left as it is.
"""
import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('patcher_design', os.path.join(HERE, 'patcher_design.py'))
pd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pd)

# Mac-only font (lower case) -> (replacement, may the replacement be wider?)
MAP = {
    'helvetica': ('Arial', False), 'helvetica neue': ('Arial', False), 'helvetica neue light': ('Arial', False),
    'helvetica bold': ('Arial Bold', False), 'helvetica neue bold': ('Arial Bold', False),
    'geneva': ('Verdana', True), 'lucida grande': ('Verdana', True),
}
MAC_ONLY = tuple(MAP) + ('monaco', 'menlo', 'chicago', 'charcoal', 'lucida grande bold', 'avenir', 'futura',
                         'gill sans', 'optima', 'american typewriter', 'herculanum', 'sf pro', 'san francisco')
TEXT_BOXES = ('comment', 'message', 'newobj', 'textbutton')


def is_mac(name):
    n = str(name).strip().lower()
    return n in MAC_ONLY or n.startswith(('helvetica', 'lucida grande', 'geneva', 'monaco', 'menlo'))


def lines_needed(text, px, table, width):
    avail = max(width - 2 * pd.INSET, 1.0)
    space = pd.text_width(' ', px, table)
    lines = 0
    for para in str(text).split('\n'):
        lines += 1
        line = 0.0
        for w in para.split():
            ww = pd.text_width(w, px, table)
            if line and line + space + ww > avail:
                lines, line = lines + 1, ww
            else:
                line = line + space + ww if line else ww
    return lines


def lines_room(box, px):
    h = (box.get('patching_rect') or [0, 0, 0, px * 1.25 + 6])[3]
    return max(1, int(math.floor((h - 4) / (px * 1.2) + 0.25)))


def replacement(box, name, px):
    """(new font name, note or None) for box (dict holding the font) whose font is name."""
    new, wider = MAP[name.strip().lower()]
    if not wider or box.get('maxclass') not in TEXT_BOXES or not str(box.get('text', '')).strip():
        return new, None
    w = (box.get('patching_rect') or [0, 0, 1e9, 0])[2]
    room = lines_room(box, px)
    for cand in (new, 'Tahoma'):
        if lines_needed(box['text'], px, pd.font_table(cand), w) <= room:
            return cand, None
    return new, 'text needs more room than the box has in Verdana and Tahoma'


def walk(node, where, found, do_fix, default_px=12.0):
    """Every Mac-only fontname below node; replaced if do_fix. found: (where, key, old, new, note)."""
    if isinstance(node, list):
        for x in node:
            walk(x, where, found, do_fix, default_px)
        return
    if not isinstance(node, dict):
        return
    if isinstance(node.get('default_fontsize'), (int, float)):
        default_px = float(node['default_fontsize'])
    for key in ('fontname', 'default_fontname'):
        v = node.get(key)
        if isinstance(v, str) and is_mac(v):
            if v.strip().lower() in MAP:
                px = float(node.get('fontsize', default_px)) if key == 'fontname' else default_px
                new, note = replacement(node, v, px) if key == 'fontname' else (MAP[v.strip().lower()][0], None)
                if do_fix:
                    node[key] = new
            else:
                new, note = None, 'no replacement known'
            found.append((where + (' > ' + str(node.get('text', node.get('maxclass', '')))[:30]
                                   if node.get('maxclass') else ''), key, v, new, note))
    for k, v in node.items():
        if isinstance(v, (dict, list)):
            walk(v, where, found, do_fix, default_px)


def files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for dp, dn, fn in os.walk(p):
            dn.sort()
            for f in sorted(fn):
                if f.endswith(('.maxpat', '.maxhelp', '.maxstyle')):
                    yield os.path.join(dp, f)


def run(paths, do_fix=False):
    """([(file, where, key, old, new, note)], files changed)."""
    out, changed = [], 0
    for f in files(paths):
        with open(f, encoding='utf-8') as h:
            text = h.read()
        if not any(m in text.lower() for m in ('helvetica', 'geneva', 'lucida', 'monaco', 'menlo', 'chicago',
                                                'charcoal', 'avenir', 'futura', 'gill sans', 'optima',
                                                'typewriter', 'herculanum', 'sf pro', 'san francisco')):
            continue
        d = json.loads(text)
        found = []
        walk(d, os.path.basename(f), found, do_fix)
        out += [(f,) + x for x in found]
        if do_fix and any(x[3] for x in found):
            with open(f, 'w', encoding='utf-8') as h:
                json.dump(d, h, indent=1, ensure_ascii=False)
            changed += 1
    return out, changed


def self_test():
    ok = True

    def expect(name, cond):
        nonlocal ok
        if not cond:
            print('FAIL', name)
            ok = False
    long_text = 'Launch html reference page for this object'
    tahoma_w = pd.text_width(long_text, 11.0, pd.font_table('Tahoma')) + 2 * pd.INSET + 2   # fits Tahoma only
    p = {'patcher': {'default_fontname': 'Helvetica Neue Light', 'default_fontsize': 12.0, 'boxes': [
        {'box': {'maxclass': 'newobj', 'text': 'jcom.array~ 3 @class filter', 'fontname': 'Helvetica Neue Light',
                 'fontsize': 12.0, 'patching_rect': [0, 0, 157, 20]}},
        {'box': {'maxclass': 'message', 'text': long_text,
                 'fontname': 'Lucida Grande', 'fontsize': 11.0, 'patching_rect': [0, 0, tahoma_w, 19]}},
        {'box': {'maxclass': 'message', 'text': long_text,
                 'fontname': 'Lucida Grande', 'fontsize': 11.0, 'patching_rect': [0, 0, 100, 19]}},
        {'box': {'maxclass': 'textedit', 'fontname': 'Geneva', 'fontsize': 10.0, 'patching_rect': [0, 0, 92, 17]}},
        {'box': {'maxclass': 'comment', 'text': 'Verdana stays', 'fontname': 'Verdana'}},
        {'box': {'maxclass': 'comment', 'text': 'unknown Mac font', 'fontname': 'Monaco'}},
        {'box': {'maxclass': 'newobj', 'text': 'p sub', 'patcher': {'default_fontname': 'Geneva', 'boxes': []}}},
    ]}}
    found = []
    walk(p, 't', found, False)
    expect('found 7 (6 known, Monaco unknown)', len(found) == 7 and sum(1 for x in found if x[3] is None) == 1)
    expect('no fit: note', sum(1 for x in found if x[4] and 'more room' in x[4]) == 1)
    walk(p, 't', [], True)
    b = [x['box'] for x in p['patcher']['boxes']]
    expect('default -> Arial', p['patcher']['default_fontname'] == 'Arial')
    expect('Helvetica Neue Light -> Arial', b[0]['fontname'] == 'Arial')
    expect('Lucida Grande, too long for Verdana in one line -> Tahoma', b[1]['fontname'] == 'Tahoma')
    expect('Lucida Grande, fits neither -> Verdana', b[2]['fontname'] == 'Verdana')
    expect('Geneva text field -> Verdana', b[3]['fontname'] == 'Verdana')
    expect('Verdana unchanged', b[4]['fontname'] == 'Verdana')
    expect('unknown Mac font left', b[5]['fontname'] == 'Monaco')
    expect('subpatcher default -> Verdana', b[6]['patcher']['default_fontname'] == 'Verdana')
    again = []
    walk(p, 't', again, False)
    expect('after --fix only the unknown one', len(again) == 1 and again[0][2] == 'Monaco')
    expect('unknown option refused', main(['--chek', '.']) == 2)
    print('self-test: %s' % ('ok' if ok else 'FAILED'))
    return 0 if ok else 1


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    do_fix = '--fix' in argv
    paths = [a for a in argv if a != '--fix']
    if not paths or any(a.startswith('-') for a in paths) or any(not os.path.exists(a) for a in paths):
        sys.stderr.write(__doc__)
        return 2
    out, changed = run(paths, do_fix)
    for f, where, key, old, new, note in out:
        print('%s: %s %s "%s"%s%s' % (f, where, key, old, ' -> ' + new if new else '',
                                      ' (' + note + ')' if note else ''))
    if do_fix:
        print('%d Mac-only fonts, %d replaced, in %d files' % (len(out), sum(1 for x in out if x[4]), changed))
        return 0
    print('%d Mac-only fonts' % len(out))
    return 1 if out else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')   # Windows console: names with ≈
    sys.exit(main(sys.argv[1:]))
