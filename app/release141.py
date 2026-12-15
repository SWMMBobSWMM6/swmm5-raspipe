#!/usr/bin/env python3
"""Release 1.4.1: engine 1.3.1 (fixes RP-20 and RP-21, adds RP-22 to the register).

The data files build.py reads (vals.json, data.json and the run outputs behind them) are not kept in
this repository, so 1.4.1 is made by editing the shipped 1.4 files in app/dist in place:
  - the browser engine inside the page is replaced by wasm/swmm5_rp.wasm (wasm/build141.sh);
  - the page's DATA gets the new register entries, provenance, headline and AI-use text;
  - the About tab gets a "What changed in 1.4.1" card and the version reads 1.4.1;
  - the Doc tab and the .docx get one new section, "What changed in 1.4.1", before
    "What this does not show", with its one-sentence summary and a contents entry;
  - the browser parity figure moves from 40 of 44 to 42 of 48 (wasm/parity141.json) everywhere;
  - the AI-use text (About tab, Doc tab, .docx and .md) says what Claude did for 1.4.1 and that Bob merged
    the two fixes, and two section summaries in the Doc say the same;
  - the technical summary (.md, in the page and beside it) gets the same changes.
Every other number in the page and the documents is that of 1.4.
The text changes were also made in the sources (app.src.html, doc/essay.md, doc/essay.json, and the
version, byline and file names in build.py and mkmd.py). A full rebuild would still need patch_data()
run on data.json after mkdata14.py, and the parity figures read from wasm/parity141.json.

Usage: python3 app/release141.py   (from the repository root, once, on the 1.4 files)
"""
import base64, html, json, os, re, shutil, subprocess, tempfile, zipfile

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = R + '/app/dist'
BUILD_OLD, BUILD = '239a0d3a930f', 'f338daf59a52'
PAR = json.load(open(R + '/wasm/parity141.json'))
NPAR, SPAR = PAR['parity']['n'], PAR['parity']['same']
PAR_TEXT = f"{SPAR} of {NPAR} runs byte for byte; on the others the largest flow difference was 0.01 cfs on an 8 cfs link"
assert (SPAR, NPAR) == (42, 48)

DEFECTS = [
    ["RP-20", "With RASPIPE_PRESSURE_AREA on, a manhole that could pond lost that storage above its rim: on EXTRAN 1 "
     "with 1,000 ft² of ponding, 1,000 ft² per foot above the rim where 1,012.566 was meant. Found by a Lean proof "
     "of this code. Fixed in engine 1.3.1; peak head at 80408 moves 0.013 ft.", "fixed", "ok"],
    ["RP-21", "The report's largest volume residual counted solves that a later trial threw away: 3,794 ft³ on a "
     "stress deck that kept 3.4e-7 ft³. Found by a Lean proof of this code. Fixed in engine 1.3.1; a new line gives "
     "the worst unconverged solve, and no .out changes.", "fixed", "ok"],
    ["RP-22", "SWMM books a routing step's flows half at its start and half at its end; RASPIPE hands it means over "
     "the step. So SWMM's continuity figure for a RASPIPE run carries a booking term, 12.5 ft³ or 0.033% on a "
     "steady 5 cfs deck, while the solver's own ledger closes. Proved, and matched on 39 decks to 1e-6 ft³. Not "
     "changed.", "open", "hi"],
]

AI0_OLD = ("installed HEC-RAS 7.0.2 and ran it on his own machine for version 1.4, and set the standing requirements "
           "for testing, documentation and units. Responsibility for the work is his. He has not yet reviewed this build.")
AI0_NEW = ("installed HEC-RAS 7.0.2 and ran it on his own machine for version 1.4, asked for a Lean proof of the "
           "engine's own code and merged its two fixes for version 1.4.1, and set the standing requirements for "
           "testing, documentation and units. Responsibility for the work is his. He has not yet reviewed this build "
           "as a whole.")
AI1_ADD = (" For version 1.4.1 it modelled the engine's C code in Lean 4 and proved properties of it, ran four of "
           "those models against the compiled C, found the two defects RP-20 and RP-21 that way and fixed them, "
           "measured the booking term RP-22, rebuilt the browser engine, and updated this page and its documents.")
AI3_OLD = "No person has reviewed the code, the figures or this text."
AI3_NEW = "Apart from the two 1.4.1 fixes, which Bob merged, no person has reviewed the code, the figures or this text."

PROV_OLD = f"<code>raspipe.c</code> 1.3, build <code>{BUILD_OLD}</code>"
PROV_NEW = f"<code>raspipe.c</code> 1.3.1, build <code>{BUILD}</code>"
PROV_CARRY_AFTER = "22 of 22 runs with the new option absent match engine 1.2 byte for byte."
PROV_CARRY = (" Engine 1.3 results carried to 1.3.1 the same way: 58 of 63 test decks and 46 of 48 sample runs give "
              "the same <code>.out</code>; the rest use <code>RASPIPE_PRESSURE_AREA</code>, where flooding rate "
              "moves by less than 1e-6 cfs and, in one SWE sample run, flow by at most 0.0024 cfs.")

DOC_H = "What changed in 1.4.1"
DOC_LEDE = ("A Lean proof of this engine's own code found two defects, now fixed in engine 1.3.1, and a booking term "
            "in SWMM's continuity report that stays in the register.")
DOC_P = [
    "In December 2026 the C code of this engine was modelled in Lean 4, a proof assistant whose kernel checks every "
    "step, one function at a time: the volume tables, the table search, the face law, the matrix and its pivots, "
    "the ledger, the pipe-step loop and the backtrack. Four of the models were run against the compiled C on 39,643 "
    "values and agreed on every one. The work is public as swmm5-raspipe-lean. It turned up three things.",
    "The first was in the manhole tables. With `RASPIPE_PRESSURE_AREA` on, every table point above the crown carries "
    "the extra storage, but the slope handed on above the last point, the rim, left it out when the manhole could "
    "pond. On EXTRAN 1 with `ALLOW_PONDING YES` and 1,000 ft² (92.9 m²) of ponding at every junction, all 8 "
    "manholes stored 1,000 ft² per foot above the rim where 1,012.566 ft² (94.07 m²) was meant. Engine 1.3.1 "
    "carries the same slope past the last point, and the peak head at node 80408 drops 0.013 ft (4 mm). On the 63 "
    "test decks, none of which ponds, 58 give the same `.out` byte for byte and the other 5 differ only in flooding "
    "rate, by less than a millionth of a cfs. This is RP-20.",
    "The second was in the report. The largest volume residual counted solves that a later trial threw away. On a "
    "stress deck with the Courant control off it read 3,794 ft³ (107 m³), though no step was left unsolved and the "
    "ledger closed to 1.3e-6 ft³. It now counts only the solves a step keeps, 3.4e-7 ft³ on that deck, and a new "
    "line gives the worst unconverged solve. No `.out` file changed. This is RP-21.",
    "The third is not a defect in the solver. SWMM books each routing step's flows half at its start and half at "
    "its end, as if they were values at an instant, and RASPIPE hands it means over the step. The proof gives the "
    "difference exactly, and on all 39 RASPIPE decks the gap between SWMM's continuity figure and the solver's own "
    "ledger matches it to 1e-6 ft³. On a steady 5 cfs deck it is 12.5 ft³ (0.354 m³), which SWMM prints as a "
    "0.033% continuity error while the ledger closes to 6e-5 ft³. The small continuity errors RASPIPE prints are "
    "bookkeeping, not lost water. That stays in the register as RP-22.",
    f"The browser engine was rebuilt from the same source. It gives the native `.out` byte for byte on {SPAR} of "
    f"{NPAR} sample runs; on the others the largest flow difference is 0.01 cfs on an 8 cfs link. The other numbers "
    "in this essay are those of version 1.4.",
]
ABOUT_CARD = (
    '      <div class="card"><h3>What changed in 1.4.1</h3><ul style="margin:0;padding-left:18px;line-height:1.6">\n'
    '        <li>Engine 1.3.1 fixes two defects that a Lean proof of the engine\'s own code found: a ponding manhole now '
    'keeps its <code>RASPIPE_PRESSURE_AREA</code> storage above the rim (RP-20), and the report\'s largest volume '
    'residual counts only the solves a step keeps, with the worst unconverged solve on its own line (RP-21).</li>\n'
    '        <li>The register gains RP-22: SWMM\'s continuity figure for a RASPIPE run carries a booking term, not lost '
    'water.</li>\n'
    f'        <li>The browser engine is rebuilt from the same source: {SPAR} of {NPAR} sample runs match the native '
    'build byte for byte.</li>\n'
    '        <li>The Doc has a new section on these changes. Its other numbers are those of 1.4.</li>\n'
    '      </ul></div>\n')
LEDE_AI_OLD = "at Bob's direction, and no person has reviewed the code."
LEDE_AI_NEW = "at Bob's direction, and no person has reviewed the code beyond the two 1.4.1 fixes Bob merged."
LEDE_NS_OLD = "No field data, four HEC-RAS plans on one machine, and no person has reviewed the code."
LEDE_NS_NEW = ("No field data, four HEC-RAS plans on one machine, and no person has reviewed the code beyond the two "
               "1.4.1 fixes.")
PAGE_OLD = "there is no field data, and no person has reviewed the code. To try"
PAGE_NEW = "there is no field data, and no person has reviewed the code beyond the two 1.4.1 fixes. To try"
MD_REVIEW_OLD = "Human review: none. No person has reviewed the code, the figures or the text."
MD_REVIEW_NEW = ("Human review: Bob merged the two 1.4.1 fixes; no person has reviewed the rest of the code, the figures "
                 "or the text.")
BYLINE_OLD = "SWMM5 RASPIPE 1.4, engine 1.3 · November 2026"
BYLINE_NEW = "SWMM5 RASPIPE 1.4.1, engine 1.3.1 · November 2026, revised December 2026"


def sub_(s):
    return s.replace('</script', '<\\/script').replace('<!--', '<\\!--')


def one(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:80])
    return s.replace(a, b)


def inl(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    return s


def patch_md(md):
    md = one(md, 'version: 1.4.0\ndate: 2026-11-19', 'version: 1.4.1\ndate: 2026-12-15')
    md = one(md, 'github.com/SWMMBobSWMM6/swmm5-raspipe (not yet updated to 1.4)', 'github.com/SWMMBobSWMM6/swmm5-raspipe')
    md = one(md, f'{{name: RASPIPE, version: 1.3, file: src/solver/raspipe.c, build: {BUILD_OLD},',
             f'{{name: RASPIPE, version: 1.3.1, file: src/solver/raspipe.c, build: {BUILD},')
    md = one(md, '(`raspipe.c:1395` `tabSplit(t, RasPipePressArea * p->barrels)`)',
             '(`raspipe.c:1406` `tabSplit(t, RasPipePressArea * p->barrels)`)')
    md = one(md, 'the highest pipe it borrows from (`raspipe.c:1366-1367`).',
             'the highest pipe it borrows from (`raspipe.c:1372-1373`, and above its last table point '
             '`raspipe.c:1381`, fixed in 1.3.1).')
    md = one(md, '- Browser against native, engine 1.3: 40 of 44', f'- Browser against native, engine 1.3.1: {SPAR} of {NPAR}')
    i = md.index('- Browser against native, engine 1.3.1')
    j = md.index('\n', i)
    md = md[:j + 1] + (
        '- Engine 1.3 to 1.3.1 (`wasm/parity141.py`, and the 63 decks in `tests/v` and `hecras/decks`): 58 of 63 '
        'decks and 46 of 48 sample runs give the same .out byte for byte; the rest use `RASPIPE_PRESSURE_AREA`, '
        'where flooding rate moves by less than 1e-6 cfs and, in one SWE sample run, flow by at most 0.0024 cfs.\n'
        '- Lean 4 proof of the engine code (github.com/SWMMBobSWMM6/swmm5-raspipe-lean, December 2026): 174 '
        'theorems on ten functions, checked by Lean\'s kernel; four of the models run against the compiled C on '
        '39,643 values with no disagreement. It found RP-20 and RP-21 and proved the booking identity behind RP-22, '
        'which matches all 39 RASPIPE decks to 1e-6 ft³.\n') + md[j + 1:]
    a = md.index('   - RP-19 (open):')
    b = md.index('\n', a)
    md = md[:b + 1] + '   - RP-22 (open): ' + DEFECTS[2][1] + '\n' + md[b + 1:]
    md = one(md, 'bash wasm/build13.sh                # WebAssembly engine (zig cc)',
             'bash wasm/build141.sh               # WebAssembly engine (zig cc), as shipped in 1.4.1\n'
             'python3 wasm/parity141.py NATIVE_131 NATIVE_13 wasm/swmm5_rp.wasm   # browser against native')
    md = one(md, AI0_OLD, AI0_NEW)
    md = one(md, 'and rebuilt this page and its documents.\n', 'and rebuilt this page and its documents.' + AI1_ADD + '\n')
    md = one(md, AI3_OLD, AI3_NEW)
    md = one(md, MD_REVIEW_OLD, MD_REVIEW_NEW)
    md = one(md, '## Changes\n', '## Changes\n- `1.4.1 (2026-12-15)`: engine 1.3.1. RP-20 fixed (ponding manhole '
             'keeps its pressure storage above the rim), RP-21 fixed (largest volume residual from the solves a step '
             'keeps; new "Worst unconverged solve" line), RP-22 added (SWMM continuity booking term); browser engine '
             f'rebuilt, {SPAR} of {NPAR} runs byte for byte against native; Doc section "What changed in 1.4.1". Other '
             'numbers are those of 1.4.\n')
    assert '40 of 44' not in md and BUILD_OLD not in md
    return md


def patch_data(Dd):
    Dd['defects'] += DEFECTS
    Dd['prov'] = one(Dd['prov'], PROV_OLD, PROV_NEW)
    Dd['prov'] = one(Dd['prov'], PROV_CARRY_AFTER, PROV_CARRY_AFTER + PROV_CARRY)
    Dd['headline'] = one(Dd['headline'], f'Engine 1.3, build <code>{BUILD_OLD}</code>.', f'Engine 1.3.1, build <code>{BUILD}</code>.')
    Dd['aiuse'][0] = one(Dd['aiuse'][0], AI0_OLD, AI0_NEW)
    Dd['aiuse'][1] = Dd['aiuse'][1] + AI1_ADD
    Dd['aiuse'][3] = one(Dd['aiuse'][3], AI3_OLD, AI3_NEW)
    return Dd


def doc_html():
    s = f'<details open id="d-what-changed-in-1-4-1"><summary><h2>{inl(DOC_H)}</h2></summary>'
    s += f'<p class="lede1"><i>{inl(DOC_LEDE)}</i></p>'
    s += ''.join(f'<p>{inl(p)}</p>' for p in DOC_P)
    return s + '</details>'


CODE_RPR = ('<w:rFonts w:ascii="Courier New" w:cs="Courier New" w:eastAsia="Courier New" w:hAnsi="Courier New"/>'
            '<w:sz w:val="19"/><w:szCs w:val="19"/>')


def xesc(t):
    return html.escape(t, quote=False).replace("'", '&apos;').replace('"', '&quot;')


def doc_xml():
    esc = xesc

    def runs(t, rpr=''):
        out = ''
        for k, part in enumerate(re.split(r'`([^`]+)`', t)):
            if not part:
                continue
            r = rpr
            if k % 2:
                r = rpr + CODE_RPR
            out += (f'<w:r>{"<w:rPr>" + r + "</w:rPr>" if r else ""}'
                    f'<w:t xml:space="preserve">{esc(part)}</w:t></w:r>')
        return out
    x = f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t xml:space="preserve">{esc(DOC_H)}</w:t></w:r></w:p>'
    x += ('<w:p><w:pPr><w:spacing w:after="160" w:line="290"/></w:pPr>'
          + runs(DOC_LEDE, '<w:i/><w:iCs/><w:color w:val="334155"/>') + '</w:p>')
    for p in DOC_P:
        x += '<w:p><w:pPr><w:spacing w:after="140" w:line="300"/></w:pPr>' + runs(p) + '</w:p>'
    return x


def patch_docx(src, dst):
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(src) as z:
        names = z.namelist()
        z.extractall(tmp)
    p = tmp + '/word/document.xml'
    x = open(p, encoding='utf-8').read()
    x = one(x, BYLINE_OLD, BYLINE_NEW)
    x = one(x, '40 of 44', f'{SPAR} of {NPAR}')
    x = one(x, AI0_OLD, xesc(AI0_NEW))
    x = one(x, 'and rebuilt this page and its documents.</w:t>', 'and rebuilt this page and its documents.' + xesc(AI1_ADD) + '</w:t>')
    x = one(x, AI3_OLD, AI3_NEW)
    x = one(x, xesc(LEDE_AI_OLD), xesc(LEDE_AI_NEW))
    x = one(x, LEDE_NS_OLD, LEDE_NS_NEW)
    x = one(x, PAGE_OLD, PAGE_NEW)
    h = '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t xml:space="preserve">What this does not show</w:t></w:r></w:p>'
    x = one(x, h, doc_xml() + h)
    open(p, 'w', encoding='utf-8').write(x)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.write(os.path.join(tmp, n), n)
    shutil.rmtree(tmp)


def main():
    hp = D + '/SWMM5-RASPIPE.html'
    h = open(hp, encoding='utf-8').read()
    assert BUILD_OLD in h, 'already patched?'
    # engine
    m = re.search(r"const WASM_B64='([A-Za-z0-9+/=]+)'", h)
    h = h[:m.start(1)] + base64.b64encode(open(R + '/wasm/swmm5_rp.wasm', 'rb').read()).decode() + h[m.end(1):]
    # data
    m = re.search(r'const DATA=(\{.*?\});\n', h, re.S)
    Dd = json.loads(m.group(1).replace('<\\/script', '</script').replace('<\\!--', '<!--'))
    h = h[:m.start(1)] + sub_(json.dumps(patch_data(Dd), separators=(',', ':'))) + h[m.end(1):]
    # the .md, inside the page and beside it
    mp = D + '/SWMM5-RASPIPE.md'
    md_old = open(mp, encoding='utf-8').read()
    md_new = patch_md(md_old)
    h = one(h, '<script type="text/markdown" id="app-md">\n' + md_old + '</script>',
            '<script type="text/markdown" id="app-md">\n' + md_new + '</script>')
    open(mp, 'w', encoding='utf-8').write(md_new)
    # visible text
    h = one(h, "const VERSION='1.4';", "const VERSION='1.4.1';")
    h = one(h, '      <div class="card"><h3>What changed in 1.4</h3>', ABOUT_CARD + '      <div class="card"><h3>What changed in 1.4</h3>')
    h = one(h, BYLINE_OLD, BYLINE_NEW)
    h = one(h, AI0_OLD, AI0_NEW)
    h = one(h, 'and rebuilt this page and its documents.</p>', 'and rebuilt this page and its documents.' + inl(AI1_ADD) + '</p>')
    h = one(h, AI3_OLD, AI3_NEW)
    h = one(h, LEDE_AI_OLD, LEDE_AI_NEW)
    h = one(h, LEDE_NS_OLD, LEDE_NS_NEW)
    h = one(h, PAGE_OLD, PAGE_NEW)
    h = one(h, '<details open id="d-what-this-does-not-show">', doc_html() + '<details open id="d-what-this-does-not-show">')
    h = one(h, '<a href="#d-what-this-does-not-show">', f'<a href="#d-what-changed-in-1-4-1">{inl(DOC_H)}</a><a href="#d-what-this-does-not-show">')
    # the .docx, beside the page and inside it
    xp = D + '/SWMM5-RASPIPE.docx'
    patch_docx(xp, xp + '.new')
    os.replace(xp + '.new', xp)
    m = re.search(r"const DOCX_B64='([A-Za-z0-9+/=]+)'", h)
    assert m, 'docx blob'
    h = h[:m.start(1)] + base64.b64encode(open(xp, 'rb').read()).decode() + h[m.end(1):]
    # the browser parity figure, wherever the page quotes it
    h = h.replace('40 of 44', f'{SPAR} of {NPAR}')
    assert BUILD_OLD not in h and '40 of 44' not in h
    open(hp, 'w', encoding='utf-8').write(h)
    print('patched', hp, len(h) // 1024, 'KB;', mp, ';', xp)


if __name__ == '__main__':
    main()
