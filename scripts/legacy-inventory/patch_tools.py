#!/usr/bin/env python3
"""Small tools for restoring old patchers and help files (fork only, REVIVAL.md section 10).

    python3 scripts/legacy-inventory/patch_tools.py objects FILE...
        object classes used in each patcher (subpatchers included); UI boxes in [brackets]
    python3 scripts/legacy-inventory/patch_tools.py wiring FILE [--name NAME]
        the patch cords of a patcher, as "source [outlet] -> destination [inlet]"; with --name only
        cords that touch a box whose text starts with NAME (subpatchers included)
    python3 scripts/legacy-inventory/patch_tools.py strip-electrotap SRC DST
        writes SRC without the umenu, "b 1" and launch_browser message that opened the dead
        electrotap.com site (old TapTools help files), as tab-indented JSON like the other restored files

FILE can be a Max 5+ JSON patcher or a Max 4 patcher (text "max v2" or binary "pmax"). Files are only
read, except DST. Written 2026-12-04 while restoring tap.filterbank~, tap.limiter~, tap.jit.motion2 and
tap.path.
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mxb2txt  # noqa: E402


def load(path):
    """('json', patcher dict) or ('max4', text)."""
    data = open(path, 'rb').read()
    if data[:8] == b'\x02\x00\x00\x00pmax':
        return 'max4', mxb2txt.to_text(data)
    if data.startswith(b'max v2'):
        return 'max4', data.decode('mac_roman')
    return 'json', json.loads(data.decode('utf-8', 'replace'))['patcher']


def box_text(box):
    """The box text; some Max 5/6 patchers store it as a list of atoms."""
    t = box.get('text') or ''
    return ' '.join(map(str, t)) if isinstance(t, list) else str(t)


def label(box):
    cls = box.get('maxclass', '?')
    text = box_text(box) or box.get('name') or ''
    return f'{cls}: {text[:70]}' if cls in ('newobj', 'message', 'comment', 'bpatcher') else f'[{cls}] {text[:40]}'


def json_objects(p, out):
    for e in p.get('boxes', []):
        b = e['box']
        if b.get('maxclass') == 'newobj':
            t = box_text(b).split()
            if t:
                out[t[0]] += 1
        elif b.get('maxclass') not in ('comment', 'message', 'inlet', 'outlet', 'panel'):
            out['[' + b.get('maxclass', '?') + ']'] += 1
        if 'patcher' in b:
            json_objects(b['patcher'], out)


def json_wiring(p, name, path='', out=None):
    out = [] if out is None else out
    boxes = {e['box']['id']: e['box'] for e in p.get('boxes', [])}
    for e in p.get('lines', []):
        s, d = e['patchline']['source'], e['patchline']['destination']
        bs, bd = boxes.get(s[0], {}), boxes.get(d[0], {})
        if name and not any(box_text(b).startswith(name) for b in (bs, bd)):
            continue
        out.append(f'{path}{label(bs)} [{s[1]}] -> {label(bd)} [{d[1]}]')
    for b in boxes.values():
        if 'patcher' in b:
            json_wiring(b['patcher'], name, path + (box_text(b) or 'p') + '/ ', out)
    return out


def max4_parse(text):
    """Boxes and cords of a Max 4 text patcher, per (sub)patcher.

    Boxes are numbered from the last one created (0) upward within each patcher.
    """
    stack, done = [[[], []]], []
    for st in text.split(';'):
        a = st.split()
        if not a:
            continue
        if a[0] == '#N' and len(a) > 1 and a[1] == 'vpatcher':
            stack.append([[], []])
            continue
        if a[0] != '#P':
            continue
        while len(a) > 2 and a[1] in ('hidden', 'background'):
            a = a[:1] + a[2:]
        kind = a[1]
        if kind == 'connect':
            stack[-1][1].append(a[2:6])
        elif kind == 'pop':
            done.append(stack.pop())
            stack[-1][0].append('[subpatcher]')
        elif kind in ('fasten', 'window', 'toggle_dummy', 'vpreset'):
            continue
        elif kind in ('newex', 'newobj'):
            stack[-1][0].append(' '.join(a[6:])[:70])
        elif kind == 'message':
            stack[-1][0].append('message: ' + ' '.join(a[6:])[:60])
        elif kind == 'comment':
            stack[-1][0].append('comment')
        else:
            stack[-1][0].append('[' + kind + ']')
    done.append(stack.pop())
    return done


def max4_wiring(text, name):
    out = []
    for boxes, cords in max4_parse(text):
        n = len(boxes)
        for c in cords:
            try:
                so, sp, do, dp = map(int, c)
            except ValueError:
                continue
            if not (0 <= n - 1 - so < n and 0 <= n - 1 - do < n):
                continue
            s, d = boxes[n - 1 - so], boxes[n - 1 - do]
            if name and not (s.startswith(name) or d.startswith(name)):
                continue
            out.append(f'{s} [{sp}] -> {d} [{dp}]')
    return out


def strip_electrotap(src, dst):
    d = json.load(open(src, encoding='utf-8'))
    p = d['patcher']
    byid = {e['box']['id']: e['box'] for e in p['boxes']}
    dead = {i for i, b in byid.items()
            if (b.get('maxclass') == 'message' and 'electrotap' in (b.get('text') or ''))
            or (b.get('maxclass') == 'umenu' and 'electrotap' in str(b.get('items', '')))}
    for e in p['lines']:
        s, t = e['patchline']['source'][0], e['patchline']['destination'][0]
        if s in dead and byid[t].get('text') == 'b 1':
            dead.add(t)
    p['boxes'] = [e for e in p['boxes'] if e['box']['id'] not in dead]
    p['lines'] = [e for e in p['lines']
                  if e['patchline']['source'][0] not in dead and e['patchline']['destination'][0] not in dead]
    s = json.dumps(d, indent='\t', ensure_ascii=False)
    if 'electrotap' in s:
        sys.exit('electrotap.com is still referenced; check the file by hand')
    open(dst, 'w', encoding='utf-8').write(s)
    print('removed:', ', '.join(f'{i} {label(byid[i])}' for i in sorted(dead)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    o = sub.add_parser('objects')
    o.add_argument('files', nargs='+')
    w = sub.add_parser('wiring')
    w.add_argument('file')
    w.add_argument('--name', default='')
    s = sub.add_parser('strip-electrotap')
    s.add_argument('src')
    s.add_argument('dst')
    a = ap.parse_args()

    if a.cmd == 'objects':
        for f in a.files:
            kind, p = load(f)
            out = collections.Counter()
            if kind == 'json':
                json_objects(p, out)
            else:
                for boxes, _ in max4_parse(p):
                    for b in boxes:
                        if not b.startswith(('message:', 'comment', '[')):
                            out[b.split()[0]] += 1
            print(os.path.basename(f) + ':', ' '.join(sorted(out)))
    elif a.cmd == 'wiring':
        kind, p = load(a.file)
        print('\n'.join(json_wiring(p, a.name) if kind == 'json' else max4_wiring(p, a.name)))
    else:
        strip_electrotap(a.src, a.dst)


if __name__ == '__main__':
    main()
