#!/usr/bin/env python3
"""Which tap.* objects do old patchers use, and does this fork provide them?

    python3 scripts/legacy-inventory/tap_inventory.py PATCHER_FOLDER [--repo REPO]

Reads every patcher below PATCHER_FOLDER in any of the three formats (Max 4 binary "pmax",
Max 4 text "max v2", Max 5+ JSON) and counts the tap.* object boxes. Each name is then
looked up in this repository (REPO, default: the repository this script is in):

  HAVE        an external (source/projects/) or an abstraction (patchers/) of the package
  MAPPED->x   an old name that init/taptools-objectmappings.txt maps to x
  LOCAL       not in the package, but an abstraction of that name lies in PATCHER_FOLDER
  MISSING     not found: see REVIVAL.md section 10.3

Columns: boxes, files, name, state, example files. Folders named converter-test* (test
copies) are skipped. The patchers are only read, never changed.

Fork only (REVIVAL.md section 10). Taken over from the user's old-patcher project, where
it began as tools/tap_inventory.py with the reader in tools/inventory.py.
"""
import argparse
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mxb2txt  # noqa: E402


def names_text(t):
    """Object names in a Max 4 text patcher."""
    out = []
    for st in t.split(';'):
        a = st.split()
        if len(a) >= 2 and a[0] == '#P':
            while len(a) > 2 and a[1] in ('hidden', 'background'):
                a = a[:1] + a[2:]
            if a[1] in ('newobj', 'newex') and len(a) > 6:
                out.append(a[6])
            elif a[1] == 'user' and len(a) > 2:
                out.append(a[2])
    return out


def names_json(p, out):
    """Object names in a Max 5+ JSON patcher, subpatchers included."""
    for e in p.get('boxes', []):
        b = e['box']
        if b.get('maxclass') == 'newobj':
            t = b.get('text', '').split()
            if t:
                out.append(t[0])
        if 'patcher' in b:
            names_json(b['patcher'], out)


def patcher_names(data):
    """Object names of one file, or None if it is not a patcher."""
    if data[:8] == b'\x02\x00\x00\x00pmax':
        return names_text(mxb2txt.to_text(data))
    if data.startswith(b'max v2'):
        return names_text(data.decode('mac_roman'))
    if data.lstrip()[:1] == b'{' and b'"patcher"' in data[:4000]:
        out = []
        names_json(json.loads(data.decode('utf-8', 'replace'))['patcher'], out)
        return out
    return None


def package_names(repo):
    """Names the package provides, and the old names it maps."""
    have = {d.replace('_tilde', '~') for d in os.listdir(os.path.join(repo, 'source/projects'))}
    pdir = os.path.join(repo, 'patchers')
    if os.path.isdir(pdir):
        have |= {f.rsplit('.', 1)[0] for f in os.listdir(pdir)}
    mapped = {}
    mfile = os.path.join(repo, 'init/taptools-objectmappings.txt')
    if os.path.exists(mfile):
        for line in open(mfile):
            a = line.split()
            if len(a) >= 4 and a[1] == 'objectfile':
                mapped[a[2]] = a[3].rstrip(';')
    return have, mapped


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('folder', help='folder with the old patchers (read only)')
    ap.add_argument('--repo', default=os.path.normpath(os.path.join(os.path.dirname(
        os.path.abspath(__file__)), '..', '..')), help='TapTools-Max repository')
    args = ap.parse_args()

    boxes = collections.Counter()
    files = collections.defaultdict(set)
    local = {}
    for dp, dn, fn in os.walk(args.folder):
        dn[:] = [d for d in dn if 'converter-test' not in d]
        for f in fn:
            if f.startswith('._') or f == '.DS_Store':
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, args.folder)
            try:
                n = patcher_names(open(p, 'rb').read())
            except Exception:
                continue
            if n is None:
                continue
            base = re.sub(r'\.(maxpat|pat|mxb|mxt|help|maxhelp)$', '', f)
            if base.startswith('tap.'):
                local.setdefault(base, rel)
            for x in n:
                if x.startswith('tap.'):
                    boxes[x] += 1
                    files[x].add(rel)

    have, mapped = package_names(args.repo)
    for x, c in boxes.most_common():
        if x in have:
            st = 'HAVE'
        elif x in mapped:
            st = 'MAPPED->' + mapped[x]
        elif x in local:
            st = 'LOCAL ' + local[x]
        else:
            st = 'MISSING'
        print(f'{c:5d} {len(files[x]):4d}  {x:28s} {st}   e.g. {sorted(files[x])[:2]}')


if __name__ == '__main__':
    main()
