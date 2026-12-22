#!/usr/bin/env python3
"""Is the package whole: every object documented and tested, every tap.* box in a patcher there, every file it loads?

Usage:  check_package.py                 this repository (the sources)
        check_package.py PACKAGE         a built package for Windows as well (get_package.py runs this)
        check_package.py --self-test

Objects are the folders of source/projects and the abstractions in patchers/. Reported (exit status 1):
  no help / no reference page    of an object; reference pages that are not well-formed or have another name
  no unit test                   an external without *_test.cpp
  no such object                 a tap.* box in help/ or patchers/ that the package neither has nor maps (init/)
  no such file                   a script, picture, sound, or patcher (bpatcher, pfft~, poly~) that is neither in the package
                                 nor one of Max's own (MAX_FILES); also a picture a script loads (new Image) that is not in media/
  PICT                           a .pct/.pict picture named in a patcher or script: Max 9 cannot read PICT ("GWorldFromPict: no
                                 longer supported" in Max.exe, 2026-12-18); convert it to PNG (tap.twinsliderui.js)
  no help: SCRIPT                a script in javascript/ that no help uses and that has no help of its own
  wrong externals                PACKAGE only: not exactly one 64-bit Windows external per folder of source/projects
  load order                     an abstraction in patchers/ whose state comes from patcherargs, loadbang or loadmess into a box that
                                 also gets messages from an inlet, while no inlet can ask that source again: a parent that sends from
                                 its own loadbang may come first (no order between them in Max), and the box works in its default state
                                 (tap.ascii, 2026-12-20: tap.itoa still in atoi mode, a folder became "54presets")
Looked at and left: known/package.known, one line per finding as printed ("#" = comment). A line there that is no
longer found is reported too. Pattern: LitterPower's tools/check_package.py; tap.* names: legacy-inventory.
"""
import glob
import json
import os
import re
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'legacy-inventory'))
import tap_inventory  # noqa: E402


def boxes(patcher):
    for e in patcher.get('boxes', []):
        yield e['box']
        if 'patcher' in e['box']:
            yield from boxes(e['box']['patcher'])


# Max 9's own files that the helps load (seen in its resources folder, 2026-12-17)
MAX_FILES = {'helpname.js', 'helpdetails.js', 'helpstarter.js', 'demosound.maxpat', 'bball.mov', 'anton.aif', 'drumloop.aif',
             'vibes-a1.aif', 'defimagetoggle_off.tif', 'defimagetoggle_on.tif'}
LOADS = {'buffer~', 'sfplay~', 'jit.movie', 'jit.qt.movie', 'js', 'jsui', 'v8', 'v8ui', 'fpic'}       # boxes with a file as argument
MESSAGES = {'read', 'importmovie', 'replace', 'open'}                                            # messages with a file
FILE = re.compile(r'[^/:$]+\.(aiff?|wav|mov|mp4|bmp|png|jpe?g|gif|tiff?|pct|pict|js|maxpat|txt|xml)$', re.I)
PICT = re.compile(r'\.(pct|pict)$', re.I)
IMAGE = re.compile(r'new\s+Image\s*\(\s*["\']([^"\']+)["\']')


def names(box):
    """(object name, names of the files) that this box needs."""
    text = box.get('text') or ''
    words = text.split() if isinstance(text, str) else [str(t) for t in text]
    kind = box.get('maxclass')
    if kind == 'newobj' and words:
        files = [w for w in words[1:] if FILE.match(w)] if words[0] in LOADS else []
        if words[0] in ('pfft~', 'poly~') and len(words) > 1:
            files.append(words[1] if words[1].endswith('.maxpat') else words[1] + '.maxpat')
        return words[0], files
    if kind == 'message':
        return None, [w for w in words[1:] if FILE.match(w)] if words and words[0] in MESSAGES else []
    if kind in ('bpatcher', 'jsui', 'js', 'fpic'):
        return None, [f for f in (box.get('name') or box.get('filename') or box.get('pic'),) if f]
    return None, []


def patchers(top):
    for part in ('help', 'patchers'):
        for d, _, fs in sorted(os.walk(os.path.join(top, part))):
            for f in sorted(fs):
                if f.endswith(('.maxhelp', '.maxpat')):
                    yield os.path.join(d, f)


def check_patchers(top, have):
    files = {f for d, _, fs in os.walk(top) if '.git' not in d and 'build' not in d.split(os.sep) for f in fs}
    found = set()
    for path in patchers(top):
        with open(path, encoding='utf-8') as f:
            for box in boxes(json.load(f)['patcher']):
                obj, needs = names(box)
                if obj and obj.startswith('tap.') and obj not in have:
                    found.add('no such object: %s in %s' % (obj, os.path.basename(path)))
                for file in needs:
                    if PICT.search(file):
                        found.add('PICT: %s in %s' % (file, os.path.basename(path)))
                    if file not in files and file not in have and file + '.maxpat' not in files and file.lower() not in MAX_FILES:
                        found.add('no such file: %s in %s' % (file, os.path.basename(path)))
    return found


def check_signal_sends(top):
    """A signal cord into s/send carries nothing: they pass messages only, audio needs send~/receive~ (tap.comb~'s demo was
    silent this way since the original help, 2026-12-22; 0 of Max 9's own 3139 patchers feed a signal into s)."""
    found = set()
    for path in patchers(top):
        with open(path, encoding='utf-8') as f:
            stack = [json.load(f)['patcher']]
        while stack:
            p = stack.pop()
            ids = {b['box'].get('id'): b['box'] for b in p.get('boxes', [])}
            stack += [b['patcher'] for b in ids.values() if isinstance(b.get('patcher'), dict)]
            for line in p.get('lines', []):
                cord = line['patchline']
                src, dst = ids.get(cord['source'][0]), ids.get(cord['destination'][0])
                types = (src or {}).get('outlettype') or []
                if dst and cord['source'][1] < len(types) and types[cord['source'][1]] == 'signal' \
                        and re.match(r'(s|send) \S', str(dst.get('text', ''))):
                    found.add('signal into %s (needs send~) in %s' % (dst['text'], os.path.basename(path)))
    return found


def check_scripts(top):
    """The scripts in javascript/: their pictures, PICT names, and a help that shows each one."""
    found, used = set(), set()
    for path in patchers(top):
        with open(path, encoding='utf-8') as f:
            for box in boxes(json.load(f)['patcher']):
                used.update(n for n in names(box)[1] if n.endswith('.js'))
    folder, media = os.path.join(top, 'javascript'), os.path.join(top, 'media')
    pictures = set(os.listdir(media)) if os.path.isdir(media) else set()
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith('.js'):
            continue
        with open(os.path.join(folder, name), encoding='utf-8') as f:
            text = f.read()
        for picture in IMAGE.findall(text):
            if PICT.search(picture):
                found.add('PICT: %s in %s' % (picture, name))
            elif picture not in pictures and picture.lower() not in MAX_FILES:
                found.add('no such file: %s in %s' % (picture, name))
        if name not in used and not os.path.exists(os.path.join(top, 'help', name[:-3] + '.maxhelp')):
            found.add('no help: ' + name)
    return found


def check_docs(top, objects):
    found = set()
    for o in objects:
        if not os.path.exists(os.path.join(top, 'help', o + '.maxhelp')):
            found.add('no help: ' + o)
        page = os.path.join(top, 'docs', o + '.maxref.xml')
        if not os.path.exists(page):
            found.add('no reference page: ' + o)
            continue
        try:
            name = ET.parse(page).getroot().get('name')
            if name != o:
                found.add('reference page of %s is for %s' % (o, name))
        except ET.ParseError as e:
            found.add('reference page of %s: %s' % (o, e))
    for page in sorted(glob.glob(os.path.join(top, 'docs', '*.maxref.xml'))):     # abstractions' pages too (Min wrote
        if os.path.basename(page)[:-len('.maxref.xml')] in objects:                # one that was not XML, 2026-12-21)
            continue
        try:
            ET.parse(page)
        except ET.ParseError:
            found.add('reference page is not XML: ' + os.path.basename(page))
    return found


def is_windows_x64(path):
    with open(path, 'rb') as f:
        head = f.read(4096)
    if head[:2] != b'MZ' or len(head) < 64:
        return False
    at = struct.unpack_from('<I', head, 60)[0]
    return head[at:at + 6] == b'PE\0\0\x64\x86'


def check_externals(top, externals):
    folder = os.path.join(top, 'externals')
    there = set(os.listdir(folder)) if os.path.isdir(folder) else set()
    want = {e + '.mxe64' for e in externals}
    return ({'external missing: ' + f for f in want - there} | {'not an external of this package: ' + f for f in there - want}
            | {'not a 64-bit Windows external: ' + f for f in want & there if not is_windows_x64(os.path.join(folder, f))})


def main(argv):
    if len(argv) > 1 or any(a.startswith('-') or not os.path.isdir(a) for a in argv):
        print(__doc__)
        return 2
    top = os.path.abspath(argv[0]) if argv else ROOT
    projects = os.path.join(ROOT, 'source', 'projects')
    externals = {d.replace('_tilde', '~') for d in os.listdir(projects) if os.path.isdir(os.path.join(projects, d))}
    abstractions = {f[:-7] for f in os.listdir(os.path.join(top, 'patchers')) if f.endswith('.maxpat')}
    have, mapped = tap_inventory.package_names(ROOT)
    found = check_docs(top, externals | abstractions) | check_patchers(top, have | set(mapped)) | check_scripts(top) | check_load_order(top) | check_signal_sends(top)
    if argv:
        found |= check_externals(top, externals)
    else:
        found |= {'no unit test: ' + d.replace('_tilde', '~') for d in os.listdir(projects)
                  if not any(f.endswith('_test.cpp') for f in os.listdir(os.path.join(projects, d)))}
    with open(os.path.join(HERE, 'known', 'package.known'), encoding='utf-8') as f:
        known = {line.split('#')[0].strip() for line in f} - {''}
    if argv:
        known = {k for k in known if not k.startswith('no unit test')}
    new, gone = sorted(found - known), sorted(known - found)
    for line in new:
        print(line)
    for line in gone:
        print('in known/package.known but fine now, remove it: ' + line)
    print('%d externals, %d abstractions, %d findings (%d more known)' % (len(externals), len(abstractions), len(new) + len(gone), len(known & found)))
    return 1 if new or gone or not externals else 0


LOAD_SOURCES = ('patcherargs', 'loadbang', 'loadmess')


def load_order(patcher, name):
    """Findings 'load order: SOURCE -> BOX in NAME' for one patcher and its subpatchers."""
    found = set()
    bx = {e['box']['id']: e['box'] for e in patcher.get('boxes', [])}
    out = {}
    for e in patcher.get('lines', []):
        ln = e['patchline']
        out.setdefault(ln['source'][0], []).append(ln['destination'][0])

    def below(start):
        """The boxes below start, nearest first (breadth first)."""
        seen, todo = [], list(start)
        while todo:
            i = todo.pop(0)
            for j in out.get(i, []):
                if j not in seen:
                    seen.append(j)
                    todo.append(j)
        return seen
    inlets = [i for i, b in bx.items() if b.get('maxclass') == 'inlet']
    from_inlets = set(below(inlets))
    for i, b in bx.items():
        word = str(b.get('text', '')).split(' ')[0]
        if b.get('maxclass') == 'newobj' and word in LOAD_SOURCES and i not in from_inlets:
            for j in [j for j in below([i]) if j in from_inlets]:
                if bx[j].get('maxclass') not in ('outlet', 'message'):
                    found.add('load order: %s -> %s in %s' % (word, bx[j].get('text', bx[j].get('maxclass')), name))
                    break
    for b in bx.values():
        if isinstance(b.get('patcher'), dict):
            found |= load_order(b['patcher'], name)
    return found


def check_load_order(top):
    found = set()
    folder = os.path.join(top, 'patchers')
    for f in sorted(os.listdir(folder)):
        if f.endswith('.maxpat'):
            with open(os.path.join(folder, f), encoding='utf-8') as h:
                found |= load_order(json.load(h)['patcher'], f)
    return found


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        for d in ('help', 'docs', 'patchers', 'externals', 'javascript', 'media'):
            os.mkdir(os.path.join(tmp, d))
        def put(name, data):
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        inner = {'boxes': [{'box': {'maxclass': 'newobj', 'text': 'tap.gone 1'}}, {'box': {'maxclass': 'jsui', 'filename': 'tap.gone.js'}},
                           {'box': {'maxclass': 'newobj', 'text': 'pfft~ gone.pfft~ 1024 4'}}, {'box': {'maxclass': 'newobj', 'text': 'buffer~ b gone.aiff'}},
                           {'box': {'maxclass': 'message', 'text': 'importmovie gone.bmp'}}, {'box': {'maxclass': 'message', 'text': 'read bball.mov'}},
                           {'box': {'maxclass': 'newobj', 'text': 'tap.a~'}}, {'box': {'maxclass': 'comment', 'text': 'tap.none'}},
                           {'box': {'maxclass': 'fpic', 'pic': 'old.pct'}}, {'box': {'maxclass': 'jsui', 'filename': 'tap.used.js'}}]}
        put('help/tap.a~.maxhelp', json.dumps({'patcher': {'boxes': [{'box': {'maxclass': 'newobj', 'text': 'p x', 'patcher': inner}}]}}).encode())
        put('docs/tap.a~.maxref.xml', b'<c74object name="tap.b~"/>')
        put('help/sig.maxhelp', json.dumps({'patcher': {'boxes': [
            {'box': {'id': 'n', 'maxclass': 'newobj', 'text': 'noise~', 'outlettype': ['signal']}},
            {'box': {'id': 's', 'maxclass': 'newobj', 'text': 's source'}},
            {'box': {'id': 't', 'maxclass': 'newobj', 'text': 'send~ source'}}],
            'lines': [{'patchline': {'source': ['n', 0], 'destination': ['s', 0]}},
                      {'patchline': {'source': ['n', 0], 'destination': ['t', 0]}}]}}).encode())
        put('docs/tap.x.maxref.xml', b"<c74object name='tap.x'><digest>note <pitch> <accent></digest></c74object>")
        put('javascript/tap.used.js', b'var a = new Image("there.png"), b = new Image("defimagetoggle_off.tif");')
        put('javascript/tap.alone.js', b'var a = new Image("gone.tif"), b = new Image(\'knob.pct\');')
        put('media/there.png', b'')
        put('externals/tap.a~.mxe64', b'MZ' + bytes(58) + struct.pack('<I', 64) + b'PE\0\0\x64\x86' + bytes(99))
        put('externals/tap.c~.mxe64', b'MZ' + bytes(58) + struct.pack('<I', 64) + b'PE\0\0\x4c\x01' + bytes(99))
        signal_sends = check_signal_sends(tmp)
        got = [check_docs(tmp, {'tap.a~', 'tap.c~'}), check_patchers(tmp, {'tap.a~'}), check_externals(tmp, {'tap.a~', 'tap.c~', 'tap.d~'}),
               check_scripts(tmp)]
    want = [{'reference page of tap.a~ is for tap.b~', 'no help: tap.c~', 'no reference page: tap.c~', 'reference page is not XML: tap.x.maxref.xml'},
            {'no such object: tap.gone in tap.a~.maxhelp'} | {'no such file: %s in tap.a~.maxhelp' % f
                                                             for f in ('tap.gone.js', 'gone.pfft~.maxpat', 'gone.aiff', 'gone.bmp', 'old.pct')}
            | {'PICT: old.pct in tap.a~.maxhelp'},
            {'not a 64-bit Windows external: tap.c~.mxe64', 'external missing: tap.d~.mxe64'},
            {'no such file: gone.tif in tap.alone.js', 'PICT: knob.pct in tap.alone.js', 'no help: tap.alone.js'}]
    # load order: the old tap.ascii (mode only from patcherargs, at load time) is found, the new one (asks again) is not
    original = os.path.join(HERE, 'known', 'abstraction-original', 'tap.ascii.maxpat')
    with open(original, encoding='utf-8') as h:
        got.append(load_order(json.load(h)['patcher'], 'tap.ascii.maxpat'))
    want.append({'load order: patcherargs -> route 0 1 atoi itoa in tap.ascii.maxpat'})
    with open(os.path.join(ROOT, 'patchers', 'tap.ascii.maxpat'), encoding='utf-8') as h:
        got.append(load_order(json.load(h)['patcher'], 'tap.ascii.maxpat'))
    want.append(set())
    lb = {'boxes': [{'box': {'id': 'i', 'maxclass': 'inlet'}}, {'box': {'id': 'l', 'maxclass': 'newobj', 'text': 'loadbang'}},
                    {'box': {'id': 'd', 'maxclass': 'newobj', 'text': 'delay 5'}}],
          'lines': [{'patchline': {'source': ['i', 0], 'destination': ['l', 0]}}, {'patchline': {'source': ['l', 0], 'destination': ['d', 0]}}]}
    got.append(load_order(lb, 'lb'))         # tap.loadbang: its inlet fires the loadbang again
    want.append(set())
    got.append(signal_sends)
    want.append({'signal into s source (needs send~) in sig.maxhelp'})
    print('self-test: ' + ('ok' if got == want else 'FAILED %r' % got))
    return 0 if got == want else 1


if __name__ == '__main__':
    sys.exit(self_test() if sys.argv[1:] == ['--self-test'] else main(sys.argv[1:]))
