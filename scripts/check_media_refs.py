#!/usr/bin/env python3
"""List media files (audio, video, pictures) that patchers and help files refer to, and check them.

Usage:  check_media_refs.py [--known FILE] DIR MAX_RESOURCES [-v]
        check_media_refs.py [--known FILE] --paths-only DIR      (no Max needed: only PATH, e.g. in CI)

DIR            a package or source folder with .maxpat/.maxhelp files (searched recursively)
MAX_RESOURCES  the resources folder of a Max 9 installation (Windows: <WINDOWS>/Program Files/
               Cycling '74/Max 9/resources), whose media are found on every computer by file name

Rule (user, 2026-12-09): media are named by file name only, from Max 9's own media; never a path from
someone's computer. Reported:
  PATH     a full path (/Users/..., /Applications/..., C:/..., Volume:/...): replace by a Max 9 file name
  MISSING  a bare name found neither in MAX_RESOURCES nor in DIR (e.g. a Max 5 .pct that is .png in Max 9)
  ok       (only with -v) found
Format strings, file-type filters and example output also match; read each hit. Exit status 1 when
something is reported that FILE (port-tools/known/media_refs.known: lines "KIND token"; # comments) does
not list.
"""
import json
import os
import re
import sys

EXT = r'(aif|aiff|wav|flac|ogg|mp3|m4a|caf|sd2|au|mov|mp4|avi|m4v|jpg|jpeg|png|gif|pct|pict|tif|tiff|bmp|svg|jxf)'
TOKEN = re.compile(r'[^\s"\'\[\]]*\.' + EXT + r'\b', re.I)
ABSOLUTE = re.compile(r'^([A-Za-z]:|/|[^/]+:/)')
KEYS = ('text', 'pic', 'filename', 'bkgndpict', 'knobpict', 'pictures')


def main():
    args = [a for a in sys.argv[1:] if a != '-v']
    verbose = '-v' in sys.argv
    known = set()
    if args[:1] == ['--known']:
        known = {l.strip() for l in open(args[1], encoding='utf-8') if l.strip() and not l.startswith('#')}
        args = args[2:]
    paths_only = args[:1] == ['--paths-only']
    if paths_only:
        args = args[1:] + [None]
    if len(args) != 2:
        sys.exit(__doc__)
    folder, maxres = args

    present = set()
    for root in (r for r in (maxres, folder) if r):
        for dp, dn, fn in os.walk(root):
            present.update(f.lower() for f in fn)

    refs = {}
    for dp, dn, fn in os.walk(folder):
        for f in fn:
            if not f.endswith(('.maxpat', '.maxhelp')):
                continue
            path = os.path.join(dp, f)
            try:
                doc = json.load(open(path, encoding='utf-8', errors='replace'))
            except ValueError:
                continue

            def walk(patcher):
                for entry in patcher.get('boxes', []):
                    box = entry['box']
                    for k in KEYS:
                        v = box.get(k)
                        for s in (v if isinstance(v, list) else [v]):
                            if not isinstance(s, str):
                                continue
                            for m in TOKEN.finditer(s):
                                t = m.group(0)
                                base = re.split(r'[/\\:]', t)[-1].lower()
                                kind = 'PATH' if ABSOLUTE.match(t) else ('ok' if base in present else 'MISSING')
                                refs.setdefault((kind, t, box.get('maxclass')), set()).add(os.path.relpath(path, folder))
                    if 'patcher' in box:
                        walk(box['patcher'])
            walk(doc['patcher'])

    found = 0
    for (kind, t, cls), files in sorted(refs.items()):
        if kind == 'ok' and not verbose or '%s %s' % (kind, t) in known:
            continue
        if paths_only and kind == 'MISSING':
            continue
        found += kind != 'ok'
        files = sorted(files)
        more = ' (+%d)' % (len(files) - 1) if len(files) > 1 else ''
        print('%-7s %-10s %-48s %s%s' % (kind, cls, t[:48], files[0], more))
    print('found by name: %d' % sum(1 for k in refs if k[0] == 'ok'))
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
