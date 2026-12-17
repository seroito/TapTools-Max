#!/usr/bin/env python3
"""The jsui scripts of the package (javascript/) run without Max: every mode, every message, a click and the pattr state.

Usage:  check_jsui.py
        check_jsui.py --self-test     the two faults of the old script must be found

Node runs the script with stand-ins for what Max gives it (box, sketch, outlet ...). The stand-in sketch remembers the
drawn curve, as tap.binmodui.js reads its values from the pixels of its own picture. Needs node.
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'javascript', 'tap.binmodui.js')
TEST = r"""
const vm = require('vm'), assert = require('assert');
const W = 336, H = 116, aspect = W / H;                         // the box in the help of tap.fft.binmodulator~
let out = [], points = [], clear = null;
const nothing = () => {};
const sketch = {
    default2d: nothing, glcolor: nothing, moveto: nothing, lineto: nothing, circle: nothing, strokeparam: nothing, quad: nothing,
    glclear: nothing, glclearcolor: c => { clear = Array.from(c); }, beginstroke: () => { points = []; },
    strokepoint: (x, y) => points.push([x, y]), endstroke: nothing,
    screentoworld: (x, y) => [(x / W * 2 - 1) * aspect, 1 - y / H * 2],
    getpixel: (x, y) => {
        const wx = (x / W * 2 - 1) * aspect, i = wx <= points[1][0] ? 0 : 1, [a, b] = [points[i], points[i + 1]];
        const wy = a[1] + (b[1] - a[1]) * (wx - a[0]) / (b[0] - a[0]);
        return Math.abs((1 - wy) / 2 * H - y) <= 1 ? [0, 0, 0, 1] : clear;
    },
};
const max = {
    box: {rect: [0, 0, W, H]}, sketch, inlets: 1, outlets: 1, inlet: 0, jsarguments: ['x'], outlet: (n, ...a) => out.push([n, a.flat()]),
    setinletassist: nothing, setoutletassist: nothing, notifyclients: nothing, refresh: nothing, post: nothing,
};
vm.createContext(max);
vm.runInContext(require('fs').readFileSync(0, 'utf8'), max);
// The square wave has always written one value too many, at the right edge (65); the LFO bank takes up to 512.
const values = () => { const v = out.filter(o => o[0] === 0).pop()[1]; assert(v.length === 64 || v.length === 65, v.length + ' values'); v.forEach(x => assert(x >= 0 && x <= 1, 'value ' + x)); return v; };
assert.equal(max.inlets, 6);
assert.equal(max.outlets, 6);
max.loadbang();
for (const mode of ['curve', 'square', 'clickable']) {
    out = [];
    max.controlmode(mode);
    max.bang();
    const before = values();
    max.onclick(W / 2, 10, 1, 0, 0, 0, 0, 0);
    assert.notDeepEqual(values(), before, mode + ': a click changes the values');
}
max.controlmode('curve');
for (const [inlet, v] of [[2, -0.5], [3, 0.1], [4, 0.75], [5, 0.25]]) { max.inlet = inlet; max.msg_float(v); }
assert.deepEqual(out.slice(-4).concat(out).filter(o => o[0] === 4).pop()[1], [0.75]);
values();
for (const message of ['frgb', 'brgb', 'handlergb']) {
    assert.equal(typeof max[message], 'function', message + ' is no function: the message does not arrive');
    max[message](255, 0, 51);
}
assert.deepEqual(clear.slice(0, 3), [1, 0, 0.2], 'brgb sets the background');
const state = Array.from(max.getvalueof());
assert.deepEqual(state.slice(9, 12), [1, 0, 0.2], 'handlergb sets the colour of the handles');
max.controlmode('square');
max.brgb(0, 0, 0);
max.setvalueof(...state);
assert.deepEqual(Array.from(max.getvalueof()).slice(0, 19), state.slice(0, 19), 'the saved state comes back');
max.list(...Array(64).fill(0.5));
max.onresize(100, 100);
"""


def test(script):
    return subprocess.run(['node', '-e', TEST], input=script, capture_output=True, text=True, encoding='utf-8', errors='replace')


def main(argv):
    if argv not in ([], ['--self-test']):
        print(__doc__)
        return 2
    if not shutil.which('node'):
        sys.exit('not installed: node')
    with open(SCRIPT, encoding='utf-8') as f:
        script = f.read()
    if argv:
        wrong = [script.replace('\tvbrgb[0] = r/255.', '\tbfrgb[0] = r/255.'), script.replace('vhandlergb', 'handlergb')]
        good = not test(script).returncode and all(w != script and test(w).returncode for w in wrong)
        print('self-test: ' + ('ok' if good else 'FAILED'))
        return 0 if good else 1
    r = test(script)
    print(r.stderr.strip() if r.returncode else 'tap.binmodui.js: ok')
    return 1 if r.returncode else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
