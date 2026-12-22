#!/usr/bin/env python3
"""Two faults in TapTools help patchers, found in the user's test of 2026-12-22, as a check and a fix.

Usage:  help_fixes.py FILE_OR_DIR...            check: exit status 1 if a help has one of the faults
        help_fixes.py --write FILE_OR_DIR...    fix them in place (each file keeps its own JSON layout and line ends)
        help_fixes.py --self-test

help-dac   a bpatcher of tap.help.dac~.maxpat. That abstraction was rebuilt from a description on 2026-06-18 (the 2012
           original, two linked gain~ and meter~, was deleted from TapTools in 2014). It held its own dac~, fed straight
           from its inlets: the sound left the help a second time at full level, past the live.gain~ that every help
           has before its ezdac~ (tap.convolve~: live.gain~ at -48 dB, still loud). Its live.meter~ had no orientation
           (vertical meters 11 px high: nothing to see), and without a presentation view the bpatcher showed its inlets,
           outlets and cords. live.gain~ meters and sets the level, the ezdac~ switches audio on: it adds nothing.
           Fix: whatever fed its inlet k now goes straight to where its outlet k went; the bpatcher goes.
attrui-twice  two attrui showing the same attribute of one object (check only).
noise-pulse  a pulse made by a metro that flips a toggle, which sends "trigger $1" to an envelope (tap.comb~'s
           "p noise-pulse", the same in the legacy TapTools help). Switching the metro off left the toggle where it
           was: at 1 the envelope (tap.adsr~ @sustain 0 = 0 dB) held the noise for ever, at 0 it stopped (user,
           2026-12-22: "sometimes the audio signal stops ... sometimes it is changing from a pulse to a continous
           signal"). Fix: what switches the metro also sends 0 to the toggle when it switches off ([sel 0] -> [0().
"""
import copy
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HELP_DAC = 'tap.help.dac~.maxpat'


def _check_fonts():
    spec = importlib.util.spec_from_file_location('check_fonts', os.path.join(HERE, 'check_fonts.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CF = _check_fonts()       # Max's own JSON layout (shared with oldbus compare_conversion.py)


def writers(raw):
    """The ways of writing JSON our helps come in: Max's own and those of earlier scripts."""
    return [lambda d: CF.max_json_dump(d, *CF.max_json_format(raw)),
            lambda d: json.dumps(d, indent='\t', ensure_ascii=False) + '\n',
            lambda d: json.dumps(d, indent='\t', ensure_ascii=False),
            lambda d: json.dumps(d, indent=2, ensure_ascii=False) + '\n']


def layout_of(raw):
    """The writer that gives the file back byte for byte; Max's own when none does."""
    d = json.loads(raw)
    return next((w for w in writers(raw) if w(d) == raw), writers(raw)[0])


def patchers(p):
    yield p
    for b in p.get('boxes', []):
        sub = b['box'].get('patcher')
        if isinstance(sub, dict):
            yield from patchers(sub)


def boxes(p):
    return {b['box']['id']: b['box'] for b in p.get('boxes', [])}


def cords(p):
    return [l['patchline'] for l in p.get('lines', [])]


def text(b):
    return str(b.get('text', ''))


def new_id(p):
    used = {int(i.split('-')[1]) for i in boxes(p) if i.startswith('obj-') and i.split('-')[1].isdigit()}
    n = max(used | {0}) + 1
    return f'obj-{n}'


# ---------------------------------------------------------------------------------------------------- help-dac
def help_dacs(p):
    return [i for i, b in boxes(p).items() if b['maxclass'] == 'bpatcher' and os.path.basename(str(b.get('name', ''))) == HELP_DAC]


def drop_help_dac(p):
    """Wire around every tap.help.dac~ bpatcher and remove it. Returns the number removed."""
    n = 0
    for bid in help_dacs(p):
        ls = cords(p)
        ins = {}
        for l in ls:
            if l['destination'][0] == bid:
                ins.setdefault(l['destination'][1], []).append(tuple(l['source']))
        outs = [(l['source'][1], tuple(l['destination'])) for l in ls if l['source'][0] == bid]
        have = {(tuple(l['source']), tuple(l['destination'])) for l in ls}
        new = []
        for k, dst in outs:
            for src in ins.get(k, []):
                if (src, dst) not in have:
                    have.add((src, dst))
                    new.append({'patchline': {'destination': list(dst), 'source': list(src)}})
        p['lines'] = [l for l in p['lines'] if bid not in (l['patchline']['source'][0], l['patchline']['destination'][0])] + new
        p['boxes'] = [b for b in p['boxes'] if b['box']['id'] != bid]
        n += 1
    return n


def stale_dac_deps(p):
    """dependency_cache entries naming tap.help.dac~ although no bpatcher of it is left."""
    if any(help_dacs(q) for q in patchers(p)):
        return []
    return [d for d in p.get('dependency_cache', []) if d.get('name') == HELP_DAC]


def drop_stale_deps(p):
    gone = stale_dac_deps(p)
    if gone:
        p['dependency_cache'] = [d for d in p['dependency_cache'] if d not in gone]
    return len(gone)


# ---------------------------------------------------------------------------------------------------- noise-pulse
def pulse_toggles(p):
    """(metro, toggle) pairs: a metro feeding a toggle that sends "trigger $1", where nothing sets the toggle to 0 when
    the metro is switched off (no [sel 0] -> [0( or a 0 message into the toggle)."""
    bs, ls = boxes(p), cords(p)
    found = []
    for t in (i for i, b in bs.items() if b['maxclass'] == 'toggle'):
        senders = [bs[l['source'][0]] for l in ls if l['destination'][0] == t]
        if not any(text(bs[l['destination'][0]]).startswith('trigger $1') for l in ls if l['source'][0] == t):
            continue
        metros = [s['id'] for s in senders if text(s).split()[:1] == ['metro']]
        reset = any(s['maxclass'] == 'message' and text(s).strip() == '0' for s in senders)
        if metros and not reset:
            found.append((metros[0], t))
    return found


def fix_pulse(p):
    """What switches the metro also sends 0 to the toggle when it switches off. Returns the number fixed."""
    n = 0
    for metro, tog in pulse_toggles(p):
        bs = boxes(p)
        feeds = [tuple(l['source']) for l in cords(p) if l['destination'][0] == metro and l['destination'][1] == 0]
        if not feeds:
            continue
        r = bs[metro]['patching_rect']
        font = {k: bs[metro][k] for k in ('fontname', 'fontsize') if k in bs[metro]}
        sel = {'id': new_id(p), 'maxclass': 'newobj', 'numinlets': 2, 'numoutlets': 2, 'outlettype': ['bang', ''],
               'patching_rect': [r[0] + r[2] + 10.0, r[1], 45.0, 22.0], 'text': 'sel 0', **font}
        sel = dict(sorted(sel.items()))      # Max writes the keys of a box in this order
        p['boxes'].append({'box': sel})
        zero = {'id': new_id(p), 'maxclass': 'message', 'numinlets': 2, 'numoutlets': 1, 'outlettype': [''],
                'patching_rect': [r[0] + r[2] + 10.0, r[1] + 30.0, 29.5, 22.0], 'text': '0', **font}
        zero = dict(sorted(zero.items()))
        p['boxes'].append({'box': zero})
        p['lines'] += [{'patchline': {'destination': [sel['id'], 0], 'source': list(s)}} for s in feeds]
        p['lines'] += [{'patchline': {'destination': [zero['id'], 0], 'source': [sel['id'], 0]}},
                       {'patchline': {'destination': [tog, 0], 'source': [zero['id'], 0]}}]
        n += 1
    return n


# ---------------------------------------------------------------------------------------------------- attrui-twice
def attrui_twice(p):
    """Two attrui that show the same attribute of the same object (user's tap.tapecho~, 2026-12-22: the darken control
    showed drive after a click in its menu, darken had none). Check only: which one was meant is not in the file."""
    bs, ls = boxes(p), cords(p)
    seen, twice = set(), []
    for i, b in bs.items():
        if b['maxclass'] != 'attrui' or not b.get('attr'):
            continue
        for d in {l['destination'][0] for l in ls if l['source'][0] == i}:
            k = (d, b['attr'])
            if k in seen:
                twice.append(k)
            seen.add(k)
    return twice


# ---------------------------------------------------------------------------------------------------- files
def faults(doc):
    out = []
    for p in patchers(doc['patcher']):
        out += ['help-dac: a bpatcher of tap.help.dac~ (a second dac~ past the live.gain~)'] * len(help_dacs(p))
        out += ['noise-pulse: switching the metro off can leave the pulse on'] * len(pulse_toggles(p))
        out += [f'attrui-twice: two attrui show "{a}" of one object (fix by hand)' for _, a in attrui_twice(p)]
    out += ['help-dac: dependency_cache still names tap.help.dac~.maxpat'] * len(stale_dac_deps(doc['patcher']))
    return out


def fix(doc):
    n = sum(drop_help_dac(p) + fix_pulse(p) for p in list(patchers(doc['patcher'])))
    return n + drop_stale_deps(doc['patcher'])


def files(paths):
    for a in paths:
        if os.path.isdir(a):
            for f in sorted(os.listdir(a)):
                if f.endswith(('.maxhelp', '.maxpat')):
                    yield os.path.join(a, f)
        else:
            yield a


def self_test():
    errors = []
    tog = {'id': 'obj-2', 'maxclass': 'toggle', 'numinlets': 1, 'numoutlets': 1, 'patching_rect': [10.0, 40.0, 20.0, 20.0]}
    doc = {'patcher': {'boxes': [
        {'box': {'id': 'obj-1', 'maxclass': 'newobj', 'text': 'tap.x~', 'numinlets': 1, 'numoutlets': 2, 'patching_rect': [0.0, 0.0, 60.0, 22.0]}},
        {'box': {'id': 'obj-9', 'maxclass': 'bpatcher', 'name': 'tap.help.dac~.maxpat', 'numinlets': 2, 'numoutlets': 2, 'patching_rect': [0.0, 30.0, 150.0, 110.0]}},
        {'box': {'id': 'obj-3', 'maxclass': 'live.gain~', 'numinlets': 2, 'numoutlets': 5, 'patching_rect': [0.0, 150.0, 135.0, 41.0]}},
        {'box': {'id': 'obj-4', 'maxclass': 'newobj', 'text': 'p noise-pulse', 'numinlets': 1, 'numoutlets': 1, 'patching_rect': [200.0, 0.0, 90.0, 22.0],
                 'patcher': {'boxes': [
                     {'box': {'id': 'obj-1', 'maxclass': 'inlet', 'numinlets': 0, 'numoutlets': 1, 'patching_rect': [10.0, 0.0, 25.0, 25.0]}},
                     {'box': {'id': 'obj-6', 'maxclass': 'newobj', 'text': 'metro 125', 'numinlets': 2, 'numoutlets': 1, 'patching_rect': [10.0, 20.0, 60.0, 22.0]}},
                     {'box': tog},
                     {'box': {'id': 'obj-3', 'maxclass': 'message', 'text': 'trigger $1', 'numinlets': 2, 'numoutlets': 1, 'patching_rect': [10.0, 70.0, 60.0, 22.0]}}],
                     'lines': [{'patchline': {'source': ['obj-1', 0], 'destination': ['obj-6', 0]}},
                               {'patchline': {'source': ['obj-6', 0], 'destination': ['obj-2', 0]}},
                               {'patchline': {'source': ['obj-2', 0], 'destination': ['obj-3', 0]}}]}}}],
        'lines': [{'patchline': {'source': ['obj-1', 0], 'destination': ['obj-9', 0]}},
                  {'patchline': {'source': ['obj-1', 1], 'destination': ['obj-9', 1]}},
                  {'patchline': {'source': ['obj-9', 0], 'destination': ['obj-3', 0]}},
                  {'patchline': {'source': ['obj-9', 1], 'destination': ['obj-3', 1]}}]}}
    doc['patcher']['dependency_cache'] = [{'name': 'tap.help.dac~.maxpat', 'type': 'JSON'}, {'name': 'tap.x~.mxo', 'type': 'iLaX'}]
    if sorted(x.split(':')[0] for x in faults(doc)) != ['help-dac', 'noise-pulse']:
        errors.append(f'the old state must show both faults: {faults(doc)}')
    only = copy.deepcopy(doc)
    only['patcher']['boxes'] = [b for b in only['patcher']['boxes'] if b['box']['id'] != 'obj-9']
    if not any('dependency_cache' in x for x in faults(only)):
        errors.append('a stale dependency_cache entry must be reported')
    d = copy.deepcopy(doc)
    if fix(d) != 3 or faults(d) or d['patcher']['dependency_cache'] != [{'name': 'tap.x~.mxo', 'type': 'iLaX'}]:
        errors.append(f'after the fix: {faults(d)}')
    got = sorted((tuple(l['patchline']['source']), tuple(l['patchline']['destination'])) for l in d['patcher']['lines'])
    if got != [(('obj-1', 0), ('obj-3', 0)), (('obj-1', 1), ('obj-3', 1))] or any(b['box']['maxclass'] == 'bpatcher' for b in d['patcher']['boxes']):
        errors.append(f'help-dac wiring: {got}')
    sub = d['patcher']['boxes'][-1]['box']['patcher']
    sb = boxes(sub)
    path = {(sb[l['source'][0]].get('text', sb[l['source'][0]]['maxclass']), sb[l['destination'][0]].get('text', sb[l['destination'][0]]['maxclass']))
            for l in cords(sub)}
    if not {('inlet', 'sel 0'), ('sel 0', '0'), ('0', 'toggle')} <= path or ('inlet', 'metro 125') not in path:
        errors.append(f'noise-pulse wiring: {path}')
    two = {'patcher': {'boxes': [{'box': {'id': f'obj-{k}', 'maxclass': 'attrui', 'attr': 'drive', 'patching_rect': [0.0, 30.0 * k, 150.0, 23.0]}}
                                 for k in (1, 2)] + [{'box': {'id': 'obj-3', 'maxclass': 'newobj', 'text': 'tap.tapecho~', 'patching_rect': [0.0, 90.0, 90.0, 23.0]}}],
                       'lines': [{'patchline': {'source': [f'obj-{k}', 0], 'destination': ['obj-3', 0]}} for k in (1, 2)]}}
    if not any(x.startswith('attrui-twice') for x in faults(two)):
        errors.append('two attrui for drive must fail')
    two['patcher']['boxes'][0]['box']['attr'] = 'darken'
    if faults(two):
        errors.append(f'darken + drive must pass: {faults(two)}')
    # layout kept: a file in Max's own layout comes back in it, CRLF included
    raw = CF.max_json_dump(doc, '    ', ': ', '\r\n', '\r\n')
    w = layout_of(raw)
    if w(json.loads(raw)) != raw:
        errors.append('Max layout not kept')
    print('self-test:', 'ok' if not errors else '\n'.join(errors))
    return 1 if errors else 0


def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    if argv == ['--self-test']:
        return self_test()
    write = argv[:1] == ['--write']
    paths = argv[1:] if write else argv
    if not paths or any(a.startswith('-') for a in paths):
        print(__doc__)
        return 2
    bad = 0
    for f in files(paths):
        with open(f, encoding='utf-8', newline='') as h:
            raw = h.read()
        try:
            doc = json.loads(raw)
        except ValueError:
            continue
        if 'patcher' not in doc:
            continue
        found = faults(doc)
        if not found:
            continue
        if write:
            w = layout_of(raw)
            n = fix(doc)
            with open(f, 'w', encoding='utf-8', newline='') as h:
                h.write(w(doc))
            print(f'{f}: fixed {n}: ' + '; '.join(sorted(set(found))))
        else:
            bad += 1
            print(f'{f}: ' + '; '.join(sorted(set(found))))
    print(f'{bad} files with faults' if not write else 'done')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
