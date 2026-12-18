#!/usr/bin/env python3
"""Makes unreadable text in help patchers readable in every Max 9 theme, and checks that it stays so.

Usage:  fix_help_contrast.py [--write] [--themes FILE.json] [--header-only] [--known FILE] FILE_OR_DIR...
        fix_help_contrast.py --self-test

Uses the colour model of patcher_design.py (beside this file) with the Max 9 themes in scripts/known/max9-themes.json
(taken from Max 9's resources/interfaces/themes and the user's follow-Live theme; the user's Max shows dark-lazurite).
A comment, textbutton, umenu or number box whose text is below 4.5:1 (3:1 from 18 px) in any theme gets one of three changes:

  fixed   the background behind it is the same in every theme (a panel or patcher colour the author chose): the
          text gets near-black (0.1) or near-white (0.95), whichever stands out more from that background (pure
          black or white where that is not enough, e.g. on orange).
  theme   the background comes from the theme (upstream's header panel, the patcher background) and the text has a
          fixed colour of its own: that colour is taken away, so the theme draws the text as on its own background.
          This is how Max 9's own help files do their header (autohelp_top_title/digest have no textcolor).
  panel   the text lies on a panel whose own colour is part transparent, so the theme shows through: the panel gets
          that colour, solid, as its fill (bgfillcolor), and the text is then judged as on a fixed background.

Each change to textcolor is also made to frgb/frgba, the legacy alias that files of Max 5-7 carry, and each box is
judged both with and without that alias, as long as it is not known whether Max 9 reads it from a file. A umenu with
only the legacy bgcolor also gets that colour as its fill (bgfillcolor), for the same reason.
What none of these rules can solve is listed as "open" (e.g. theme text on a panel coloured by the theme). Without --write
the files are not changed and the exit status is 1 if anything would change or is open and not in --known (lines
"FILE<TAB>TEXT"). With --header-only only the autohelp_top_* boxes are changed. The files are changed as text, only
the lines of the changed boxes, so the rest of each file stays exactly as it was.
(User, 2026-12-18: comments on the light panels of the jsui helps, tap.jit.ali and tap.ascii dark; upstream's header
colours fixed in all helps; then every unreadable text in all helps and abstractions the same way.)
"""
import json
import os
import sys

sys.stdout.reconfigure(errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import patcher_design as pd     # noqa: E402

ROOT = os.path.dirname(HERE)
THEMES = os.path.join(HERE, 'known', 'max9-themes.json')
DARK, LIGHT = [0.1, 0.1, 0.1, 1.0], [0.95, 0.95, 0.95, 1.0]
BLACK, WHITE = [0.0, 0.0, 0.0, 1.0], [1.0, 1.0, 1.0, 1.0]
CLASSES = ('comment', 'textbutton', 'umenu', 'number', 'flonum')
# Max 9's comment refpage: frgba is a "legacy RGB alias for the textcolor"; files saved by Max 5-7 carry frgb, often
# without textcolor. Whether Max 9 still reads it from a file is not settled (calibrate), so both readings must pass.
LEGACY = ('frgb', 'frgba')
SAME = 0.004


# ---------------------------------------------------------------- JSON with places

class Obj(dict):
    """A JSON object that knows where it and each of its entries stand in the text."""
    span = (0, 0)
    entries = None      # key -> (start of the key, end of the value)


def parse(text):
    i = 0
    n = len(text)

    def ws():
        nonlocal i
        while i < n and text[i] in ' \t\r\n':
            i += 1

    def value():
        nonlocal i
        ws()
        c = text[i]
        if c == '{':
            start = i
            o = Obj()
            o.entries = {}
            i += 1
            ws()
            if text[i] == '}':
                i += 1
                o.span = (start, i)
                return o
            while True:
                ws()
                ks = i
                k = value()
                ws()
                assert text[i] == ':', 'expected : at %d' % i
                i += 1
                o[k] = value()
                o.entries[k] = (ks, i)
                ws()
                if text[i] == ',':
                    i += 1
                    continue
                assert text[i] == '}', 'expected } at %d' % i
                i += 1
                o.span = (start, i)
                return o
        if c == '[':
            i += 1
            out = []
            ws()
            if text[i] == ']':
                i += 1
                return out
            while True:
                out.append(value())
                ws()
                if text[i] == ',':
                    i += 1
                    continue
                assert text[i] == ']', 'expected ] at %d' % i
                i += 1
                return out
        v, end = json.JSONDecoder().raw_decode(text, i)
        i = end
        return v

    v = value()
    return v


def color_text(c):
    return '[ ' + ', '.join(repr(float(x)) for x in c) + ' ]'


# ---------------------------------------------------------------- model

def pairs_per_theme(patcher, boxes, i, style, themes, view):
    out = {}
    for name, th in themes.items():
        out[name] = pd.text_colours(patcher, boxes, i, style, th, view)
    return out


def failing(patcher, boxes, i, style, themes, view, need):
    """Contrast problems of boxes[i], read both ways: with and without the legacy alias frgb/frgba as its textcolor."""
    b = boxes[i]
    readings = [None]
    if 'textcolor' not in b:
        readings += [b[k] for k in LEGACY if k in b]
    bad = []
    for alias in readings:
        if alias is not None:
            b['textcolor'] = alias
        try:
            for name, ps in pairs_per_theme(patcher, boxes, i, style, themes, view).items():
                for fg, bg, theme_pair in ps:
                    if not theme_pair and pd.ratio(fg, bg) < need:
                        bad.append((name, fg, bg))
        finally:
            if alias is not None:
                del b['textcolor']
    return bad


def own_colour(b):
    for k in ('textcolor',) + LEGACY:
        if k in b:
            return k, b[k]
    return None, None


def panel_behind(boxes, i, view):
    """The panel drawn behind boxes[i], found as patcher_design.text_colours finds it, or None."""
    r = pd.rect_of(boxes[i], view)
    if not r:
        return None
    cx, cy = r[0] + r[2] / 2, r[1] + r[3] / 2
    back = lambda o: o.get('maxclass') == 'jcom.ui' or bool(o.get('background'))    # noqa: E731
    for o in [o for o in boxes[i + 1:] if not back(o)] + [o for o in boxes if back(o) and o is not boxes[i]]:
        if view == 'presentation' and not o.get('presentation'):
            continue
        q = pd.rect_of(o, view)
        if q and not o.get('hidden') and o.get('maxclass') in ('panel', 'jcom.ui') and \
                q[0] <= cx < q[0] + q[2] and q[1] <= cy < q[1] + q[3]:
            return o
    return None


def see_through(panel):
    """A panel coloured only by a part-transparent legacy bgcolor (no fill of its own)."""
    c = pd.color(panel.get('bgcolor'))
    return (panel.get('maxclass') == 'panel' and c is not None and c[3] < 1.0
            and not any(k.startswith('bgfillcolor') for k in panel))


def same(cs):
    return all(max(abs(a - b) for a, b in zip(c, cs[0])) < SAME for c in cs)


class Fixer:
    def __init__(self, themes, header_only=False):
        self.themes, self.header_only = themes, header_only
        self.changes, self.open = [], []      # (file, where, text, what)

    def walk(self, patcher, f, where, shown, style_name, edits):
        style_name = patcher.get('style') or style_name
        style = None
        for s in patcher.get('styles') or []:
            if isinstance(s, dict) and s.get('name') == style_name:
                style = s
        shown = shown or bool(patcher.get('openinpresentation'))
        boxes = [b['box'] for b in patcher.get('boxes', []) if isinstance(b, dict) and 'box' in b]
        views = ['patching'] + (['presentation'] if shown else [])
        for i, b in enumerate(boxes):
            c = b.get('maxclass')
            if isinstance(b.get('patcher'), dict):
                self.walk(b['patcher'], f, where + ' > ' + str(b.get('text', c))[:40],
                          shown and c == 'bpatcher', style_name, edits)
            if c not in CLASSES or b.get('hidden') or (c in ('comment', 'textbutton') and not str(b.get('text', '')).strip()):
                continue
            if self.header_only and not str(b.get('varname', '')).startswith('autohelp_top'):
                continue
            need = 3.0 if pd.font_px(b, patcher) >= 18 else 4.5
            for view in views:
                if view == 'presentation' and not b.get('presentation'):
                    continue
                if not failing(patcher, boxes, i, style, self.themes, view, need):
                    continue
                label = (f, where, str(b.get('text', ''))[:50])
                bgs = [p[0][1] for p in pairs_per_theme(patcher, boxes, i, style, self.themes, view).values()]
                panel = None if same(bgs) else panel_behind(boxes, i, view)
                if panel is not None and see_through(panel):
                    # the author's panel lets the theme show through (upstream's "See Also" panel: 0.85 grey at 75 %):
                    # its own colour, solid, as the panel's fill makes the background the same in every theme
                    fill = pd.color(panel.get('bgcolor'))[:3] + [1.0]
                    panel['bgfillcolor'] = fill
                    edits.append((panel, 'bgfillcolor', fill))
                    self.changes.append((f, where, 'panel %s' % panel.get('varname', panel.get('id')),
                                         'solid fill %s' % pd.hexc(fill)))
                    bgs = [p[0][1] for p in pairs_per_theme(patcher, boxes, i, style, self.themes, view).values()]
                if same(bgs):
                    bg = bgs[0]
                    saved = {k: b[k] for k in ('textcolor',) + LEGACY if k in b}
                    keys = ['textcolor'] + [k for k in LEGACY if k in b]
                    for pair in ((DARK, LIGHT), (BLACK, WHITE)):      # pure black or white only where needed
                        new = max(pair, key=lambda x: pd.ratio(x[:3], bg))
                        for k in keys:
                            b[k] = new
                        if not failing(patcher, boxes, i, style, self.themes, view, need):
                            break
                    if failing(patcher, boxes, i, style, self.themes, view, need):
                        for k in keys:
                            b.pop(k, None)
                        b.update(saved)
                        self.open.append(label + ('no text colour reads on %s' % pd.hexc(bg),))
                        break
                    edits += [(b, k, new) for k in keys]
                    if c == 'umenu' and 'bgcolor' in b and not any(k.startswith('bgfillcolor') for k in b):
                        # umenu's bgcolor is an invisible legacy attribute (refpage): whether Max 9 paints it is not
                        # settled, so the same colour also goes into its fill attribute, and the dark text is sure
                        edits.append((b, 'bgfillcolor', b['bgcolor']))
                    self.changes.append(label + ('fixed: text %s on %s' % (pd.hexc(new), pd.hexc(bg)),))
                elif own_colour(b)[0]:
                    k0, v0 = own_colour(b)
                    saved = {k: b.pop(k) for k in ('textcolor',) + LEGACY if k in b}
                    if failing(patcher, boxes, i, style, self.themes, view, need):
                        b.update(saved)
                        self.open.append(label + ('theme background, also unreadable in the theme colour',))
                        break
                    edits += [(b, k, None) for k in saved]
                    self.changes.append(label + ('theme: own text colour %s (%s) taken away' % (
                        pd.hexc(pd.color(v0)), ', '.join(saved)),))
                else:
                    self.open.append(label + ('theme text on a background the theme colours',))
                break

    def file(self, f, write):
        with open(f, encoding='utf-8', newline='') as h:
            text = h.read()
        d = parse(text)
        if not isinstance(d, dict) or not isinstance(d.get('patcher'), dict):
            return
        edits = []
        self.walk(d['patcher'], os.path.relpath(f, ROOT) if f.startswith(ROOT) else f, os.path.basename(f), False,
                  None, edits)
        if write and edits:
            with open(f, 'w', encoding='utf-8', newline='') as h:
                h.write(apply(text, edits))


def apply(text, edits):
    """The text with each edit made in place: (box, key, colour) sets the entry, (box, key, None) removes it."""
    reps = []       # (start, end, new text)
    for b, key, c in edits:
        if key in b.entries:
            ks, ve = b.entries[key]
            if c is not None:
                vs = text.index(':', ks) + 1
                while text[vs] in ' \t\r\n':
                    vs += 1
                reps.append((vs, ve, color_text(c)))
            else:       # remove the entry with its comma and the line it stood on
                after = text[ve:]
                stripped = after.lstrip(' \t\r\n')
                if stripped.startswith(','):
                    end = ve + (len(after) - len(stripped)) + 1
                    start = ks
                    while start > 0 and text[start - 1] in ' \t':
                        start -= 1
                    if text[start - 1] == '\n':
                        start -= 1
                        if text[start - 1] == '\r':
                            start -= 1
                    reps.append((start, end, ''))
                else:       # the last entry: remove the comma before it
                    j = ks - 1
                    while text[j] in ' \t\r\n':
                        j -= 1
                    assert text[j] == ','
                    reps.append((j, ve, ''))
        else:       # add after the maxclass entry, in its layout
            assert c is not None
            ks, ve = b.entries['maxclass']
            ls = text.rfind('\n', 0, ks) + 1
            indent = text[ls:ks]
            sep = ',' + ('\r\n' if text[ls - 2:ls] == '\r\n' else '\n') + indent if indent.strip() == '' else ', '
            reps.append((ve, ve, sep + '"%s" : ' % key + color_text(c)))
    for s, e, new in sorted(reps, reverse=True):
        text = text[:s] + new + text[e:]
    return text


def files(paths):
    for p in paths:
        yield from pd.files_below(p)


def read_known(path):
    out = set()
    if path:
        with open(path, encoding='utf-8') as h:
            for line in h:
                if line.strip() and not line.startswith('#'):
                    out.add(tuple(line.rstrip('\n').split('\t')[:2]))
    return out


def main(argv):
    write, header_only, themes_file, known, paths = False, False, THEMES, None, []
    it = iter(argv)
    for a in it:
        if a == '--write':
            write = True
        elif a == '--header-only':
            header_only = True
        elif a == '--themes':
            themes_file = next(it, '')
        elif a == '--known':
            known = next(it, '')
        elif a == '--self-test':
            return self_test()
        elif a.startswith('-'):
            sys.stderr.write('unknown option %s\n' % a + __doc__)
            return 2
        else:
            paths.append(a)
    if not paths:
        sys.stderr.write(__doc__)
        return 2
    fx = Fixer(pd.load_themes(themes_file, []), header_only)
    n = 0
    for f in files(paths):
        n += 1
        fx.file(f, write)
    kn = read_known(known)
    still = [o for o in fx.open if (o[0], o[2]) not in kn]
    for x in fx.changes:
        print('%s %s: %s [%s] %s' % ('changed' if write else 'would change', x[0], x[1], x[2], x[3]))
    for x in fx.open:
        print('%s %s: %s [%s] %s' % ('known' if (x[0], x[2]) in kn else 'OPEN', x[0], x[1], x[2], x[3]))
    print('%d files, %d boxes %s, %d open (%d known)' % (n, len(fx.changes), 'changed' if write else 'to change',
                                                          len(fx.open), len(fx.open) - len(still)))
    return 0 if write or not (fx.changes or still) else 1


def self_test():
    import tempfile
    themes = pd.load_themes(THEMES, [])
    ok = True

    def expect(name, cond):
        nonlocal ok
        print(('ok    ' if cond else 'FAIL  ') + name)
        ok = ok and bool(cond)

    expect('the user\'s theme is in the table', 'dark-lazurite' in themes)
    panel = {'maxclass': 'panel', 'id': 'p', 'patching_rect': [0.0, 0.0, 200.0, 100.0],
             'bgcolor': [0.807843, 0.807843, 0.807843, 1.0]}
    head = {'maxclass': 'panel', 'id': 'h', 'patching_rect': [0.0, 200.0, 200.0, 50.0], 'background': 1}
    doc = {'patcher': {'boxes': [
        {'box': {'maxclass': 'comment', 'id': 'a', 'text': 'on light panel', 'patching_rect': [10.0, 10.0, 100.0, 20.0]}},
        {'box': {'maxclass': 'comment', 'id': 'b', 'text': 'title', 'varname': 'autohelp_top_title',
                 'textcolor': [0.2, 0.2, 0.2, 1.0], 'frgb': [0.2, 0.2, 0.2, 1.0],
                 'patching_rect': [10.0, 210.0, 100.0, 20.0]}},
        {'box': {'maxclass': 'comment', 'id': 'd', 'text': 'legacy grey', 'frgb': [0.658824, 0.658824, 0.658824, 1.0],
                 'patching_rect': [10.0, 70.0, 100.0, 20.0]}},
        {'box': {'maxclass': 'comment', 'id': 'e', 'text': 'legacy black, theme text', 'frgb': [0.0, 0.0, 0.0, 1.0],
                 'patching_rect': [210.0, 70.0, 100.0, 20.0]}},
        {'box': {'maxclass': 'comment', 'id': 'c', 'text': 'readable', 'textcolor': [0.0, 0.0, 0.0, 1.0],
                 'patching_rect': [10.0, 40.0, 100.0, 20.0]}},
        {'box': {'maxclass': 'comment', 'id': 'f', 'text': 'See Also:', 'frgb': [0.658824, 0.658824, 0.658824, 1.0],
                 'patching_rect': [10.0, 310.0, 100.0, 20.0]}},
        {'box': panel}, {'box': head},
        {'box': {'maxclass': 'panel', 'id': 's', 'patching_rect': [0.0, 300.0, 200.0, 50.0], 'background': 1,
                 'bgcolor': [0.85, 0.85, 0.85, 0.75]}}], 'lines': []}}
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, 'x.maxhelp')
        text = json.dumps(doc, indent='\t')
        with open(f, 'w') as h:
            h.write(text)
        fx = Fixer(themes)
        fx.file(f, False)
        expect('six changes found, nothing open', len(fx.changes) == 6 and not fx.open)
        expect('not written without --write', open(f).read() == text)
        Fixer(themes).file(f, True)
        new = json.load(open(f))
        bx = {b['box']['id']: b['box'] for b in new['patcher']['boxes']}
        expect('comment on the light panel is dark', bx['a'].get('textcolor') == DARK)
        expect('header title has no own colour any more', 'textcolor' not in bx['b'] and 'frgb' not in bx['b'])
        expect('a legacy frgb on the light panel is dark too', bx['d'].get('textcolor') == DARK == bx['d'].get('frgb'))
        expect('a legacy black frgb on the theme background is taken away', set(bx['e']) & {'frgb', 'textcolor'} == set())
        expect('the see-through panel is solid', bx['s'].get('bgfillcolor') == [0.85, 0.85, 0.85, 1.0])
        expect('the text on it is dark', bx['f'].get('textcolor') == DARK == bx['f'].get('frgb'))
        expect('a readable comment is left alone', bx['c'].get('textcolor') == [0.0, 0.0, 0.0, 1.0])
        def strip(o):
            if isinstance(o, dict):
                return {k: strip(v) for k, v in o.items() if k not in ('textcolor', 'bgfillcolor') + LEGACY}
            return [strip(v) for v in o] if isinstance(o, list) else o
        expect('nothing but text colours and fills changed', strip(new) == strip(doc))
        fx = Fixer(themes)
        fx.file(f, False)
        expect('after the change nothing is left', not fx.changes and not fx.open)
        fx = Fixer(themes, header_only=True)
        with open(f, 'w') as h:
            h.write(text)
        fx.file(f, False)
        expect('--header-only touches only the header', len(fx.changes) == 1 and fx.changes[0][2] == 'title')
    text = '{\r\n\t"box" : {\r\n\t\t"maxclass" : "comment",\r\n\t\t"frgb" : [ 1.0 ],\r\n\t\t"id" : "x"\r\n\t}\r\n}'
    b = parse(text)['box']
    expect('set and remove keep CRLF lines', apply(text, [(b, 'textcolor', [0.5]), (b, 'frgb', None)]) ==
           '{\r\n\t"box" : {\r\n\t\t"maxclass" : "comment",\r\n\t\t"textcolor" : [ 0.5 ],\r\n\t\t"id" : "x"\r\n\t}\r\n}')
    for t in ('{ "a" : 1, "b" : [ 1, { "c" : 2 } ], "textcolor" : [ 1.0 ] }', '{"x":{"textcolor":[0],"maxclass":"c"}}'):
        d = parse(t)
        expect('parser reads %s' % t[:20], d == json.loads(t))
    print('self-test', 'ok' if ok else 'FAILED')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
