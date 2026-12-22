#!/usr/bin/env python3
"""One look for every TapTools help patcher (user's design, 2026-12-21; model: tap.comb~'s help).

Usage:  help_style.py [FILE.maxhelp ...]                 check: exit status 1 if a help breaks the design
        help_style.py --write [--out DIR] [FILE ...]     restyle (into DIR instead of in place with --out)
        help_style.py --self-test

The design (user, 2026-12-21, after looking at the first prototype in Max 9):
  - header: a light-green panel as wide as the help; on it the object's name in black Arial 24 bold, right below it the link
    "open NAME reference", then the digest (Arial 13; the reference page's <digest>); the TapTools logo fitted into the panel
    at its right; the long description below the panel in the theme's text colour;
  - no `autohelp`: Max's autohelp (resources/extensions/max/autohelp.mxe64) puts its own Max 5 header and See Also box back
    over the help every time it opens (prototype 1, 2026-12-21: header 495 px wide, link at the right, a second description,
    See Also over other boxes). So the link and the menu work by themselves: textbutton -> [t b] -> [; max showdoc NAME.maxref.xml( (as Max's
    own jit.gl.tf help; `max openref` does not exist: "max: doesn't understand openref", 2026-12-21),
    and the See Also menu -> [prepend help] -> [pcontrol] (as Max 9's own extras/ObjectHelpLauncher.maxpat opens helps);
  - a box is as wide as its text (newobj, message: text + 18 px), a one-line comment as wide as its text: the user narrowed
    the column-wide boxes of prototype 3 by hand (adc~ 260 -> 61, sig~ 162 -> 60, "audio on" 260 -> 74, tap.scrub~ 2026-12-22);
  - an object box whose text names a user interface class (ezdac~, scope~, ...) is that UI object: Max shows an ezdac~ typed
    into an object box 45 x 45 and saves it as maxclass ezdac~; sized as a text box it hid the See Also below it (tap.vca~,
    prototype 3, 2026-12-22). Such boxes become the UI object at its size (with arguments: they keep the text, get the size);
  - the help is scaled as a whole to Arial 13 (16 headings, 24 titles), like zooming in: places, sizes and the bends of the
    authors' cords keep their proportions (LitterPower's redesign_help.py, user's OK 2025); then left edges that are almost
    in line are put in line, and boxes that touch are moved apart to 6 px, the lower or right one with everything after it;
  - every audio out has a live.gain~ (Max 9's own helps; starts at -24 dB, user's wish 2026-12-22) between the sound and the ezdac~/dac~; a gain~
    that was the output gain becomes it (two gain~ for left and right become one stereo live.gain~);
  - the See Also box a little below the dac (without a dac: at the bottom left), and at the very bottom the licence
    (BSD 3-Clause, see LICENSE in the package) in Arial 12, one step below the text as fine print;
  - the authors' cords keep their way; the cords added here get right-angled bends around the boxes (route_cords.py);
  - a cord to or from a hidden box is hidden too: Max does not hide it with its box (LitterPower 2026-11-25, Jamoma test 9,
    oldbus tric 2026-12-20). Hidden cords still work;
  - the page takes the theme's colour; fixed colours only where the background is fixed (header, See Also), so the look
    works in light and dark themes (fix_help_contrast.py checks every text in all 30 Max 9 themes afterwards);
  - the window fits the help: Max 9's "rect" is the whole window with its tool bars (about 90 px wider and 70 px higher
    than the patcher; prototype 1: the licence line was cut off).
Helps that only show another help (a single bpatcher) are left alone.
"""
import copy
import importlib.util
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hd = _load('help_design')
rc = _load('route_cords')
pd = hd.pd

GREEN1, GREEN2 = [0.88, 0.98, 0.78, 1.0], [0.9, 0.9, 0.9, 1.0]      # tap.comb~'s header
BLACK = [0.0, 0.0, 0.0, 1.0]
INK = [0.1, 0.1, 0.1, 1.0]
LINK, LINK_OVER = [0.13, 0.25, 0.45, 1.0], [0.25, 0.4, 0.65, 1.0]
CLEAR = [0.0, 0.0, 0.0, 0.0]
SEE_BG, SEE_BORDER = [0.85, 0.85, 0.85, 1.0], [0.5, 0.5, 0.5, 1.0]
LOGO = '74objects-logo128.png'
LICENSE = ('TapTools \u00a9 2002\u20132026 Timothy Place and the TapTools contributors. '
           'BSD 3-Clause License: see the file LICENSE in the TapTools-Max package folder.')
V = {k: 'tap_help_' + k for k in ('title', 'digest', 'description', 'ref', 'panel', 'logo', 'see_panel', 'see_title',
                                   'see_menu', 'license')}
GAIN_DB = -24           # user, 2026-12-22: "please set output gain to -24dB in general everywhere"
M = 10.0                # margin of the page
PAD = 10.0              # inside the header
LOGO_PX = 72.0
GAP = 6.0
SNAP = 12.0             # left edges closer than this are put in line
TOOLBARS = (90.0, 70.0)     # Max 9's window around the patcher (rect is the whole window)
WIN_MAX = (1500.0, 900.0)
FAR = 3000.0            # a box further right than this has run away (tap.chime.voices~, tap.jit.motion2, 2026-12-22)


# ------------------------------------------------------------------ helpers
def boxes(p):
    return [b['box'] for b in p.get('boxes', [])]


def rect(b):
    return [float(v) for v in b['patching_rect']]


def text(b):
    return hd.text_of(b)


def new_id(p, used=()):
    ids = {b['id'] for b in boxes(p)} | set(used)
    n = 1
    while f'obj-{n}' in ids:
        n += 1
    return f'obj-{n}'


def height(txt, width, size=13.0, face=0):
    n, _ = hd.wrapped(txt, size, pd.font_table('arial', face), width - 12.0 + 0.5)
    one, line = hd.ONE['comment'].get(size, size + 8.0), hd.LINE.get(size, size + 2.0)     # 12: 20 and 14
    return one + (n - 1) * line, n


def refpage(name):
    path = os.path.join(ROOT, 'docs', name + '.maxref.xml')
    if not os.path.exists(path):
        return None, []
    x = open(path, encoding='utf-8').read()
    m = re.search(r'<digest>\s*(.*?)\s*</digest>', x, re.S)
    digest = re.sub(r'<[^>]+>', '', re.sub(r'\s+', ' ', m.group(1))).strip() if m else None
    return digest, re.findall(r'<seealso\s+name=["\']([^"\']+)["\']', x)


def refpage_description(name):
    path = os.path.join(ROOT, 'docs', name + '.maxref.xml')
    if not os.path.exists(path):
        return None
    m = re.search(r'</digest>\s*<description>\s*(.*?)\s*</description>', open(path, encoding='utf-8').read(), re.S)
    if not m:
        return None
    t = re.sub(r'<[^>]+>', '', m.group(1))
    return re.sub(r'\s+', ' ', t.replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')).strip() or None


def source_description(name):
    """MIN_DESCRIPTION of the object's source (adjacent string literals joined), or None."""
    path = os.path.join(ROOT, 'source', 'projects', name.replace('~', '_tilde'), name.replace('~', '_tilde') + '.cpp')
    if not os.path.exists(path):
        return None
    m = re.search(r'MIN_DESCRIPTION\s*\{((?:\s*"(?:[^"\\]|\\.)*")+)\s*\}', open(path, encoding='utf-8').read())
    if not m:
        return None
    t = ''.join(re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1)))
    return re.sub(r'\s+', ' ', t.replace('\\"', '"')).strip() or None


def norm(t):
    return re.sub(r'\W+', ' ', t).strip().lower()


def only_bpatcher(p):
    shown = [b for b in boxes(p) if not b.get('hidden')]
    return len(shown) == 1 and shown[0]['maxclass'] == 'bpatcher'


def inside(a, b, slack=0.5):
    return b[0] - slack <= a[0] and b[1] - slack <= a[1] and a[0] + a[2] <= b[0] + b[2] + slack and a[1] + a[3] <= b[1] + b[3] + slack


def cord(src, out, dst, inl, hidden=False):
    l = {'source': [src, out], 'destination': [dst, inl]}
    if hidden:
        l['hidden'] = 1
    return {'patchline': l}


# ------------------------------------------------------------------ the header that is there now
def find_header(p, name):
    """The boxes that make up the header today: {role: box}, 'old': the decoration of the 2.x header."""
    bs = boxes(p)
    by_var = {b.get('varname'): b for b in bs if b.get('varname')}
    h = {'old': []}
    title = by_var.get('autohelp_top_title')
    if not title:
        cands = [b for b in bs if b['maxclass'] == 'comment' and text(b).strip() == name and rect(b)[1] < 160]
        title = min(cands, key=lambda b: rect(b)[1]) if cands else None
    h['title'] = title
    h['digest'] = h['description'] = None
    if title:
        t = rect(title)
        dig = by_var.get('autohelp_top_digest')
        if not dig:
            below = [b for b in bs if b['maxclass'] == 'comment' and b is not title and len(text(b)) < 160
                     and t[1] + t[3] - 8 <= rect(b)[1] <= t[1] + t[3] + 30 and abs(rect(b)[0] - t[0]) < 30]
            dig = min(below, key=lambda b: rect(b)[1]) if below else None
        h['digest'] = dig
        desc = by_var.get('autohelp_top_description')
        if not desc and dig:
            d = rect(dig)
            below = [b for b in bs if b['maxclass'] == 'comment' and b not in (title, dig) and len(text(b)) > 60
                     and d[1] + d[3] - 8 <= rect(b)[1] <= d[1] + d[3] + 70 and abs(rect(b)[0] - t[0]) < 30]
            desc = min(below, key=lambda b: rect(b)[1]) if below else None
        h['description'] = desc
    h['ref'] = by_var.get('autohelp_top_ref') or next(
        (b for b in bs if b['maxclass'] == 'textbutton' and 'reference' in text(b)), None)
    h['badge'] = [b for b in bs if b['maxclass'] == 'bpatcher' and 'tap.badge' in str(b.get('name', ''))]
    panel = by_var.get('autohelp_top_panel')
    if not panel and title:
        t = rect(title)
        on = [b for b in bs if b['maxclass'] == 'panel' and rect(b)[1] <= t[1] + 2 and rect(b)[1] < 60
              and rect(b)[0] <= t[0] + 2 and rect(b)[0] + rect(b)[2] >= t[0] + 20]
        panel = on[0] if on else None
    h['panel'] = panel
    for b in bs:     # the 2.x header: the TapTools picture at the top left and "by timothy place" (the licence names him)
        r = rect(b)
        if b['maxclass'] == 'fpic' and r[1] < 20 and r[0] < 20 and 'icon' in str(b.get('pic', '')):
            h['old'].append(b)
        if b['maxclass'] == 'comment' and text(b).strip().lower() == 'by timothy place':
            h['old'].append(b)
    h['see'] = [b for b in bs if str(b.get('varname', '')).startswith('autohelp_see_')]
    h['autohelp'] = [b for b in bs if b['maxclass'] == 'newobj' and text(b).strip() == 'autohelp']
    return h


# ------------------------------------------------------------------ scale like a zoom
def body_px(p):
    """The size of the reading text: the most common size of the visible comments (else of all text boxes). The 2.x helps
    have 7.9 pt message boxes beside 10 to 12 pt comments: zooming by the boxes made everything 1.65 times as large."""
    for classes in (('comment',), hd.FONTED):
        sizes = Counter(round(pd.font_px(b, p) * 2) / 2 for b in boxes(p)
                        if b['maxclass'] in classes and not b.get('hidden') and text(b).strip())
        if sizes:
            return sizes.most_common(1)[0][0]
    return 13.0


KEEP_SIZE = ('bpatcher', 'fpic')        # their contents are not scaled by Max: only their place moves


def zoom(p, f, x0, y0):
    """Places, sizes, fonts and cord bends times f, around (x0, y0)."""
    if abs(f - 1.0) < 0.01:
        return
    for b in boxes(p):
        r = rect(b)
        w, h = (r[2], r[3]) if b['maxclass'] in KEEP_SIZE else (r[2] * f, r[3] * f)
        b['patching_rect'] = [round(x0 + (r[0] - x0) * f, 1), round(y0 + (r[1] - y0) * f, 1), round(w, 1), round(h, 1)]
        if b['maxclass'] in hd.FONTED:
            b['fontsize'] = round(pd.font_px(b, p) * f, 2)
    for l in p.get('lines', []):
        m = l['patchline'].get('midpoints')
        if m:
            l['patchline']['midpoints'] = [round((x0 if k % 2 == 0 else y0) + (v - (x0 if k % 2 == 0 else y0)) * f, 1)
                                           for k, v in enumerate(m)]


# Max 9's sizes of UI objects that are often typed into an object box (user's tap.vca~, 2026-12-22: ezdac~ 45 x 45, scope~ 130 x 130)
UI_SIZE = {'ezdac~': (45.0, 45.0), 'ezadc~': (45.0, 45.0), 'scope~': (130.0, 130.0), 'spectroscope~': (300.0, 100.0)}


def ui_class(b):
    """The UI class an object box stands for (its first word), else ''."""
    w = text(b).split() if b['maxclass'] == 'newobj' else []
    return w[0] if w and w[0] in UI_SIZE else ''


def ui_boxes(p):
    """An object box that names a UI class is that UI object, as Max shows and saves it: alone it becomes the class itself,
    with arguments it keeps its text; both at least as large as Max draws it. Returns the number of boxes changed."""
    n = 0
    for b in boxes(p):
        c = ui_class(b)
        if not c:
            continue
        r = rect(b)
        w, h = UI_SIZE[c]
        if r[3] < 0.6 * h:          # sized as a line of text
            r[2], r[3] = w, h
        b['patching_rect'] = [round(v, 1) for v in r]
        if len(text(b).split()) == 1:
            b['maxclass'] = c
            for k in ('text', 'fontname', 'fontsize', 'fontface'):
                b.pop(k, None)
            if not b.get('numoutlets'):
                b.pop('outlettype', None)
        n += 1
    return n


def columns(p):
    """Ids of object and message boxes in a column of at least three of the same width and left edge, one below the other
    (tap.tapecho~'s message columns: the user kept them as they were, 2026-12-22)."""
    bs = [b for b in boxes(p) if b['maxclass'] in ('newobj', 'message') and not b.get('hidden')]
    keep = set()
    for b in bs:
        r = rect(b)
        same = sorted((o for o in bs if abs(rect(o)[0] - r[0]) < 1.0 and abs(rect(o)[2] - r[2]) < 1.0), key=lambda o: rect(o)[1])
        run = [same[0]] if same else []
        for o in same[1:]:
            q, last = rect(o), rect(run[-1])
            if q[1] - (last[1] + last[3]) > 40.0:
                if b in run and len(run) >= 3:
                    break
                run = []
            run.append(o)
        if b in run and len(run) >= 3:
            keep |= {o['id'] for o in run}
    return keep


def fit_text(p):
    """Arial in the guideline's sizes; every text box as high as its lines. A one-line object or message box is as wide as
    its text (but room for its inlets and outlets, and a column of three or more of one width stays), a one-line comment
    no wider than its text: the user narrowed prototype 3's wide boxes by hand (tap.scrub~, tap.reel~, 2026-12-22)."""
    hd.fonts(p)
    kept = columns(p)
    for b in boxes(p):
        c = b['maxclass']
        if c not in hd.WRAPS or ui_class(b):
            continue
        r = rect(b)
        px = b.get('fontsize', 13.0)
        face = hd.face(b, p)
        table = pd.font_table('arial', face)
        if c in ('newobj', 'message'):
            _, full = hd.wrapped(text(b), px, table, 1e9)
            several = r[3] > 1.5 * hd.BOX.get(px, px + 10)    # the author wrapped it on purpose (tap.jit.motion2: 64 in a row)
            if '\n' not in text(b) and not several:
                need = max(round(full + 18.0 + 0.5), 15.0 * max(b.get('numinlets', 1), b.get('numoutlets', 0)))
                r[2] = max(r[2], need) if b['id'] in kept or b.get('hidden') else need
            n, _ = hd.wrapped(text(b), px, table, r[2] - 18.0 + 0.5)
            r[3] = hd.BOX.get(px, px + 10) + (n - 1) * hd.LINE.get(px, px + 2)
        else:
            n, full = hd.wrapped(text(b), px, table, r[2] - 12.0 + 0.5)
            if n == 1 and '\n' not in text(b) and not b.get('bgcolor') and text(b).strip():
                r[2] = min(r[2], round(full + 12.0 + 0.5))
            r[3] = hd.ONE['comment'].get(px, px + 8) + (n - 1) * hd.LINE.get(px, px + 2)
            b.pop('linecount', None)
            if n > 1:
                b['linecount'] = n
        b['patching_rect'] = [round(v, 1) for v in r]


# ------------------------------------------------------------------ put in line, move apart
def solid(p, skip=()):
    """The boxes that must not touch: visible, not a background."""
    return [b for b in boxes(p) if not b.get('hidden') and b['id'] not in skip
            and (b['maxclass'] not in ('panel', 'live.line') or b.get('varname') == V['see_panel'])
            and not (b['maxclass'] == 'fpic' and b.get('background'))]


def overlap(a, b):
    return min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]), min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])


def line_up(p, skip=()):
    """Left edges that are almost in line are put in line: boxes within SNAP, comments within 3 * SNAP (the comments beside a
    column of controls). The group goes to the leftmost of its places where no member touches another box; if there is
    none, each member that can moves to the leftmost place."""
    bs = solid(p, skip)
    moved = 0
    for kind, tol in ((lambda b: b['maxclass'] != 'comment', SNAP), (lambda b: b['maxclass'] == 'comment', 3 * SNAP)):
        xs = sorted((b for b in bs if kind(b)), key=lambda b: rect(b)[0])
        groups, cur = [], []
        for b in xs:
            if cur and rect(b)[0] - rect(cur[-1])[0] > tol / 2:
                groups.append(cur)
                cur = []
            cur.append(b)
        groups.append(cur)
        for g in groups:
            if len(g) < 2:
                continue

            def fits(b, x):
                new = [x] + rect(b)[1:]
                return all(min(overlap(new, rect(o))) <= -GAP + 0.5 for o in bs if o is not b and o not in g
                           and not min(overlap(rect(b), rect(o))) > -GAP + 0.5)
            target = next((x for x in sorted({rect(b)[0] for b in g}) if all(fits(b, x) for b in g)), None)
            for b in g:
                x = target if target is not None else min(rect(c)[0] for c in g)
                if rect(b)[0] != x and (target is not None or fits(b, x)):
                    r = rect(b)
                    # its label beside it goes along (tap.harmony~, 2026-12-22: "chord" moved 20 px left, its text stayed)
                    for c in solid(p, skip):
                        q = rect(c)
                        if c['maxclass'] == 'comment' and c not in g and abs(q[1] - r[1]) <= 8.0 and 0 <= q[0] - (r[0] + r[2]) <= 30.0:
                            c['patching_rect'] = [q[0] + x - r[0]] + q[1:]
                    b['patching_rect'] = [x] + r[1:]
                    moved += 1
    return moved


def shift(p, pred, dx, dy):
    for b in boxes(p):
        if pred(b):
            r = rect(b)
            b['patching_rect'] = [r[0] + dx, r[1] + dy, r[2], r[3]]


def open_up(p, skip=()):
    """Boxes that touch or lie on each other move apart to GAP: the lower one with everything below its top edge, or
    (in one row) the right one with everything right of it in that row. Panels grow with what lay on them."""
    members = {b['id']: [o['id'] for o in boxes(p) if o is not b and inside(rect(o), rect(b))]
               for b in boxes(p) if b['maxclass'] == 'panel' and b.get('varname') != V['see_panel']}
    feeds = {(l['patchline']['source'][0], l['patchline']['destination'][0]): True for l in p.get('lines', [])}
    for _ in range(400):
        bs = sorted(solid(p, skip), key=lambda b: (rect(b)[1], rect(b)[0]))
        hit = None
        for i, a in enumerate(bs):
            ra = rect(a)
            for b in bs[i + 1:]:
                rb = rect(b)
                ox, oy = overlap(ra, rb)
                if ox > 1.0 and oy > -GAP + 0.5:
                    fed = feeds.get((a['id'], b['id'])) or feeds.get((b['id'], a['id']))
                    if abs(ra[1] - rb[1]) <= 3.0 and oy > 0 and fed:    # one row, one feeds the other: below its sender
                        src, dst = (a, b) if (a['id'], b['id']) in feeds else (b, a)
                        rs = rect(src)
                        hit = ('drop', dst, rs[1] + rs[3] + GAP - rect(dst)[1], rect(dst)[1], None)
                    elif abs(ra[1] - rb[1]) <= 3.0 and oy > 0:         # one row: side by side
                        left, right = (a, b) if ra[0] <= rb[0] else (b, a)
                        rl, rr = rect(left), rect(right)
                        hit = ('x', right, rl[0] + rl[2] + GAP - rr[0], rr[1], left)
                    else:
                        hit = ('y', b, ra[1] + ra[3] + GAP - rb[1], rb[1], None)
                    break
                if abs(ra[1] - rb[1]) <= 3.0 and oy > 0 and -GAP + 0.5 < ox <= 1.0:      # side by side, too close
                    left, right = (a, b) if ra[0] <= rb[0] else (b, a)
                    rl, rr = rect(left), rect(right)
                    hit = ('x', right, rl[0] + rl[2] + GAP - rr[0], rr[1], left)
                    break
            if hit:
                break
        if not hit:
            break
        axis, box, d, top, left = hit
        r = rect(box)
        if axis == 'drop':
            box['patching_rect'] = [r[0], round(r[1] + d, 1), r[2], r[3]]
        elif axis == 'y':
            shift(p, lambda o: rect(o)[1] >= top - 0.5, 0.0, d)       # panels below the line move whole
            for l in p.get('lines', []):
                m = l['patchline'].get('midpoints')
                if m:
                    l['patchline']['midpoints'] = [v + d if k % 2 and v >= top - 0.5 else v for k, v in enumerate(m)]
        else:
            # not the left box: at the same x it would move along and the two never part (tap.chime.voices~, 2026-12-22)
            shift(p, lambda o: o is not left and abs(rect(o)[1] - top) <= 3.0 and rect(o)[0] >= r[0] - 0.5, d, 0.0)
    for pid, kids in members.items():       # panels around what lay on them
        pan = next(b for b in boxes(p) if b['id'] == pid)
        rs = [rect(b) for b in boxes(p) if b['id'] in kids]
        if not rs:
            continue
        r = rect(pan)
        x1 = max([r[0] + r[2]] + [k[0] + k[2] + 4 for k in rs])
        y1 = max([r[1] + r[3]] + [k[1] + k[3] + 4 for k in rs])
        y0 = min([r[1]] + [k[1] - 4 for k in rs])
        pan['patching_rect'] = [r[0], y0, x1 - r[0], y1 - y0]


def flow_down(p, skip=()):
    """Every object below the boxes that feed it (user's layout, 2026-12-22: in the three helps the user laid out in Max 9
    no cord runs upward; tap.tapecho~'s object was moved from the middle to below its controls). A box fed from below
    moves down below its lowest sender, with what it feeds (only what lies at or below it) and the comments beside
    those; open_up() then makes room. A loop (the box feeds its sender) is left alone. Returns the number of moves."""
    moved, done = 0, set()
    old = {b['id']: rect(b)[1] for b in boxes(p)}
    for _ in range(200):
        bs = {b['id']: b for b in solid(p, skip) if b['maxclass'] != 'comment'}
        cords = [(l['patchline']['source'][0], l['patchline']['destination'][0]) for l in p.get('lines', [])
                 if not l['patchline'].get('hidden')]
        cords = [(s, d) for s, d in cords if s in bs and d in bs and s != d]
        after = {}
        for s, d in cords:
            after.setdefault(s, set()).add(d)

        def reach(start):
            seen, todo = set(), [start]
            while todo:
                for n in after.get(todo.pop(), ()):
                    if n not in seen:
                        seen.add(n)
                        todo.append(n)
            return seen
        hit = None
        for s, d in sorted(cords, key=lambda c: (rect(bs[c[1]])[1], rect(bs[c[1]])[0])):
            rs, rd = rect(bs[s]), rect(bs[d])
            if rs[1] + rs[3] > rd[1] + 2.0 and d not in done and s not in reach(d):
                hit = d
                break
        if hit is None:
            break
        down = reach(hit)
        senders = [rect(bs[s]) for s, d in cords if d == hit and s not in down]
        rd = rect(bs[hit])
        dy = max(r[1] + r[3] for r in senders) + 3 * GAP - rd[1]
        done.add(hit)
        if dy <= 0:
            continue
        group = {hit} | {i for i in down if rect(bs[i])[1] >= rd[1] - 3.0}
        for c in boxes(p):      # comments beside a moving box go with it
            if c['maxclass'] == 'comment' and not c.get('hidden') and c['id'] not in skip:
                rc_ = rect(c)
                for i in [i for i in group if i in bs]:
                    g = rect(bs[i])
                    if abs(rc_[1] - g[1]) <= 6.0 and g[0] + g[2] - 2.0 <= rc_[0] <= g[0] + g[2] + 60.0:
                        group.add(c['id'])
                        break
        shift(p, lambda b: b['id'] in group, 0.0, dy)
        for l in (l['patchline'] for l in p.get('lines', [])):
            a, b = l['source'][0] in group, l['destination'][0] in group
            if a and b and l.get('midpoints'):
                l['midpoints'] = [v + dy if k % 2 else v for k, v in enumerate(l['midpoints'])]
            elif a != b:
                l.pop('midpoints', None)
        moved += 1
    # a wide text that a moved box jumped over (the "Try:" of tap.scrub~ lay below the object, the object now lies below
    # it) goes below the lowest of those boxes, as the user did in tap.tapecho~; comments beside the controls stay
    bx0, _, bx1, _ = bounds(boxes(p))
    for c in boxes(p):
        r = rect(c)
        if c['maxclass'] != 'comment' or c['id'] in skip or c.get('hidden') or r[2] < 0.6 * (bx1 - bx0):
            continue
        over = [rect(b) for b in boxes(p) if b['id'] in old and b is not c and not b.get('hidden')
                and old[b['id']] < old[c['id']] and rect(b)[1] > r[1]]
        if over:
            c['patching_rect'] = [r[0], max(q[1] + q[3] for q in over) + 3 * GAP, r[2], r[3]]
    if moved:
        open_up(p, skip)
        close_gaps(p, skip)
    return moved


def close_gaps(p, skip=(), most=40.0):
    """Empty bands across the whole page taller than `most` shrink to 3 GAP, everything below moves up (a box in the groups
    of several senders moved down once per sender: tap.scrub~, 2026-12-22). Cord bends below a band move with it."""
    for _ in range(100):
        rs = sorted((rect(b) for b in boxes(p) if not b.get('hidden') and b['id'] not in skip), key=lambda r: r[1])
        if not rs:
            return
        bottom = rs[0][1] + rs[0][3]
        cut = None
        for r in rs[1:]:
            if r[1] - bottom > most:
                cut = (bottom, r[1] - bottom - 3 * GAP)
                break
            bottom = max(bottom, r[1] + r[3])
        if cut is None:
            return
        line, d = cut
        shift(p, lambda b: rect(b)[1] >= line, 0.0, -d)
        for l in (l['patchline'] for l in p.get('lines', [])):
            m = l.get('midpoints')
            if m:
                l['midpoints'] = [max(v - d, line) if k % 2 and v > line else v for k, v in enumerate(m)]


def upward(p):
    """Shown cords whose sender lies lower than the box it feeds, loops left out (the box feeds its sender back)."""
    bs = {b['id']: b for b in boxes(p) if not b.get('hidden')}
    cords = [(l['patchline']['source'][0], l['patchline']['destination'][0]) for l in p.get('lines', [])
             if not l['patchline'].get('hidden')]
    cords = [(s, d) for s, d in cords if s in bs and d in bs and s != d]
    after = {}
    for s, d in cords:
        after.setdefault(s, set()).add(d)

    def reaches(a, z):
        seen, todo = set(), [a]
        while todo:
            for n in after.get(todo.pop(), ()):
                if n == z:
                    return True
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
        return False
    return [(s, d) for s, d in cords
            if rect(bs[s])[1] + rect(bs[s])[3] > rect(bs[d])[1] + 2.0 and not reaches(d, s)]


# ------------------------------------------------------------------ the user's layout decisions, round 4 (2026-12-22)
CONTROLS = ('flonum', 'number', 'toggle', 'slider', 'dial', 'live.dial', 'live.numbox', 'live.toggle')
SET_MSG = re.compile(r'^[A-Za-z_][\w.]*\s+\$1$')
MIN_W = 500.0           # the header needs the title, the link and the logo
NOTE_W = 350.0          # a comment beside a control (user's tap.comb~: 393 -> 260, 425 -> 350)


def one_line(b):
    return b['maxclass'] == 'comment' and not b.get('linecount') and '\n' not in text(b) and '\r' not in text(b)


def setting_columns(p, skip=()):
    """Settings stacked one below the other (a short label, below it a number box or toggle, below that its "NAME $1"
    message, all into one object) become columns side by side in one row, as the user laid out tap.convolve~'s mix, gain,
    predelay and normalize (2026-12-22). Stacks with a longer text beside a setting stay (tap.comb~: each setting with its
    explanation). Returns the number of stacks turned into a row."""
    bs = {b['id']: b for b in solid(p, skip)}
    ls = [l['patchline'] for l in p.get('lines', []) if not l['patchline'].get('hidden')]
    out_of = lambda i: [l for l in ls if l['source'][0] == i]
    into = lambda i: [l for l in ls if l['destination'][0] == i]
    groups = []
    for m in (b for b in bs.values() if b['maxclass'] == 'message' and SET_MSG.match(text(b).strip())):
        src, dst = into(m['id']), out_of(m['id'])
        if len(src) != 1 or len({l['destination'][0] for l in dst}) != 1 or src[0]['source'][0] not in bs:
            continue
        c = bs[src[0]['source'][0]]
        if c['maxclass'] not in CONTROLS or len(out_of(c['id'])) != 1:
            continue
        rc, rm = rect(c), rect(m)
        if not (rm[1] > rc[1] and abs(rm[0] - rc[0]) <= 3 * SNAP):
            continue
        above = [b for b in bs.values() if one_line(b) and b['id'] not in (c['id'], m['id'])
                 and 0 <= rc[1] - (rect(b)[1] + rect(b)[3]) <= 30.0 and abs(rect(b)[0] - rc[0]) <= 3 * SNAP and rect(b)[2] <= 160.0]
        if len(above) != 1:
            continue
        top = rect(above[0])[1]
        beside = [b for b in bs.values() if b['maxclass'] == 'comment' and b is not above[0] and rect(b)[0] > min(rc[0] + rc[2], rm[0] + rm[2])
                  and rect(b)[0] - max(rc[0] + rc[2], rm[0] + rm[2]) < 120.0 and top - 4 <= rect(b)[1] <= rm[1] + rm[3]]
        groups.append({'label': above[0], 'control': c, 'message': m, 'target': dst[0]['destination'][0], 'top': top,
                       'x': min(rect(above[0])[0], rc[0], rm[0]), 'long': bool(beside)})
    done = 0
    for target in {g['target'] for g in groups}:
        stack = sorted((g for g in groups if g['target'] == target), key=lambda g: g['top'])
        runs, cur = [], []
        for g in stack:
            if cur and (abs(g['x'] - cur[-1]['x']) > 3 * SNAP or g['top'] - (rect(cur[-1]['message'])[1] + rect(cur[-1]['message'])[3]) > 80.0):
                runs.append(cur)
                cur = []
            cur.append(g)
        runs.append(cur)
        for run in runs:
            if len(run) < 3 or any(g['long'] for g in run):
                continue
            x, top = min(g['x'] for g in run), run[0]['top']
            for g in run:
                parts = [g['label'], g['control'], g['message']]
                y = top
                for b in parts:
                    r = rect(b)
                    b['patching_rect'] = [x, y, r[2], r[3]]
                    y += r[3] + GAP
                x += max(rect(b)[2] for b in parts) + 2 * GAP
            for l in ls:
                if any(l['source'][0] == g['control']['id'] or l['source'][0] == g['message']['id'] for g in run):
                    l.pop('midpoints', None)
            done += 1
    if done:
        close_gaps(p, skip)
    return done


def heading_in_line(p, skip=()):
    """A heading ("Attributes", "Messages": a one-line comment larger or bolder than the text) starts where the column of
    controls below it starts (user's tap.comb~, 2026-12-22: 165 -> 184, the controls at 184). Returns the number moved."""
    n = 0
    bs = solid(p, skip)
    for h in bs:
        if not one_line(h) or not (b_px(h) > 13.0 or h.get('fontface') in (1, 3)):
            continue
        r = rect(h)
        below = [rect(b) for b in bs if b['maxclass'] != 'comment' and 0 <= rect(b)[1] - (r[1] + r[3]) <= 50.0
                 and r[0] - 30.0 <= rect(b)[0] <= r[0] + 80.0]
        if below and abs(min(q[0] for q in below) - r[0]) > 1.0:
            moved = [min(q[0] for q in below)] + r[1:]
            if any(o is not h and min(overlap(moved, rect(o))) > -GAP + 0.5 for o in bs):
                continue
            h['patching_rect'] = moved
            n += 1
    return n


def b_px(b):
    return float(b.get('fontsize', 13.0))


def notes_beside(p, skip=()):
    """A comment in the row of a control or object, right beside it, at most NOTE_W wide (it wraps into more lines; user's
    tap.comb~ and tap.convolve~, 2026-12-22). Returns the number narrowed."""
    n = 0
    bs = solid(p, skip)
    for c in bs:
        r = rect(c)
        if c['maxclass'] != 'comment' or r[2] <= NOTE_W + 10.0 or c.get('bgcolor'):
            continue
        if any(b['maxclass'] != 'comment' and abs(rect(b)[1] - r[1]) <= 8.0 and 0 <= r[0] - (rect(b)[0] + rect(b)[2]) <= 80.0 for b in bs):
            px = c.get('fontsize', 13.0)
            lines, _ = hd.wrapped(text(c), px, pd.font_table('arial', hd.face(c, p)), NOTE_W - 12.0 + 0.5)
            grown = [r[0], r[1], NOTE_W, hd.ONE['comment'].get(px, px + 8) + (lines - 1) * hd.LINE.get(px, px + 2)]
            if any(o is not c and min(overlap(grown, rect(o))) > -GAP + 0.5 for o in bs):
                continue        # no room below it: it stays wide (moving what lies there ran tap.jit.motion2 away)
            c['patching_rect'] = grown
            c.pop('linecount', None)
            if lines > 1:
                c['linecount'] = lines
            n += 1
    return n


def page_width(p, skip=(), x0=None):
    """The page is as wide as its controls, objects and short texts (at least MIN_W): long texts wrap to it (user's
    tap.tapecho~ 2026-12-22: header 821 -> 787 px, the "Try:" text from 834 to 510 px). Returns the width."""
    shown = [b for b in boxes(p) if not b.get('hidden') and b['id'] not in skip]
    if not shown:
        return MIN_W
    x0 = min(rect(b)[0] for b in shown) if x0 is None else x0
    texts = [b for b in shown if b['maxclass'] == 'comment' and (rect(b)[2] > 400.0)]
    rest = [rect(b)[0] + rect(b)[2] for b in shown if b not in texts]
    width = max(MIN_W, (max(rest) if rest else x0) - x0)
    others = [b for b in solid(p, skip)]
    for b in sorted(texts, key=lambda b: -(rect(b)[0] + rect(b)[2])):
        r = rect(b)
        if r[0] + r[2] <= x0 + width:
            continue
        w = max(300.0, x0 + width - r[0])
        px = b.get('fontsize', 13.0)
        n, _ = hd.wrapped(text(b), px, pd.font_table('arial', hd.face(b, p)), w - 12.0 + 0.5)
        grown = [r[0], r[1], w, hd.ONE['comment'].get(px, px + 8) + (n - 1) * hd.LINE.get(px, px + 2)]
        # only where the taller text has room below it: else open_up() pushes what lies there (tap.jit.motion2: its row of
        # 64 narrow boxes ran to x 6600, 2026-12-22) and the page stays as wide as the text
        if any(o is not b and min(overlap(grown, rect(o))) > -GAP + 0.5 for o in others):
            width = r[0] + r[2] - x0
            continue
        b['patching_rect'] = grown
        b.pop('linecount', None)
        if n > 1:
            b['linecount'] = n
    return width


# ------------------------------------------------------------------ audio out
SIGNAL = ('signal', 'multichannelsignal')


def outlet_type(b, k):
    t = b.get('outlettype') or []
    return t[k] if k < len(t) else ''


def is_dac(b):
    return b['maxclass'] == 'ezdac~' or (b['maxclass'] == 'newobj' and re.match(r'^(ez)?dac~(\s|$)', text(b).strip()))


def live_gain(gid, r, channels):
    return {'id': gid, 'maxclass': 'live.gain~', 'channels': channels, 'lastchannelcount': 0, 'orientation': 1,
            'numinlets': channels, 'numoutlets': channels + 3,
            'outlettype': ['signal'] * channels + ['', 'float', 'list'], 'parameter_enable': 1,
            'patching_rect': r, 'varname': 'live.gain~',
            'saved_attribute_attributes': {'valueof': {
                'parameter_initial': [GAIN_DB], 'parameter_initial_enable': 1, 'parameter_longname': 'output',
                'parameter_mmax': 6.0, 'parameter_mmin': -70.0, 'parameter_modmode': 0, 'parameter_shortname': 'output',
                'parameter_type': 0, 'parameter_unitstyle': 4}}}


def audio_out(p, taken=frozenset()):
    """Put a live.gain~ before every dac that gets sound without one. Returns (notes, ids of the new boxes)."""
    done, new = [], set()
    ids = {b['id']: b for b in boxes(p)}
    for dac in [b for b in boxes(p) if is_dac(b)]:
        lines = p.setdefault('lines', [])
        into = [l['patchline'] for l in lines if l['patchline']['destination'][0] == dac['id']]
        sound = [l for l in into if outlet_type(ids[l['source'][0]], l['source'][1]) in SIGNAL]
        if not sound or any(ids[l['source'][0]]['maxclass'] == 'live.gain~' for l in sound):
            continue
        sources, replaced = {}, []
        for l in sound:
            s = ids[l['source'][0]]
            inlet = l['destination'][1]
            if s['maxclass'] == 'gain~':
                ins = [m['patchline'] for m in lines if m['patchline']['destination'][0] == s['id']]
                outs = [m['patchline'] for m in lines if m['patchline']['source'][0] == s['id']]
                if all(m['destination'][1] == 0 for m in ins) and all(
                        m['source'][1] == 0 and is_dac(ids[m['destination'][0]]) for m in outs):
                    sources.setdefault(inlet, []).extend((m['source'][0], m['source'][1]) for m in ins)
                    if s['id'] not in replaced:
                        replaced.append(s['id'])
                    continue
            sources.setdefault(inlet, []).append(tuple(l['source']))
        inlets = sorted(sources)
        ch = max(len(inlets), 1)
        d = rect(dac)
        if replaced:
            g = rect(ids[replaced[0]])
            r = [g[0], g[1], 135.0, 41.0]
        else:       # the dac moves down; open_up() makes room below it
            r = [d[0], d[1], 135.0, 41.0]
            dac['patching_rect'] = [d[0], d[1] + 41.0 + GAP, d[2], d[3]]
        gid = new_id(p, set(taken) | new)
        gain = live_gain(gid, r, ch)
        new.add(gid)
        drop = set(replaced)
        p['lines'] = [l for l in lines if l['patchline']['source'][0] not in drop and l['patchline']['destination'][0] not in drop
                      and not (l['patchline']['destination'][0] == dac['id'] and l['patchline'] in sound)]
        p['boxes'] = [b for b in p['boxes'] if b['box']['id'] not in drop]
        p['boxes'].insert(0, {'box': gain})
        for k, inlet in enumerate(inlets):
            for s in dict.fromkeys(sources[inlet]):
                p['lines'].append(cord(s[0], s[1], gid, k))
            p['lines'].append(cord(gid, k, dac['id'], inlet))
        ids = {b['id']: b for b in boxes(p)}
        done.append(f"live.gain~ {ch} ch before {text(dac) or dac['maxclass']}" + (f" (was gain~ {', '.join(replaced)})" if replaced else ''))
    return done, new


# ------------------------------------------------------------------ cords, page
def hide_cords(p):
    """A cord to or from a hidden box gets hidden itself (Max shows it otherwise)."""
    hidden = {b['id'] for b in boxes(p) if b.get('hidden')}
    n = 0
    for l in (l['patchline'] for l in p.get('lines', [])):
        if (l['source'][0] in hidden or l['destination'][0] in hidden) and not l.get('hidden'):
            l['hidden'] = 1
            n += 1
    return [f'{n} cords of hidden boxes hidden'] if n else []


def grey(c):
    c = pd.color(c)
    return c and max(c[:3]) - min(c[:3]) < 0.04 and (c[0] > 0.8 or c[0] < 0.2)


def theme_page(p):
    """The page takes the theme's colour: a fixed page colour goes, and with it the white, grey or black text that was only
    there for that page; coloured text and text on panels keep their colour."""
    keys = [k for k in ('bgcolor', 'editing_bgcolor', 'locked_bgcolor') if k in p]
    if not keys:
        return []
    for k in keys:
        p.pop(k)
    panels = [rect(b) for b in boxes(p) if b['maxclass'] in ('panel', 'fpic')]
    n = 0
    for b in boxes(p):
        if b['maxclass'] != 'comment' or any(inside(rect(b), r) for r in panels):
            continue
        cols = [b[k] for k in ('textcolor', 'frgb') if k in b]
        if cols and all(grey(c) for c in cols) and not b.get('bgcolor'):
            b.pop('textcolor', None)
            b.pop('frgb', None)
            n += 1
    return [f'fixed page colour removed ({", ".join(keys)}); {n} comments take the theme\'s text colour']


def subpatchers(p):
    for b in boxes(p):
        if isinstance(b.get('patcher'), dict) and b['maxclass'] != 'bpatcher':
            yield b['patcher']
            yield from subpatchers(b['patcher'])


def bounds(bs):
    shown = [rect(b) for b in bs if not b.get('hidden')] or [rect(b) for b in bs]
    if not shown:
        return 0.0, 0.0, 0.0, 0.0
    return (min(r[0] for r in shown), min(r[1] for r in shown),
            max(r[0] + r[2] for r in shown), max(r[1] + r[3] for r in shown))


def restyle_body(p, skip=()):
    """Zoom to 13, fonts, line up, move apart: one patcher (the main one without its header, or a subpatcher)."""
    x0, y0, _, _ = bounds(boxes(p))
    zoom(p, 13.0 / body_px(p) if body_px(p) < 13.0 else 1.0, x0, y0)
    ui_boxes(p)
    fit_text(p)
    line_up(p, skip)
    open_up(p, skip)


# ------------------------------------------------------------------ the whole change
def style(data, name):
    """Restyle one help (the parsed .maxhelp). Returns a list of notes, or None if it is left alone."""
    p = data['patcher']
    if only_bpatcher(p) or any(b.get('varname') == V['license'] for b in boxes(p)):
        return None
    notes = []
    digest_ref, seealso = refpage(name)
    h = find_header(p, name)
    head = [h[k] for k in ('title', 'digest', 'description', 'ref', 'panel') if h.get(k)]
    head += h['badge'] + h['old'] + h['see'] + h['autohelp']
    head_ids = {b['id'] for b in head}
    texts = {k: text(h[k]) for k in ('title', 'digest', 'description') if h.get(k)}
    kept = None
    if h.get('description') and h['description'].get('varname') == 'autohelp_top_description':
        shown = refpage_description(name)       # autohelp showed this in place of the box's own text
        if shown and norm(shown) == norm(texts['description']):
            shown = source_description(name)    # the page repeats the box (tap.colorspace: credits): the source has the description
        if shown and norm(shown) != norm(texts['description']):
            kept = copy.deepcopy(h['description'])  # the box's own text (tap.colorspace: the credits) stays in the help
            kept.pop('varname', None)
            texts['description'] = shown
    if h['old']:
        notes.append('2.x header picture and "by timothy place" replaced (the licence line names the author)')
    if h['autohelp']:
        notes.append('autohelp removed: header, reference link and See Also work by themselves')
    p['lines'] = [l for l in p.get('lines', []) if l['patchline']['source'][0] not in head_ids
                  and l['patchline']['destination'][0] not in head_ids]
    p['boxes'] = [b for b in p['boxes'] if b['box']['id'] not in head_ids]
    taken = set(head_ids)
    authors = {rc.key(l['patchline']) for l in p['lines']}
    notes += theme_page(p)
    # the body: zoom to 13, audio out, See Also below the dac, line up, move apart
    x0, y0, _, _ = bounds(boxes(p))
    zoom(p, 13.0 / body_px(p) if body_px(p) < 13.0 else 1.0, x0, y0)
    if ui_boxes(p):
        notes.append('object boxes naming a UI class (ezdac~, scope~) made that UI object, at its size')
    fit_text(p)
    gain_notes, gains = audio_out(p, taken)
    notes += gain_notes
    taken |= gains
    k = setting_columns(p, head_ids)
    if k:
        notes.append(f'{k} stacks of settings laid out as columns in a row')
    k = notes_beside(p, head_ids) + heading_in_line(p, head_ids)
    n = flow_down(p, head_ids)
    if n:
        notes.append(f'{n} boxes moved below the boxes that feed them')
    used = set(taken)

    def fresh():
        i = new_id(p, used)
        used.add(i)
        return i
    dacs = [b for b in boxes(p) if is_dac(b)]
    _, _, bx1, by1 = bounds(boxes(p))
    if dacs:
        d = max((rect(b) for b in dacs), key=lambda r: r[1])
        sx, sy = d[0], d[1] + d[3] + 2 * GAP
    else:
        sx, sy = x0, by1 + 3 * GAP
    items = ['(Objects)']
    for s in seealso:
        items += [',', s]
    see_panel = {'id': fresh(), 'maxclass': 'panel', 'numinlets': 1, 'numoutlets': 0, 'background': 1,
                 'bgcolor': list(SEE_BG), 'border': 1, 'bordercolor': list(SEE_BORDER), 'rounded': 6,
                 'varname': V['see_panel'], 'patching_rect': [sx, sy, 172.0, 60.0]}
    see_title = {'id': fresh(), 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'text': 'See Also:',
                 'fontname': 'Arial', 'fontsize': 13.0, 'fontface': 1, 'textcolor': list(BLACK),
                 'varname': V['see_title'], 'patching_rect': [sx + 6.0, sy + 5.0, 150.0, 21.0]}
    see_menu = {'id': fresh(), 'maxclass': 'umenu', 'numinlets': 1, 'numoutlets': 3, 'outlettype': ['int', '', ''],
                'parameter_enable': 0, 'items': items, 'fontname': 'Arial', 'fontsize': 13.0,
                'varname': V['see_menu'], 'patching_rect': [sx + 6.0, sy + 30.0, 160.0, 23.0]}
    see_help = {'id': fresh(), 'maxclass': 'newobj', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'hidden': 1,
                'text': 'prepend help', 'fontname': 'Arial', 'fontsize': 13.0, 'patching_rect': [sx + 6.0, sy + 64.0, 85.0, 23.0]}
    see_pc = {'id': fresh(), 'maxclass': 'newobj', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'hidden': 1,
              'text': 'pcontrol', 'fontname': 'Arial', 'fontsize': 13.0, 'patching_rect': [sx + 96.0, sy + 64.0, 60.0, 23.0]}
    see = [see_title, see_menu, see_help, see_pc]
    p['boxes'] = [{'box': b} for b in see] + p['boxes'] + [{'box': see_panel}]
    p['lines'] += [cord(see_menu['id'], 1, see_help['id'], 0, True), cord(see_help['id'], 0, see_pc['id'], 0, True)]
    inner = {b['id'] for b in see}
    line_up(p, inner)
    open_up(p, inner)
    _place_see(see_panel, see)
    for sp in subpatchers(p):
        restyle_body(sp)
        r, bottom = bounds(boxes(sp))[2:]
        if sp.get('rect') and r:
            sp['rect'] = [sp['rect'][0], sp['rect'][1], round(min(r + M + TOOLBARS[0], WIN_MAX[0])),
                          round(min(bottom + M + TOOLBARS[1], WIN_MAX[1]))]
    x0, y0, x1, y1 = bounds(boxes(p))
    width = page_width(p, inner, x0)      # sets the heights itself: a second fit_text() ran tap.jit.motion2 away
    open_up(p, inner)
    _place_see(see_panel, see)
    x0, y0, x1, y1 = bounds(boxes(p))
    # the header
    title_t, digest_t = name, digest_ref or texts.get('digest') or ''
    desc_t = texts.get('description') or ''
    left, top = M, M
    tx = left + PAD
    dw = width - 3 * PAD - LOGO_PX
    title = {'id': fresh(), 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'text': title_t, 'fontname': 'Arial',
             'fontsize': 24.0, 'fontface': 1, 'textcolor': list(BLACK), 'varname': V['title'],
             'patching_rect': [tx, top + 6.0, min(dw, round(pd.text_width(title_t, 24.0, pd.font_table('arial', 1)) + 12.5)), 33.0]}
    ref_t = f'open {name} reference'
    ref_w = round(pd.text_width(ref_t, 13.0, pd.font_table('arial', 2)) + 10.0)
    ref = {'id': fresh(), 'maxclass': 'textbutton', 'numinlets': 1, 'numoutlets': 3, 'outlettype': ['', '', 'int'],
           'parameter_enable': 0, 'text': ref_t, 'fontname': 'Arial', 'fontsize': 13.0, 'fontface': 2, 'fontlink': 1,
           'underline': 1, 'varname': V['ref'], 'bgcolor': list(CLEAR), 'bgoncolor': list(CLEAR),
           'bgovercolor': list(CLEAR), 'bgoveroncolor': list(CLEAR), 'bordercolor': list(CLEAR),
           'textcolor': list(LINK), 'textoncolor': list(LINK), 'textovercolor': list(LINK_OVER),
           'textoveroncolor': list(LINK_OVER), 'spacing_x': 0.0, 'spacing_y': 0.0,
           'patching_rect': [tx - 2.0, top + 6.0 + 33.0, ref_w, 20.0]}
    dh, dn = height(digest_t, dw)
    digest = {'id': fresh(), 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'text': digest_t, 'fontname': 'Arial',
              'fontsize': 13.0, 'textcolor': list(INK), 'varname': V['digest'],
              'patching_rect': [tx, top + 6.0 + 33.0 + 20.0 + 4.0, dw, dh]}
    if dn > 1:
        digest['linecount'] = dn
    else:       # as wide as its text, as the user narrowed it (tap.convolve~, 2026-12-22)
        digest['patching_rect'][2] = min(dw, round(pd.text_width(digest_t, 13.0, pd.font_table('arial', 0)) + 12.5))
    text_bottom = top + 6.0 + 33.0 + 20.0 + 4.0 + dh
    head_h = max(text_bottom - top, LOGO_PX + 2 * PAD) + PAD
    logo = {'id': fresh(), 'maxclass': 'fpic', 'numinlets': 1, 'numoutlets': 0, 'autofit': 1, 'pic': LOGO,
            'varname': V['logo'], 'patching_rect': [left + width - PAD - LOGO_PX, top + (head_h - LOGO_PX) / 2, LOGO_PX, LOGO_PX]}
    ref_bang = {'id': fresh(), 'maxclass': 'newobj', 'numinlets': 1, 'numoutlets': 1, 'outlettype': ['bang'], 'hidden': 1,
                'text': 't b', 'fontname': 'Arial', 'fontsize': 13.0,
                'patching_rect': [tx + ref_w + 20.0, top + 6.0 + 33.0, 30.0, 23.0]}
    ref_msg = {'id': fresh(), 'maxclass': 'message', 'numinlets': 2, 'numoutlets': 1, 'outlettype': [''], 'hidden': 1,
               'text': f';\rmax showdoc {name}.maxref.xml', 'fontname': 'Arial', 'fontsize': 13.0,
               'patching_rect': [tx + ref_w + 56.0, top + 6.0 + 33.0, 160.0, 23.0]}
    panel = {'id': fresh(), 'maxclass': 'panel', 'numinlets': 1, 'numoutlets': 0, 'background': 1, 'mode': 1,
             'grad1': list(GREEN1), 'grad2': list(GREEN2), 'bgfillcolor_type': 'gradient',
             'bgfillcolor_color1': list(GREEN1), 'bgfillcolor_color2': list(GREEN2), 'bgfillcolor_color': list(GREEN1),
             'bgfillcolor_angle': 270.0, 'bgfillcolor_proportion': 0.5, 'bgcolor': list(GREEN1), 'rounded': 8,
             'varname': V['panel'], 'patching_rect': [left, top, width, head_h]}
    y = top + head_h + 2 * GAP
    head_boxes = [title, ref, digest, logo, ref_bang, ref_msg]
    if desc_t:
        dh2, dn2 = height(desc_t, width)
        desc = {'id': fresh(), 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'text': desc_t, 'fontname': 'Arial',
                'fontsize': 13.0, 'varname': V['description'], 'patching_rect': [left, y, width, dh2]}
        if dn2 > 1:
            desc['linecount'] = dn2
        head_boxes.append(desc)
        y += dh2 + 2 * GAP
    y += GAP
    dx, dy = left - x0, y - y0
    for b in boxes(p):
        r = rect(b)
        b['patching_rect'] = [round(r[0] + dx, 1), round(r[1] + dy, 1), r[2], r[3]]
    for l in p.get('lines', []):
        m = l['patchline'].get('midpoints')
        if m:
            l['patchline']['midpoints'] = [round(v + (dx if k % 2 == 0 else dy), 1) for k, v in enumerate(m)]
    _, _, _, by1 = bounds(boxes(p))
    if kept:        # the old description box's own text, at the end of the help
        kh, kn = height(text(kept), width)
        kept.update({'fontname': 'Arial', 'fontsize': 13.0, 'patching_rect': [left, by1 + 3 * GAP, width, kh]})
        kept.pop('linecount', None)
        if kn > 1:
            kept['linecount'] = kn
        p['boxes'].insert(0, {'box': kept})
        by1 += 3 * GAP + kh
    ly = by1 + 3 * GAP
    lh, ln = height(LICENSE, width, 12.0)
    lic = {'id': fresh(), 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'text': LICENSE, 'fontname': 'Arial',
           'fontsize': 12.0, 'varname': V['license'], 'patching_rect': [left, ly, width, lh]}
    if ln > 1:
        lic['linecount'] = ln
    # file order: the first box is drawn in front, so panels go last
    p['boxes'] = [{'box': b} for b in head_boxes + [lic]] + p['boxes'] + [{'box': panel}]
    p['lines'] += [cord(ref['id'], 0, ref_bang['id'], 0, True), cord(ref_bang['id'], 0, ref_msg['id'], 0, True)]
    notes += hide_cords(p)
    for sub in subpatchers(p):
        notes += hide_cords(sub)
    # cords: the authors' keep their way; ours (and authors' that now run through a box) get right angles
    keep = set(authors)
    ids = {b['id']: b for b in boxes(p)}
    rects = [b['patching_rect'] for b in ids.values() if b['maxclass'] not in rc.OPEN]
    for l in (l['patchline'] for l in p['lines']):
        if rc.key(l) in keep and not l.get('midpoints'):
            s, e = rc.ends(l, ids)
            others = [r for r in rects if not all(r[0] < q[0] < r[0] + r[2] and r[1] < q[1] < r[1] + r[3] for q in (s, e))]
            if rc.through([s, e], others):
                keep.discard(rc.key(l))
    rc.patcher(p, keep, True)
    _, _, x1, _ = bounds(boxes(p))
    r = p.get('rect') or [80.0, 80.0, 600.0, 600.0]
    w = max(x1, left + width) + M + TOOLBARS[0]
    hgt = ly + lh + M + TOOLBARS[1]
    p['rect'] = [max(r[0], 60.0), max(r[1], 60.0), round(min(w, WIN_MAX[0])), round(min(hgt, WIN_MAX[1]))]
    p['enablehscroll'] = p['enablevscroll'] = 1
    p.pop('defrect', None)
    hd.fonts(p)
    lic['fontsize'] = 12.0      # fine print: one step below the text, still the guideline's smallest size
    return notes


def _place_see(panel, inner):
    """The See Also boxes where their panel ended up."""
    r = rect(panel)
    title, menu, helpb, pc = inner
    title['patching_rect'] = [r[0] + 6.0, r[1] + 5.0, 150.0, 21.0]
    menu['patching_rect'] = [r[0] + 6.0, r[1] + 30.0, 160.0, 23.0]
    helpb['patching_rect'] = [r[0] + 6.0, r[1] + r[3] + 4.0, 85.0, 23.0]
    pc['patching_rect'] = [r[0] + 96.0, r[1] + r[3] + 4.0, 60.0, 23.0]


# ------------------------------------------------------------------ the check
def problems(data, name):
    p = data['patcher']
    if only_bpatcher(p):
        return []
    bs = boxes(p)
    by_var = {b.get('varname'): b for b in bs if b.get('varname')}
    ids = {b['id']: b for b in bs}
    bad = []
    for k in ('title', 'digest', 'ref', 'panel', 'logo', 'see_menu', 'license'):
        if V[k] not in by_var:
            bad.append(f'{name}: no {V[k]}')
    if any(b['maxclass'] == 'newobj' and text(b).strip() == 'autohelp' for b in bs):
        bad.append(f'{name}: autohelp (it lays the header and See Also out again in Max)')
    panel = by_var.get(V['panel'])
    if panel and panel.get('grad1') != GREEN1:
        bad.append(f'{name}: header panel not green')
    t = by_var.get(V['title'])
    if t and t.get('textcolor') != BLACK:
        bad.append(f'{name}: title not black')
    logo = by_var.get(V['logo'])
    if panel and logo and not inside(rect(logo), rect(panel)):
        bad.append(f'{name}: the logo is not on the header')
    lines = [l['patchline'] for l in p.get('lines', [])]

    def goes(src, dst_text):
        return any(l['source'][0] == src and dst_text in text(ids[l['destination'][0]]) for l in lines)
    ref = by_var.get(V['ref'])
    if ref and not any(l['source'][0] == ref['id'] and goes(l['destination'][0], f'max showdoc {name}.maxref.xml') for l in lines):
        bad.append(f'{name}: the reference link opens nothing')
    menu = by_var.get(V['see_menu'])
    if menu and not any(l['source'][0] == menu['id'] and goes(l['destination'][0], 'pcontrol') for l in lines):
        bad.append(f'{name}: the See Also menu opens nothing')
    for dac in (b for b in bs if is_dac(b)):
        for l in (l for l in lines if l['destination'][0] == dac['id']):
            s = ids.get(l['source'][0])
            if s and outlet_type(s, l['source'][1]) in SIGNAL and s['maxclass'] != 'live.gain~':
                bad.append(f'{name}: sound into {dac["maxclass"]} without live.gain~ (from {text(s) or s["maxclass"]})')
                break
    if any(k in p for k in ('bgcolor', 'editing_bgcolor', 'locked_bgcolor')):
        bad.append(f"{name}: fixed page colour (not the theme's)")
    hidden = {b['id'] for b in bs if b.get('hidden')}
    shown = [l for l in lines if not l.get('hidden') and (l['source'][0] in hidden or l['destination'][0] in hidden)]
    if shown:
        bad.append(f'{name}: {len(shown)} cords of hidden boxes are shown')
    lic = by_var.get(V['license'])
    if lic and (lic.get('fontname'), lic.get('fontsize')) != ('Arial', 12.0):
        bad.append(f'{name}: licence line not Arial 12')
    small = [b for b in bs if b['maxclass'] in hd.FONTED and not b.get('hidden') and pd.font_px(b, p) < 12.0]
    if small:
        bad.append(f'{name}: {len(small)} boxes with text below 12')
    sol = solid(p, {by_var[V[k]]['id'] for k in ('see_title', 'see_menu') if V[k] in by_var}
                | {b['id'] for b in bs if panel and b is not panel and inside(rect(b), rect(panel))})
    touch = [(a['id'], b['id']) for i, a in enumerate(sol) for b in sol[i + 1:]
             if overlap(rect(a), rect(b))[0] > 1.0 and overlap(rect(a), rect(b))[1] > 1.0]
    if touch:
        bad.append(f'{name}: {len(touch)} pairs of boxes lie on each other, e.g. {touch[0]}')
    flat = [b['id'] for b in bs if ui_class(b) and rect(b)[3] < 0.6 * UI_SIZE[ui_class(b)][1]]
    if flat:
        bad.append(f'{name}: {len(flat)} object boxes name a UI class but are sized as text (Max draws them larger), e.g. {flat[0]}')
    gains = [b for b in bs if b['maxclass'] == 'live.gain~' and b.get('saved_attribute_attributes', {}).get('valueof', {})
             .get('parameter_initial') not in (None, [GAIN_DB])]
    if gains:
        bad.append(f'{name}: live.gain~ does not start at {GAIN_DB} dB ({gains[0]["id"]})')
    up = upward(p)
    if up:
        bad.append(f'{name}: {len(up)} cords run upward into the box they feed, e.g. {up[0]}')
    far = [b['id'] for b in bs if rect(b)[0] > FAR or rect(b)[1] > 2 * FAR]
    if far:
        bad.append(f'{name}: {len(far)} boxes far off the page, e.g. {far[0]} at {rect(ids[far[0]])[:2]}')
    r = p.get('rect')
    if lic and r and rect(lic)[1] + rect(lic)[3] + TOOLBARS[1] > r[3] + 0.5 and r[3] < WIN_MAX[1]:
        bad.append(f'{name}: the window does not reach the licence line')
    return bad


# ------------------------------------------------------------------ files
def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save(path, data):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(data, indent='\t', ensure_ascii=False) + '\n')


def name_of(path):
    return os.path.basename(path)[:-len('.maxhelp')]


def self_test():
    errors = []
    p = {'patcher': {'rect': [0, 0, 400, 400], 'boxes': [], 'lines': [], 'bgcolor': [0.1, 0.1, 0.1, 1.0]}}

    def add(**b):
        b.setdefault('numinlets', 1)
        b.setdefault('numoutlets', 0)
        p['patcher']['boxes'].append({'box': b})
        return b
    add(id='obj-1', maxclass='comment', text='tap.x~', fontsize=20.0, patching_rect=[10.0, 8.0, 200.0, 30.0])
    add(id='obj-2', maxclass='comment', text='a test object', fontsize=10.0, patching_rect=[10.0, 36.0, 200.0, 18.0])
    add(id='obj-3', maxclass='newobj', text='tap.x~', numinlets=1, numoutlets=1, outlettype=['signal'],
        fontsize=10.0, patching_rect=[20.0, 120.0, 60.0, 18.0])
    add(id='obj-4', maxclass='ezdac~', numinlets=2, patching_rect=[20.0, 160.0, 45.0, 45.0])
    add(id='obj-5', maxclass='message', text='go', numoutlets=1, outlettype=[''], fontsize=10.0,
        patching_rect=[24.0, 90.0, 30.0, 18.0])     # almost in line with obj-3, and touching it once zoomed
    add(id='obj-6', maxclass='newobj', text='autohelp', hidden=1, patching_rect=[300.0, 300.0, 60.0, 18.0])
    add(id='obj-7', maxclass='newobj', text='loadbang', hidden=1, numoutlets=1, outlettype=['bang'],
        patching_rect=[300.0, 60.0, 60.0, 18.0])
    add(id='obj-8', maxclass='scope~', numinlets=2, patching_rect=[70.0, 120.0, 80.0, 40.0])  # on its sender (tap.303~ 2026-12-21)
    p['patcher']['lines'] = [cord('obj-3', 0, 'obj-4', 0), cord('obj-3', 0, 'obj-4', 1), cord('obj-5', 0, 'obj-3', 0),
                             cord('obj-7', 0, 'obj-5', 0), cord('obj-3', 0, 'obj-8', 0)]
    add(id='obj-9', maxclass='message', text='set 1', numoutlets=1, outlettype=[''], fontsize=10.0,
        patching_rect=[120.0, 200.0, 40.0, 18.0])   # feeds tap.x~ from below (user's tap.tapecho~ layout, 2026-12-22)
    p['patcher']['lines'].append(cord('obj-9', 0, 'obj-3', 0))
    before = problems(p, 'tap.x~')
    for want in ('live.gain~', 'no tap_help_license', 'autohelp', 'fixed page colour', 'cords of hidden boxes', 'below 12',
                 'run upward'):
        if not any(want in x for x in before):
            errors.append(f'the old state must fail with "{want}": {before}')
    q = copy.deepcopy(p)
    notes = style(q, 'tap.x~')
    after = problems(q, 'tap.x~')
    if after:
        errors.append(f'after style: {after}')
    if not notes or not any('live.gain~ 2 ch' in n for n in notes):
        errors.append(f'notes: {notes}')
    qb = {b['id']: b for b in boxes(q['patcher'])}
    if len(qb) != len(boxes(q['patcher'])):
        errors.append('two boxes with the same id')
    g = [b for b in qb.values() if b['maxclass'] == 'live.gain~']
    cords = {(l['patchline']['source'][0], l['patchline']['destination'][0]) for l in q['patcher']['lines']}
    if len(g) != 1 or ('obj-3', g[0]['id']) not in cords or (g[0]['id'], 'obj-4') not in cords or ('obj-3', 'obj-4') in cords:
        errors.append(f'live.gain~ wiring: {cords}')
    if ('obj-5', 'obj-3') not in cords or ('obj-7', 'obj-5') not in cords:
        errors.append('an author\'s cord was lost')
    if rect(qb['obj-5'])[0] != rect(qb['obj-3'])[0]:
        errors.append(f'not lined up: {rect(qb["obj-5"])} {rect(qb["obj-3"])}')
    if rect(qb['obj-3'])[1] - (rect(qb['obj-5'])[1] + rect(qb['obj-5'])[3]) < GAP - 0.01:
        errors.append(f'not moved apart: {rect(qb["obj-5"])} {rect(qb["obj-3"])}')
    if rect(qb['obj-8'])[1] < rect(qb['obj-3'])[1] + rect(qb['obj-3'])[3] + GAP - 0.01:
        errors.append(f'a box lying on its sender must go below it: {rect(qb["obj-8"])} {rect(qb["obj-3"])}')
    if rect(qb['obj-3'])[1] < rect(qb['obj-9'])[1] + rect(qb['obj-9'])[3]:
        errors.append(f'the object must go below the box that feeds it: {rect(qb["obj-3"])} {rect(qb["obj-9"])}')
    see = next(b for b in qb.values() if b.get('varname') == V['see_panel'])
    dac = qb['obj-4']
    if not (rect(see)[1] > rect(dac)[1] + rect(dac)[3] and abs(rect(see)[0] - rect(dac)[0]) < 1):
        errors.append(f'See Also not below the dac: {rect(see)} {rect(dac)}')
    lic = [b for b in qb.values() if b.get('varname') == V['license']]
    if [(b.get('fontname'), b.get('fontsize')) for b in lic] != [('Arial', 12.0)]:
        errors.append(f'licence line not Arial 12: {lic}')
    r = copy.deepcopy(q)          # the first prototype's link: Max has no "openref" (user's Max console, 2026-12-21)
    for b in boxes(r['patcher']):
        if 'max showdoc' in text(b):
            b['text'] = ';\rmax openref tap.x~'
    if not any('reference link opens nothing' in x for x in problems(r, 'tap.x~')):
        errors.append('a link sending "max openref" must fail')
    if style(q, 'tap.x~') is not None:
        errors.append('a styled help must be left alone the second time')
    # a gain~ that is the output gain becomes the live.gain~
    r = copy.deepcopy(p)
    r['patcher']['boxes'].append({'box': {'id': 'obj-8', 'maxclass': 'gain~', 'numinlets': 2, 'numoutlets': 2,
                                          'outlettype': ['signal', ''], 'patching_rect': [20.0, 140.0, 30.0, 60.0]}})
    r['patcher']['lines'] = [cord('obj-3', 0, 'obj-8', 0), cord('obj-8', 0, 'obj-4', 0), cord('obj-8', 0, 'obj-4', 1)]
    style(r, 'tap.x~')
    if any(b['maxclass'] == 'gain~' for b in boxes(r['patcher'])) or problems(r, 'tap.x~'):
        errors.append(f'gain~ not replaced: {problems(r, "tap.x~")}')
    # two boxes at the same place in one row part (the left one stayed with the right one: runaway, tap.chime.voices~)
    two = {'boxes': [{'box': {'id': i, 'maxclass': 'comment', 'text': 'x', 'patching_rect': [10.0, 10.0, 200.0, 21.0]}}
                     for i in ('obj-1', 'obj-2')], 'lines': []}
    open_up(two)
    xs = sorted(rect(b)[0] for b in boxes(two))
    if xs != [10.0, 10.0 + 200.0 + GAP]:
        errors.append(f'two boxes at one place: {xs}')
    far = copy.deepcopy(q)
    boxes(far['patcher'])[-2]['patching_rect'][0] = 5000.0
    if not any('far off the page' in x for x in problems(far, 'tap.x~')):
        errors.append('a box at x 5000 must fail')
    gap = {'boxes': [{'box': {'id': 'obj-1', 'maxclass': 'message', 'text': 'a', 'patching_rect': [10.0, 10.0, 40.0, 23.0]}},
                     {'box': {'id': 'obj-2', 'maxclass': 'message', 'text': 'b', 'patching_rect': [10.0, 333.0, 40.0, 23.0]}}],
           'lines': []}
    close_gaps(gap)
    if rect(boxes(gap)[1])[1] != 10.0 + 23.0 + 3 * GAP:
        errors.append(f'an empty band of 300 px must close: {rect(boxes(gap)[1])}')
    # a box the author wrapped on purpose keeps its width (tap.jit.motion2: 64 in a row)
    w = {'boxes': [{'box': {'id': 'obj-1', 'maxclass': 'newobj', 'text': 'tap.jit.motion2', 'fontsize': 13.0,
                            'patching_rect': [10.0, 10.0, 22.0, 92.0]}}], 'lines': []}
    fit_text(w)
    if rect(boxes(w)[0])[2] != 22.0:
        errors.append(f'a wrapped box was widened: {rect(boxes(w)[0])}')
    # boxes as wide as their text; a column of three stays; an ezdac~ typed into an object box is the ezdac~ (tap.vca~)
    t = {'boxes': [{'box': {'id': 'obj-1', 'maxclass': 'newobj', 'text': 'adc~', 'fontsize': 13.0, 'numinlets': 1,
                            'numoutlets': 2, 'patching_rect': [10.0, 10.0, 260.0, 23.0]}},
                   {'box': {'id': 'obj-2', 'maxclass': 'comment', 'text': 'audio on', 'fontsize': 13.0,
                            'patching_rect': [10.0, 40.0, 260.0, 21.0]}},
                   {'box': {'id': 'obj-6', 'maxclass': 'newobj', 'text': 'ezdac~', 'fontsize': 13.0, 'numinlets': 2,
                            'numoutlets': 0, 'patching_rect': [10.0, 300.0, 140.8, 23.0]}}]
         + [{'box': {'id': f'obj-{k}', 'maxclass': 'message', 'text': 'clear', 'fontsize': 13.0, 'numoutlets': 1,
                     'patching_rect': [300.0, 10.0 + 29.0 * k, 238.0, 23.0]}} for k in (3, 4, 5)], 'lines': []}
    ui_boxes(t)
    fit_text(t)
    tb = {b['id']: b for b in boxes(t)}
    if not 40.0 < rect(tb['obj-1'])[2] < 70.0 or not 50.0 < rect(tb['obj-2'])[2] < 90.0:
        errors.append(f'wide boxes not narrowed to their text: {rect(tb["obj-1"])} {rect(tb["obj-2"])}')
    if [rect(tb[f'obj-{k}'])[2] for k in (3, 4, 5)] != [238.0] * 3:
        errors.append('a column of three message boxes of one width must keep it')
    if tb['obj-6']['maxclass'] != 'ezdac~' or rect(tb['obj-6'])[2:] != [45.0, 45.0]:
        errors.append(f'ezdac~ in an object box: {tb["obj-6"]}')
    u = copy.deepcopy(q)
    u['patcher']['boxes'].append({'box': {'id': 'obj-99', 'maxclass': 'newobj', 'text': 'scope~', 'numinlets': 2,
                                          'numoutlets': 0, 'patching_rect': [400.0, 900.0, 140.8, 23.0]}})
    if not any('UI class' in x for x in problems(u, 'tap.x~')):
        errors.append('a scope~ sized as text must fail')
    for b in boxes(u['patcher']):
        if b['maxclass'] == 'live.gain~':
            b['saved_attribute_attributes']['valueof']['parameter_initial'] = [-12]
    if not any('does not start at' in x for x in problems(u, 'tap.x~')):
        errors.append('a live.gain~ at -12 dB must fail')
    # the user's round-4 decisions (tap.convolve~, tap.comb~, tap.tapecho~, 2026-12-22)
    def b(i, c, t, r, **k):
        return {'box': dict(id=i, maxclass=c, text=t, patching_rect=r, numinlets=2, numoutlets=1, fontsize=13.0, **k)}
    st = {'boxes': [b('obj-1', 'newobj', 'tap.x~', [10.0, 600.0, 80.0, 23.0])], 'lines': []}
    for k, (name, y) in enumerate((('mix', 300.0), ('gain', 400.0), ('predelay', 500.0))):
        st['boxes'] += [b(f'obj-l{k}', 'comment', name, [300.0, y, 60.0, 21.0]), b(f'obj-c{k}', 'flonum', '', [300.0, y + 27.0, 58.0, 23.0]),
                        b(f'obj-m{k}', 'message', name + ' $1', [300.0, y + 56.0, 70.0, 23.0])]
        st['lines'] += [{'patchline': {'source': [f'obj-c{k}', 0], 'destination': [f'obj-m{k}', 0]}},
                        {'patchline': {'source': [f'obj-m{k}', 0], 'destination': ['obj-1', 0]}}]
    longer = copy.deepcopy(st)
    longer['boxes'].append(b('obj-d', 'comment', 'what the gain does, in a longer sentence', [380.0, 427.0, 300.0, 21.0]))
    setting_columns(st)
    sb = {x['id']: x for x in boxes(st)}
    ys = {rect(sb[f'obj-c{k}'])[1] for k in range(3)}
    xs = [rect(sb[f'obj-c{k}'])[0] for k in range(3)]
    if len(ys) != 1 or not xs[0] < xs[1] < xs[2] or rect(sb['obj-l0'])[1] >= rect(sb['obj-c0'])[1] or rect(sb['obj-m0'])[1] <= rect(sb['obj-c0'])[1]:
        errors.append(f'settings not in a row of columns: y {ys}, x {xs}')
    if setting_columns(longer) != 0:
        errors.append('settings with a longer text beside them must stay stacked')
    hd_ = {'boxes': [b('obj-1', 'comment', 'Attributes', [165.0, 178.0, 80.0, 24.0], fontface=1),
                     b('obj-2', 'flonum', '', [184.0, 210.0, 65.0, 23.0])], 'lines': []}
    for x in boxes(hd_):
        x['fontsize'] = 16.0 if x['id'] == 'obj-1' else 13.0
    heading_in_line(hd_)
    if rect(boxes(hd_)[0])[0] != 184.0:
        errors.append(f'heading not in line with its controls: {rect(boxes(hd_)[0])}')
    nb = {'boxes': [b('obj-1', 'flonum', '', [184.0, 462.0, 65.0, 23.0]), b('obj-2', 'comment', 'x ' * 60, [291.0, 462.0, 425.0, 36.0])], 'lines': []}
    notes_beside(nb)
    if rect(boxes(nb)[1])[2] != NOTE_W:
        errors.append(f'a long comment beside a control must be {NOTE_W} wide: {rect(boxes(nb)[1])}')
    pw = {'boxes': [b('obj-1', 'newobj', 'tap.x~', [10.0, 10.0, 600.0, 23.0]), b('obj-2', 'comment', 'Try: ' * 80, [10.0, 50.0, 900.0, 51.0])], 'lines': []}
    w_ = page_width(pw)
    if w_ != 600.0 or rect(boxes(pw)[1])[2] != 600.0:
        errors.append(f'the page must be as wide as its controls, the long text wrapped to it: {w_} {rect(boxes(pw)[1])}')
    row = {'boxes': [b('obj-1', 'newobj', 'tap.x~', [10.0, 10.0, 600.0, 23.0]), b('obj-2', 'comment', 'Try: ' * 80, [10.0, 50.0, 900.0, 36.0]),
                     b('obj-3', 'message', 'go', [10.0, 92.0, 40.0, 23.0])], 'lines': []}
    w_ = page_width(row)
    if w_ != 900.0 or rect(boxes(row)[1])[2] != 900.0:
        errors.append(f'a long text with boxes right below it keeps its width, the page follows it: {w_} {rect(boxes(row)[1])}')
    tt = [x for x in boxes(q['patcher']) if x.get('varname') == V['title']]
    if not tt or rect(tt[0])[2] > 150.0:
        errors.append(f'the title box must be as wide as its text: {tt and rect(tt[0])}')
    lb = {'boxes': [{'box': {'id': 'obj-1', 'maxclass': 'message', 'text': 'a', 'patching_rect': [10.0, 10.0, 50.0, 23.0]}},
                    {'box': {'id': 'obj-2', 'maxclass': 'message', 'text': 'chord', 'patching_rect': [14.0, 60.0, 50.0, 23.0]}},
                    {'box': {'id': 'obj-3', 'maxclass': 'comment', 'text': 'no arguments', 'patching_rect': [84.0, 60.0, 200.0, 21.0]}}], 'lines': []}
    line_up(lb)
    if rect(boxes(lb)[1])[0] != 10.0 or rect(boxes(lb)[2])[0] != 80.0:
        errors.append(f'a label must move with its box: {rect(boxes(lb)[1])} {rect(boxes(lb)[2])}')
    # the real tap.jit.motion2 help (a row of 64 narrow boxes) ran away three times (2026-12-22): it must stay on the page
    mp = os.path.join(ROOT, 'help', 'tap.jit.motion2.maxhelp')
    if os.path.exists(mp):
        md = load(mp)
        if style(md, 'tap.jit.motion2') is not None and any('far off' in x for x in problems(md, 'tap.jit.motion2')):
            errors.append('tap.jit.motion2 runs off the page')
    # the real old tap.comb~ help (from git) fails
    import subprocess
    old = subprocess.run(['git', '-C', ROOT, 'show', 'a2c5daf:help/tap.comb~.maxhelp'], capture_output=True, text=True)
    if old.returncode == 0 and not problems(json.loads(old.stdout), 'tap.comb~'):
        errors.append('the old tap.comb~ help passes')
    print('self-test:', 'ok' if not errors else '\n'.join(errors))
    return 1 if errors else 0


def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    if argv == ['--self-test']:
        return self_test()
    write, out = False, None
    files = []
    while argv:
        a = argv.pop(0)
        if a == '--write':
            write = True
        elif a == '--out' and argv:
            out = argv.pop(0)
        elif a.startswith('-'):
            print(__doc__)
            return 2
        else:
            files.append(a)
    files = files or sorted(os.path.join(ROOT, 'help', f) for f in os.listdir(os.path.join(ROOT, 'help')) if f.endswith('.maxhelp'))
    bad = []
    for f in files:
        data, name = load(f), name_of(f)
        if write:
            notes = style(data, name)
            if notes is None:
                continue
            dest = os.path.join(out, os.path.basename(f)) if out else f
            if out:
                os.makedirs(out, exist_ok=True)
            save(dest, data)
            print(f'{name}: styled' + ''.join(f'\n   {n}' for n in notes))
        bad += problems(data, name)
    for b in bad:
        print(b)
    print(f'{len(files)} helps, {len(bad)} problems')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
