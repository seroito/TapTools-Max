#!/usr/bin/env python3
"""Runs the abstractions tap.ascii, tap.itoa, tap.atoi and tap.xml.sax without Max, in both load orders, old against new.

Usage:  run_abstractions.py [--self-test]

A small stand-in for the Max objects these patchers use (inlet, outlet, trigger, route, onebang, gate, message, patcherargs,
loadbang, select, atoi, itoa, mxj (records what it gets), and abstractions by name from the same folder) follows their real cords. Max's rules as modelled: a
trigger sends right to left; one outlet to several boxes sends to the rightmost box first; a route that matches a message
sends what follows the matched word, a route that matches a number sends a bang; patcherargs sends the normal arguments
out its left outlet, then each @attribute out its right one, at load time and on bang (Max 9 refpage); atoi sends the
character codes of the text of what it gets (68 58 47 -> "68 58 47" -> 54 56 32 ...), itoa the text of the codes.

"Parent first" is the order of the fault found in oldbus on 2026-12-20: tric.folderscan.maxpat sent from its own loadbang
before the abstraction's patcherargs had fired, so [tap.itoa] (then [tap.ascii 1]) converted in atoi mode and a folder became
"54presets". Each case below is run on the patchers of the package (must give the expected result) and on the originals in
known/abstraction-original/ (the cases marked "old fails" must give something else there).
"""
import json
import os
import sys

sys.stdout.reconfigure(errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NEW = os.path.join(ROOT, 'patchers')
OLD = os.path.join(HERE, 'known', 'abstraction-original')


def atom(w):
    for t in (int, float):
        try:
            return t(w)
        except ValueError:
            pass
    return w


def text(msg):
    sel, args = msg
    words = ([] if sel in ('list', 'int', 'float', 'symbol') else [sel]) + [str(a) for a in args]
    return ' '.join(words)


def message(atoms):
    """A Max message from a list of atoms."""
    if not atoms:
        return ('bang', [])
    if isinstance(atoms[0], str):
        return (atoms[0], atoms[1:]) if len(atoms) > 1 else ('symbol', atoms)
    if len(atoms) == 1:
        return ('int' if isinstance(atoms[0], int) else 'float', atoms)
    return ('list', atoms)


def atoms_of(msg):
    sel, args = msg
    return list(args) if sel in ('list', 'int', 'float', 'symbol', 'bang') else [sel] + list(args)


class Patcher:
    def __init__(self, folder, name, args):
        with open(os.path.join(folder, name + '.maxpat'), encoding='utf-8') as f:
            p = json.load(f)['patcher']
        self.folder, self.args = folder, args
        self.boxes = {b['box']['id']: b['box'] for b in p['boxes']}
        self.cords = {}
        for e in p['lines']:
            ln = e['patchline']
            self.cords.setdefault(tuple(ln['source']), []).append(tuple(ln['destination']))
        x = lambda d: self.boxes[d[0]]['patching_rect'][0]          # noqa: E731
        for k in self.cords:
            self.cords[k].sort(key=x, reverse=True)                  # rightmost destination first
        pos = lambda m: self.boxes[m]['patching_rect'][0]          # noqa: E731
        self.inlets = sorted((i for i, b in self.boxes.items() if b['maxclass'] == 'inlet'), key=pos)
        self.outlets = sorted((i for i, b in self.boxes.items() if b['maxclass'] == 'outlet'), key=pos)
        self.state, self.subs, self.got = {}, {}, []
        self.sink = None
        for i, b in self.boxes.items():
            words = str(b.get('text', '')).split()
            if b['maxclass'] == 'newobj' and words and words[0].startswith('tap.'):
                sub = Patcher(folder, words[0], [atom(w) for w in words[1:]])
                sub.sink = (lambda i: lambda k, m: self.send(i, k, m))(i)
                sub.parent = self
                self.subs[i] = sub
            if words and words[0] == 'onebang':
                self.state[i] = len(words) > 1 and words[1] != '0'
            if words and words[0] == 'gate':
                self.state[i] = int(words[2]) if len(words) > 2 else 0

    def send(self, box, outlet, msg):
        for dest, inlet in self.cords.get((box, outlet), []):
            self.receive(dest, inlet, msg)

    def receive(self, box, inlet, msg):
        b = self.boxes[box]
        words = str(b.get('text', '')).split()
        cls = b['maxclass']
        if cls == 'outlet':
            k = self.outlets.index(box)
            if self.sink:
                self.sink(k, msg)
            else:
                self.got.append((k, msg))
        elif cls == 'message':
            self.send(box, 0, message([atom(w) for w in words]))
        elif box in self.subs:
            self.subs[box].inlet(inlet, msg)
        elif words[0] in ('t', 'trigger'):
            for k in range(len(words) - 1, 0, -1):
                self.send(box, k - 1, ('bang', []) if words[k] == 'b' else msg)
        elif words[0] in ('sel', 'select'):
            first = atoms_of(msg)[:1]
            for k, w in enumerate(words[1:]):
                if first and str(first[0]) == w and len(atoms_of(msg)) == 1:
                    self.send(box, k, ('bang', []))
                    return
            self.send(box, len(words) - 1, msg)
        elif words[0] == 'route':
            first = atoms_of(msg)[:1]
            for k, w in enumerate(words[1:]):
                if first and str(first[0]) == w:
                    rest = atoms_of(msg)[1:]
                    self.send(box, k, message(rest) if isinstance(first[0], str) else ('bang', []))
                    return
            self.send(box, len(words) - 1, msg)
        elif words[0] == 'onebang':
            if inlet == 1:
                self.state[box] = True
            elif self.state[box]:
                self.state[box] = False
                self.send(box, 0, ('bang', []))
        elif words[0] == 'gate':
            if inlet == 0:
                self.state[box] = int(atoms_of(msg)[0])
            elif self.state[box]:
                self.send(box, self.state[box] - 1, msg)
        elif words[0] == 'mxj':          # records what the Java class gets, in order
            self.root().got.append((0, ('symbol', ['mxj: ' + text(msg)])))
        elif words[0] == 'patcherargs':
            self.patcherargs(box)
        elif words[0] == 'atoi':
            self.send(box, 0, ('list', [ord(c) for c in text(msg)]))
        elif words[0] == 'itoa':        # text is not a number: Max's itoa gives nothing for it
            if all(isinstance(a, (int, float)) for a in atoms_of(msg)):
                self.send(box, 0, ('symbol', [''.join(chr(int(a)) for a in atoms_of(msg))]))
        else:
            raise SystemExit('no stand-in for [%s] in %s' % (b.get('text'), self.folder))

    def root(self):
        return self if self.sink is None else self.parent

    def patcherargs(self, box):
        plain, attrs, cur = [], [], None
        for a in self.args:
            if isinstance(a, str) and a.startswith('@'):
                cur = [a[1:]]
                attrs.append(cur)
            elif cur is not None:
                cur.append(a)
            else:
                plain.append(a)
        self.send(box, 0, message(plain))
        for a in attrs:
            self.send(box, 1, message(a))
        self.send(box, 1, ('done', []))

    def load(self):
        """What Max does at this patcher's load time: its subpatchers first, then its loadbangs and patcherargs."""
        for sub in self.subs.values():
            sub.load()
        for i, b in self.boxes.items():
            word = str(b.get('text', '')).split(' ')[0]
            if word == 'patcherargs':
                self.patcherargs(i)
            elif word == 'loadbang':
                self.send(i, 0, ('bang', []))

    def inlet(self, k, msg):
        self.send(self.inlets[k], 0, msg)


def run(folder, name, args, steps):
    """steps: 'load' or a message; returns what came out of the left outlet, as text."""
    p = Patcher(folder, name, args)
    for s in steps:
        p.load() if s == 'load' else p.inlet(0, s)
    return [text(m) for k, m in p.got if k == 0]


CODES = ('list', [68, 58, 47])         # "D:/"
CASES = [   # (what, abstraction, arguments, steps, expected left outlet, the old one fails)
    ('tap.itoa, parent first (the oldbus fault)', 'tap.itoa', [], [CODES, 'load'], ['D:/'], True),
    ('tap.itoa, own load first', 'tap.itoa', [], ['load', CODES], ['D:/'], False),
    ('tap.atoi, parent first', 'tap.atoi', [], [('symbol', ['D:/']), 'load'], ['68 58 47'], False),
    ('tap.itoa, "mode atoi" still switches it', 'tap.itoa', [], ['load', ('mode', ['atoi']), ('symbol', ['D'])], ['68'], False),
    ('tap.ascii 1, parent first', 'tap.ascii', [1], [CODES, 'load'], ['D:/'], True),
    ('tap.ascii @mode itoa, parent first', 'tap.ascii', ['@mode', 'itoa'], [CODES, 'load'], ['D:/'], True),
    ('tap.ascii without argument = atoi', 'tap.ascii', [], [('symbol', ['D']), 'load', ('symbol', ['D'])], ['68', '68'], False),
    ('tap.ascii 1: a mode message before load time is not overridden', 'tap.ascii', [1],
     [('mode', ['atoi']), 'load', ('symbol', ['D'])], ['68'], True),
    ('tap.ascii 1: a mode message later still works', 'tap.ascii', [1],
     ['load', CODES, ('mode', ['atoi']), ('symbol', ['D'])], ['D:/', '68'], False),
    ('tap.xml.sax @filename a.xml, parent first: the file is set before process', 'tap.xml.sax', ['@filename', 'a.xml'],
     [('process', []), 'load'], ['mxj: filename a.xml', 'mxj: process'], True),
    ('tap.xml.sax: a filename message before load time is not overridden', 'tap.xml.sax', ['@filename', 'a.xml'],
     [('filename', ['b.xml']), 'load', ('process', [])], ['mxj: filename a.xml', 'mxj: filename b.xml', 'mxj: process'], True),
]


def self_test():
    bad = 0
    for what, name, args, steps, want, old_fails in CASES:
        new, old = run(NEW, name, args, steps), run(OLD, name, args, steps)
        ok = new == want and ((old != want) == old_fails)
        bad += not ok
        print('%s %s: new %s, old %s' % ('ok  ' if ok else 'FAIL', what, new, old))
    print('self-test: %d of %d cases fine' % (len(CASES) - bad, len(CASES)))
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--self-test']):
        print(__doc__)
        sys.exit(2)
    sys.exit(self_test())
