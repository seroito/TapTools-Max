#!/usr/bin/env python3
"""The js and jsui scripts of the package (javascript/) run without Max: every message, the mouse, the pattr state.

Usage:  check_jsui.py
        check_jsui.py --self-test     the faults of the old scripts must be found

Node runs each script with stand-ins for what Max gives it (box, sketch, Image, Task, outlet, patcher ...). The sketch
stand-in has exactly the functions of Max 9's sketch (names read from sketch.mxe64 and jsui.mxe64 of Max 9, 2026-12-18),
so a misspelt or missing one fails. Image() finds only pictures that are in media/ or are Max's own (MAX_PICTURES): Max 9
cannot read PICT any more ("GWorldFromPict: no longer supported" in Max.exe), so a .pct name fails too.

Every script: loaded with its arguments, loadbang, every function the script defines called with some values in every
inlet, the mouse (click, drag with and without shift, idle, double click), a resize, getvalueof/setvalueof back and forth,
and at the end notifydeleted: no Task of the script may still run (a script that starts a Task must stop it there).
A script given in TESTS also runs its own test: the faults found when the scripts came back (2026-12-17 and -18).
--self-test: the original scripts (scripts/known/jsui-original/, as they were in the history, line ends changed) must fail
their tests, the ones in javascript/ must pass; tap.binmodui.js's two faults are made again by replacing text. Needs node.
"""
import json
import re
import os
import shutil
import struct
import subprocess
import sys

sys.stdout.reconfigure(errors='replace')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, 'javascript')
MEDIA = os.path.join(ROOT, 'media')
ORIGINALS = os.path.join(ROOT, 'scripts', 'known', 'jsui-original')
MAX_PICTURES = {'defimagetoggle_off.tif': [32, 32], 'defimagetoggle_on.tif': [32, 32]}      # Max 9 resources/media/max/picts

HARNESS = r"""
'use strict';
const vm = require('vm'), assert = require('assert');
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
// Max 9's sketch: functions and the names of its GL constants
const SKETCH = ['default2d', 'ortho3d', 'default3d', 'glclear', 'glclearcolor', 'glcolor', 'glenable', 'gldisable', 'glblendfunc',
    'glcullface', 'glpolygonmode', 'gllinewidth', 'shapeslice', 'moveto', 'lineto', 'circle', 'framecircle', 'sphere', 'torus', 'quad',
    'framequad', 'tri', 'copypixels', 'font', 'fontsize', 'textalign', 'text', 'beginstroke', 'strokeparam', 'strokepoint', 'endstroke'];
function makeSketch(box) {
    const s = {fsaa: 0, blend: 'blend', one: 'one', zero: 'zero', src_alpha: 'src_alpha', one_minus_src_alpha: 'one_minus_src_alpha'};
    for (const n of SKETCH) s[n] = () => {};
    const wh = () => [box.rect[2] - box.rect[0], box.rect[3] - box.rect[1]];
    s.screentoworld = (x, y) => { if (Array.isArray(x)) [x, y] = x; const [W, H] = wh(); return [(x / W * 2 - 1) * W / H, 1 - y / H * 2, 0]; };
    s.worldtoscreen = (x, y) => { const [W, H] = wh(); return [(x / (W / H) + 1) / 2 * W, (1 - y) / 2 * H]; };
    s.getpixel = () => [0, 0, 0, 0];
    return s;
}
function load(args, W = 200, H = 100) {
    const out = [], posts = [], tasks = [], window = [];
    const box = {rect: [0, 0, W, H], size(w, h) { this.rect = [this.rect[0], this.rect[1], this.rect[0] + w, this.rect[1] + h]; }};
    class Image {
        constructor(name) {
            if (!(name in input.pictures)) throw new Error('FAULT: no such picture for Max 9: ' + name);
            this.size = input.pictures[name].slice();
        }
    }
    class Task {
        constructor(f) { this.f = f; this.running = false; this.interval = 0; tasks.push(this); }
        repeat() { this.running = true; }
        cancel() { this.running = false; }
        execute() { this.f.task = this; this.f(); }
    }
    const m = {box, sketch: makeSketch(box), Image, Task, Sketch: function () { return makeSketch(box); },
        jsarguments: ['script.js'].concat(args), inlet: 0, inlets: 1, outlets: 1,
        outlet: (n, ...a) => out.push([n, a.flat()]), notifyclients() {}, refresh() {}, post: (...a) => posts.push(a.join(' ')),
        setinletassist() {}, setoutletassist() {}, messnamed() {},
        patcher: {wind: {location: [100, 100, 400, 300]}, message: (...a) => window.push(a)}};
    vm.createContext(m);
    vm.runInContext(input.source, m);
    m.$ = {out, posts, tasks, window, own: new Set(Object.keys(m).filter(k => typeof m[k] === 'function' && !('$' + k in STUBS)))};
    return m;
}
const STUBS = Object.fromEntries(['outlet', 'notifyclients', 'refresh', 'post', 'setinletassist', 'setoutletassist', 'messnamed', 'Image', 'Task',
    'Sketch'].map(k => ['$' + k, 1]));
const tick = (m, n = 3) => { for (let k = 0; k < n; k++) for (const t of m.$.tasks) if (t.running) t.execute(); };
const running = m => m.$.tasks.filter(t => t.running).length;
const last = (m, n = 0) => { const o = m.$.out.filter(o => o[0] === n).pop(); return o && o[1]; };
const near = (a, b, what) => assert(Math.abs(a - b) < 1e-6, what + ': ' + a + ' instead of ' + b);
const resize = (m, w, h) => { m.box.size(w, h); m.onresize(w, h); };
const faults = [];
function check(f) { try { f(); } catch (e) { faults.push(String(e.message).split('\n')[0]); } }
function done() { if (faults.length) { console.error(faults.map(f => 'Error: ' + f).join('\n')); process.exit(1); } }

function exercise(args, W = 200, H = 100) {
    let m = load(args, W, H);
    if (m.loadbang) m.loadbang();
    tick(m);
    const values = [[], [0.5], [1], [0, 0.25], [2, 0.3, 0.6], [255, 128, 0, 255], ['top', 0.5], ['dial', 1, 0.5], ['position', 2, 0.3]];
    for (const name of m.$.own) {
        // a Task's own function (it cancels itself through arguments.callee.task) is no message
        if (['loadbang', 'notifydeleted', 'getvalueof', 'setvalueof'].includes(name) || name.startsWith('on') ||
            m[name].toString().includes('arguments.callee.task')) continue;
        for (let inlet = 0; inlet < Math.max(1, m.inlets); inlet++)
            for (const v of values) {
                m.inlet = inlet;
                try { m[name](...v); } catch (e) { throw new Error('FAULT: ' + name + '(' + v.join(' ') + ') in inlet ' + inlet + ': ' + e.message); }
            }
    }
    stop(m);
    m = load(args, W, H);                   // a new box for the mouse and the saved state
    if (m.loadbang) m.loadbang();
    for (const [f, a] of [['onclick', [W / 2, H / 2, 1, 0, 0, 0, 0, 0]], ['ondrag', [W / 2 + 7, H / 2 + 3, 1, 0, 0, 0, 0, 0]],
                          ['ondrag', [W / 2 + 9, H / 2 + 6, 1, 0, 1, 0, 1, 0]], ['onidle', [W / 2, H / 2, 0]], ['onidleout', [0, 0, 0]],
                          ['ondblclick', [W / 3, H / 3, 1, 0, 0, 0, 0, 0]]])
        if (m[f]) { m[f](...a); tick(m); }
    if (m.onresize) resize(m, W + 40, H + 20);
    if (m.getvalueof && m.setvalueof) {
        const state = m.getvalueof();
        if (state !== undefined) {
            const list = [].concat(state);
            m.setvalueof(...list);
            assert.deepStrictEqual([].concat(m.getvalueof()).map(x => +(+x).toFixed(9)), list.map(x => +(+x).toFixed(9)),
                                   'FAULT: setvalueof(getvalueof()) does not give the same state back');
        }
    }
    stop(m);
}
function stop(m) {
    if (m.$.tasks.length) {
        assert.equal(typeof m.notifydeleted, 'function', 'FAULT: starts a Task but has no notifydeleted() to stop it');
        m.notifydeleted();
        assert.equal(running(m), 0, 'FAULT: a Task still runs after notifydeleted()');
    }
}
"""

# The tests of each script beyond exercise(): independent blocks, each on new boxes (load(args)). A message that starts with
# FAULT: names a fault found when the scripts came back (2026-12-17/18); EXPECT lists what each original must show (--self-test).
TESTS = {
    'tap.2dknobui.js': ["""
let m = load([0, 100]); m.msg_float(50); near(last(m)[0], 50, 'output');
const s = m.getvalueof(); m.msg_float(10); m.setvalueof(s); near(last(m)[0], 50, 'pattr: value back');"""],
    'tap.3dknobui.js': ["""
let m = load([0, 100]); m.msg_float(50); near(last(m)[0], 50, 'output');
const s = m.getvalueof(); m.msg_float(10); m.setvalueof(s); near(last(m)[0], 50, 'FAULT: pattr with a range 0 100: value back');"""],
    'tap.twinsliderui.js': ["""
let m = load([5]); assert.deepStrictEqual(m.box.rect.slice(2), [161, 26], 'the box takes the size of the background picture');
m.msg_float(2.5); assert.deepStrictEqual(last(m), [2.5, 2.5]);
const s = m.getvalueof(); m.msg_float(1); m.setvalueof(s); assert.deepStrictEqual(last(m), [2.5, 2.5], 'FAULT: pattr with a multiplier 5: value back');""", """
let m = load([5]); m.link(0); m.msg_float(2.5); m.set('bottom', 4); m.bang(); assert.deepStrictEqual(last(m), [2.5, 4], 'two sliders');"""],
    'tap.rangedialui.js': ["""
let m = load([]); m.inlets = 2; m.inlet = 0; m.msg_float(0.4); m.inlet = 1; m.msg_float(0.2);
assert.deepStrictEqual([last(m, 0)[0], last(m, 1)[0]], [0.4, 0.2]);
const s = m.getvalueof(); m.inlet = 0; m.msg_float(0.9); m.inlet = 1; m.setvalueof(s);
near(m.val, 0.4, 'FAULT: pattr after a message into the right inlet: position'); near(m.rangeVal, 0.2, 'FAULT: the width stays');"""],
    'tap.adsrui.js': ["""
let m = load([]); m.sustain(-20); near(m.yValues[1], 0.1, 'FAULT: after a sustain message the point the mouse moves');""", """
let m = load([]); m.sustain(-20); const x = (m.xValues[1] + m.xValues[2]) / 2 * m.width, y = (1 - m.yValues[1]) * m.height;
m.onclick(x, y, 1, 0, 0, 0, 0, 0); assert.equal(m.select, 3, 'a click on the sustain line selects it');
m.ondrag(x, y, 1, 0, 0, 0, 0, 0); near(m.attr_sustain, -20, 'FAULT: a drag without moving keeps the sustain level');""", """
let m = load([]); m.bang(); assert.deepStrictEqual(m.$.out.filter(o => o[0] === 0).slice(-4).map(o => o[1][0]), ['attack', 'decay', 'sustain', 'release']);"""],
    'tap.keyboardui.js': ["""
let m = load([]); m.inlet = 0; m.list(60, 127); m.list(64, 63.5);
const s = m.getvalueof(); m.flush(); assert(!m.selected.includes(60));
m.setvalueof(...s); assert(m.selected.includes(60) && m.selected.includes(64), 'FAULT: pattr: the saved keys come back');""", """
let m = load([]); m.octaves(1); m.inlet = 0; m.list(30, 100); m.transpose(10);
assert(!m.selected.includes(40), 'FAULT: after octaves 1, transpose keeps the range of one octave (40 is above it)');""", """
let m = load([]); m.inlet = 1; m.list(...Array.from({length: 16}, (_, i) => 25 + i)); m.inlet = 2; m.list(...Array(16).fill(0.5));
const why = 'FAULT: with all 16 keys taken, a new key replaces the last changed one';
m.inlet = 0; try { m.list(50, 100); } catch (e) { throw new Error(why + ': ' + e.message); } assert(m.selected.includes(50), why);""", """
let m = load([]); m.inlet = 0; m.list(60, 127); m.list(60, 127); assert(!m.selected.includes(60), 'the same key again turns it off');"""],
    'tap.waveformui.js': ["""
let m = load([5, 5000]); m.loadbang(); m.loadbang(); tick(m); assert(running(m) <= 1, 'FAULT: a second loadbang starts a second redrawing task');""", """
let m = load([5, 5000]); m.inlet = 5; m.set(200, 1200); m.inlet = 0; m.list(0.1, 0.5, 0.2, 0.6); m.bang();
assert(last(m, 0).every(Number.isFinite), 'the selected region (1) goes out of outlet 0');
m.onclick(45, 2, 1, 0, 0, 0, 0, 0); assert.equal(m.selected, 4, 'a click on the 5th button selects region 5');
near(last(m, 4)[0], 200, 'region 5 starts at 200 ms (set 200 1200 in its inlet)');"""],
    'tap.xyui.js': ["""
let m = load([5], 214, 178); m.loadbang(); m.list(2.5, 0.25); assert.deepStrictEqual(last(m), [2.5, 0.25]);
const n = m.$.out.length; resize(m, 300, 150); assert.equal(m.$.out.length, n, 'FAULT: a resize sends a value');
assert.deepStrictEqual(Array.from(m.getvalueof()).map(x => +x.toFixed(9)), [2.5, 0.25], 'FAULT: a resize keeps the value');""", """
let m = load([5], 214, 178); const r = m.vradius; resize(m, 300, 150); near(m.vradius * 150, r * 178, 'FAULT: a resize keeps the size of the ball in pixels');"""],
    'tap.xy-separationui.js': ["""
let m = load([0, 0, 0, 0, 0, 0, 0.3]); near(m.vradius, 0.3, 'FAULT: the 7th argument is the radius');""", """
let m = load([], 240, 159); m.loadbang(); m.list(0.5, 0.25); const v = last(m, 0), n = m.$.out.length;
resize(m, 300, 200); assert.equal(m.$.out.length, n, 'FAULT: a resize sends a value');
assert.deepStrictEqual(Array.from(m.getvalueof()).map(x => +x.toFixed(9)), v, 'FAULT: a resize keeps the value');""", """
let m = load([], 240, 159); m.onclick(20, 20, 1, 0, 0, 0, 0, 0); m.onclick(30, 30, 1, 0, 0, 0, 0, 0); assert(running(m) <= 1, 'FAULT: every click starts another task');"""],
    'tap.xy-faderui.js': ["""
let m = load([], 150, 150); m.list(0.2, 0.7); assert.deepStrictEqual([last(m, 0)[0], last(m, 1)[0]].map(x => +x.toFixed(9)), [0.2, 0.7], 'FAULT: list 0.2 0.7 comes out the same');""", """
let m = load([], 150, 150); m.set(0.3, 0.6); m.bang(); assert.deepStrictEqual([last(m, 0)[0], last(m, 1)[0]].map(x => +x.toFixed(9)), [0.3, 0.6], 'set 0.3 0.6, then bang');""", """
let m = load([], 150, 150); m.inlet = 1; m.msg_float(0.9); near(last(m, 1)[0], 0.9, 'FAULT: 0.9 into the right inlet');""", """
let m = load([], 150, 150); m.loadbang(); const n = m.$.out.length; resize(m, 160, 160); assert.equal(m.$.out.length, n, 'FAULT: a resize sends a value');""", """
let m = load([], 150, 150); m.onclick(15 + 60, 15 + 30, 1, 0, 0, 0, 0, 0); near(last(m, 0)[0], 0.5, 'the mouse, x'); near(last(m, 1)[0], 0.75, 'the mouse, y');"""],
    'tap.xy-dragdialsui.js': ["""
let m = load([], 240, 159); m.loadbang(); m.list(2, 0.25, 0.75);
assert.deepStrictEqual(m.$.out.filter(o => o[1][0] === 2).pop()[1], [2, 0.25, 0.75, 0.5], 'FAULT: list 2 0.25 0.75 moves dial 2 (the help says so)');""", """
let m = load([], 240, 159); m.move('position', 3, 0.6); assert.deepStrictEqual(m.$.out.filter(o => o[1][0] === 3).pop()[1].slice(0, 2), [3, 0.6]);"""],
    'tap.windowdragui.js': ["""
let m = load([]); m.onclick(10, 5, 1, 0, 0, 0, 0, 0); m.ondrag(30, 15, 1, 0, 0, 0, 0, 0);
assert.deepStrictEqual(m.$.window, [['window', 'size', 120, 110, 420, 310], ['window', 'exec']], 'the window moves with the mouse');"""],
    'tap.biquad_calc.js': ["""
let m = load([]); m.inlets = 3; m.inlet = 0; m.msg_float(1000);
const w = 2 * Math.PI * 1000 / 44100, a = Math.sin(w) / 10;
assert.deepStrictEqual(last(m).map(x => +x.toFixed(12)), [a, 0, -a, -2 * Math.cos(w), 1 - a].map(x => +x.toFixed(12)), 'band pass');""", """
let m = load(['peaknotch', 500, 2, 4]); m.inlet = 0; m.msg_float(500); assert(last(m).every(Number.isFinite), 'peak/notch');"""],
}
TASK = 'starts a Task but has no notifydeleted'
EXPECT = {      # what each original in scripts/known/jsui-original/ must show; (text, new) = replace first, to get past a fault
    'tap.3dknobui.js': ['range 0 100'],
    'tap.adsrui.js': ['after a sustain message', 'drag without moving'],
    'tap.keyboardui.js': ['saved keys', 'transpose keeps', 'all 16 keys'],
    'tap.rangedialui.js': ['right inlet'],
    'tap.twinsliderui.js': ['no such picture for Max 9: dualSlider.background.pct'],
    ('tap.twinsliderui.js', ('.pct"', '.png"')): ['multiplier 5'],
    'tap.waveformui.js': [TASK, 'second loadbang'],
    'tap.xyui.js': [TASK, 'resize sends', 'size of the ball'],
    'tap.xy-separationui.js': [TASK, '7th argument', 'resize sends', 'every click'],
    'tap.xy-faderui.js': [TASK, 'list 0.2 0.7', '0.9 into the right inlet', 'resize sends'],
    'tap.xy-dragdialsui.js': [TASK, 'list 2 0.25 0.75'],
}

BINMODUI = r"""
// tap.binmodui.js reads its values from the pixels of its own picture: this sketch remembers the drawn curve
const W = 336, H = 116, aspect = W / H;                         // the box in the help of tap.fft.binmodulator~
let points = [], clear = null;
const m = load([], W, H);
Object.assign(m.sketch, {glclearcolor: c => { clear = Array.from(c); }, beginstroke: () => { points = []; },
    strokepoint: (x, y) => points.push([x, y]),
    getpixel: (x, y) => {
        const wx = (x / W * 2 - 1) * aspect, i = wx <= points[1][0] ? 0 : 1, [a, b] = [points[i], points[i + 1]];
        const wy = a[1] + (b[1] - a[1]) * (wx - a[0]) / (b[0] - a[0]);
        return Math.abs((1 - wy) / 2 * H - y) <= 1 ? [0, 0, 0, 1] : clear;
    }});
// The square wave has always written one value too many, at the right edge (65); the LFO bank takes up to 512.
const values = () => { const v = last(m); assert(v.length === 64 || v.length === 65, v.length + ' values'); v.forEach(x => assert(x >= 0 && x <= 1, 'value ' + x)); return v; };
assert.equal(m.inlets, 6);
assert.equal(m.outlets, 6);
m.loadbang();
for (const mode of ['curve', 'square', 'clickable']) {
    m.controlmode(mode);
    m.bang();
    const before = values();
    m.onclick(W / 2, 10, 1, 0, 0, 0, 0, 0);
    assert.notDeepEqual(values(), before, mode + ': a click changes the values');
}
m.controlmode('curve');
for (const [inlet, v] of [[2, -0.5], [3, 0.1], [4, 0.75], [5, 0.25]]) { m.inlet = inlet; m.msg_float(v); }
assert.deepEqual(last(m, 4), [0.75]);
values();
for (const message of ['frgb', 'brgb', 'handlergb']) {
    assert.equal(typeof m[message], 'function', 'FAULT: ' + message + ' is no function: the message does not arrive');
    m[message](255, 0, 51);
}
assert.deepEqual(clear.slice(0, 3), [1, 0, 0.2], 'FAULT: brgb sets the background');
const state = Array.from(m.getvalueof());
assert.deepEqual(state.slice(9, 12), [1, 0, 0.2], 'FAULT: handlergb sets the colour of the handles');
m.controlmode('square');
m.brgb(0, 0, 0);
m.setvalueof(...state);
assert.deepEqual(Array.from(m.getvalueof()).slice(0, 19), state.slice(0, 19), 'the saved state comes back');
m.list(...Array(64).fill(0.5));
m.onresize(100, 100);
"""
TESTS['tap.binmodui.js'] = [BINMODUI]
EXPECT[('tap.binmodui.js', ('\tvbrgb[0] = r/255.', '\tbfrgb[0] = r/255.'))] = ['bfrgb is not defined']
EXPECT[('tap.binmodui.js', ('vhandlergb', 'handlergb'))] = ['handlergb is no function']


def picture_size(path):
    """Width and height of a PNG or TIFF (no imaging library in CI)."""
    with open(path, 'rb') as f:
        data = f.read()
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return list(struct.unpack('>II', data[16:24]))
    order = {b'II': '<', b'MM': '>'}[data[:2]]
    at = struct.unpack(order + 'I', data[4:8])[0]
    size = {}
    for i in range(struct.unpack(order + 'H', data[at:at + 2])[0]):
        tag, kind, _, value = struct.unpack(order + 'HHI4s', data[at + 2 + 12 * i:at + 14 + 12 * i])
        if tag in (256, 257):
            size[tag] = struct.unpack(order + ('H' if kind == 3 else 'I'), value[:2 if kind == 3 else 4])[0]
    return [size[256], size[257]]


def pictures():
    found = dict(MAX_PICTURES)
    if os.path.isdir(MEDIA):
        for name in os.listdir(MEDIA):
            if name.lower().endswith(('.png', '.tif', '.tiff')):
                found[name] = picture_size(os.path.join(MEDIA, name))
    return found


def run(name, source):
    """Exit status and the error lines of the generic run and every block of the script's own test."""
    body = 'check(() => exercise([]));\n' + ''.join('check(() => {%s\n});\n' % b for b in TESTS.get(name, [])) + 'done();\n'
    data = json.dumps({'source': source, 'pictures': pictures()})
    r = subprocess.run(['node', '-e', HARNESS + body], input=data, capture_output=True, text=True, encoding='utf-8', errors='replace')
    lines = [line.strip() for line in r.stderr.splitlines() if re.match(r'\w*Error\b', line)]
    return r.returncode, lines or ([r.stderr.strip()[-400:]] if r.returncode else [])


def self_test(scripts):
    bad = 0
    for name in scripts:
        with open(os.path.join(JS, name), encoding='utf-8') as f:
            code, why = run(name, f.read())
        if code:
            bad += 1
            print('self-test: %s fails: %s' % (name, why))
    for key, expected in sorted(EXPECT.items(), key=str):
        name, change = key if isinstance(key, tuple) else (key, None)
        original = os.path.join(ORIGINALS, name)
        with open(original if os.path.isfile(original) else os.path.join(JS, name), encoding='utf-8') as f:
            source = f.read()
        if change:
            if change[0] not in source:
                bad += 1
                print('self-test: %s: the text to change is not there: %r' % (name, change[0]))
            source = source.replace(*change)
        code, why = run(name, source)
        for text in expected:
            if not any(text in line and 'FAULT' in line for line in why):
                bad += 1
                print('self-test: %s%s: fault not found: %s (%s)' % (name, ' with %r' % (change,) if change else '', text, why[:2] or 'passes'))
    originals = sorted(os.listdir(ORIGINALS))
    for name in originals:
        if name not in scripts or name not in EXPECT:
            bad += 1
            print('self-test: an original without a script or without EXPECT: ' + name)
    print('self-test: %d scripts, %d originals, %d expected faults, %s' % (
        len(scripts), len(originals), sum(map(len, EXPECT.values())), 'FAILED' if bad else 'ok'))
    return 1 if bad else 0


def main(argv):
    if argv not in ([], ['--self-test']):
        print(__doc__)
        return 2
    if not shutil.which('node'):
        sys.exit('not installed: node')
    scripts = sorted(f for f in os.listdir(JS) if f.endswith('.js'))
    if argv:
        return self_test(scripts)
    bad = 0
    for name in scripts:
        with open(os.path.join(JS, name), encoding='utf-8') as f:
            code, why = run(name, f.read())
        print('%s: %s' % (name, '\n    '.join(why) if code else 'ok'))
        bad += bool(code)
    print('%d scripts, %d with faults' % (len(scripts), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
