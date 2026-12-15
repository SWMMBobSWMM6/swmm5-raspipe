#!/usr/bin/env python3
"""v1.4.1 checks, on every sample in the app, DW and SWE, RASPIPE_PRESSURE_AREA off and 12.566:
(1) browser engine 1.3.1 against native 1.3.1, .out byte for byte;
(2) null control, native 1.3 (build 239a0d3a930f) against native 1.3.1, so every change is accounted for.

Usage: python3 wasm/parity141.py NATIVE_131 NATIVE_13 WASM_131 [workdir]
Reads the samples from app/dist/SWMM5-RASPIPE.html and writes wasm/parity141.json.
"""
import json, subprocess, os, re, struct, sys, glob
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N131, N13, W131 = sys.argv[1:4]
W = sys.argv[4] if len(sys.argv) > 4 else '/tmp/par141'
os.makedirs(W, exist_ok=True)
html = open(R + '/app/dist/SWMM5-RASPIPE.html').read()
m = re.search(r'const SAMPLES=(\[.*?\]);\nconst WASM_B64', html, re.S)
S = json.loads(m.group(1).replace('<\\/script', '</script').replace('<\\!--', '<!--'))


def floats(b):
    n = len(b) // 4
    return struct.unpack(f'<{n}f', b[:n * 4])


def relerr(a, b):
    e = 0
    for u, v in zip(floats(a), floats(b)):
        if u == u and v == v and abs(u) > 1e-3:
            e = max(e, abs(u - v) / abs(u))
    return e


def run_native(exe, d, tag):
    for f in glob.glob(f'{d}/{tag}.*'):
        if not f.endswith('.inp'):
            os.remove(f)
    subprocess.run([exe, d + '/m.inp', f'{d}/{tag}.rpt', f'{d}/{tag}.out'], stdout=subprocess.DEVNULL, timeout=300)
    return open(f'{d}/{tag}.out', 'rb').read()


null, par = [], []
for s in S:
    t = re.sub(r'(?mi)^\s*FLOW_ROUTING\s+\S+', 'FLOW_ROUTING RASPIPE', s['inp'])
    for tag, extra in (('dw', ''), ('swe', 'RASPIPE_EQUATIONS SWE\n'),
                       ('dw_pa', 'RASPIPE_PRESSURE_AREA 12.566\n'),
                       ('swe_pa', 'RASPIPE_EQUATIONS SWE\nRASPIPE_PRESSURE_AREA 12.566\n')):
        d = W + '/' + s['file'].replace('.inp', '') + '_' + tag
        os.makedirs(d, exist_ok=True)
        open(d + '/m.inp', 'w').write(t.replace('[OPTIONS]\n', '[OPTIONS]\n' + extra, 1))
        new = run_native(N131, d, 'n')
        old = run_native(N13, d, 'o')
        null.append((s['file'], tag, 'identical' if old == new else relerr(old, new)))
        for f in glob.glob(d + '/m.out') + glob.glob(d + '/m.rpt'):
            os.remove(f)
        subprocess.run(['node', '--no-warnings', R + '/wasm/runwasi.mjs', W131, d, '/m.inp', '/m.rpt', '/m.out'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        b = open(d + '/m.out', 'rb').read() if os.path.exists(d + '/m.out') else b''
        par.append((s['file'], tag, 'identical' if new == b else relerr(new, b)))
same = sum(1 for r in par if r[2] == 'identical')
nsame = sum(1 for r in null if r[2] == 'identical')
out = dict(null=dict(same=nsame, n=len(null), rows=null), parity=dict(same=same, n=len(par), rows=par,
           worst=max([r[2] for r in par if r[2] != 'identical'], default=0.0)))
json.dump(out, open(R + '/wasm/parity141.json', 'w'), indent=0)
print('null (1.3 vs 1.3.1 native)', nsame, 'of', len(null))
print('parity (wasm vs native 1.3.1)', same, 'of', len(par), 'worst relative', out['parity']['worst'])
for r in par:
    if r[2] != 'identical':
        print('  PAR', r)
for r in null:
    if r[2] != 'identical':
        print('  NULL', r)
