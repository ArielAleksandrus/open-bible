"""Apply R2 verse texts onto the repo JSON + md, keeping the repo's line layout.

Usage: python3 -I apply.py <repo_root> <lang_dir> <r2_json> <cjk 0/1> <write 0/1> [es_base_root]
With es_base_root (three-way mode): a verse takes the R2 text only when the
repo text still equals the original (base) text; otherwise the repo text stays.
"""
import sys, os, json, re, difflib
sys.path.insert(0, os.path.dirname(__file__))
from common import flatten, repo_chapters, r2_chapters, render_body, render_md

root, lang, r2path, cjk, write = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == '1', sys.argv[5] == '1'
base_root = sys.argv[6] if len(sys.argv) > 6 else None
PUNCT_START = re.compile(r'^[\s]*[?!.,;:”’»)\]、。，．！？：；」』）]')

def prefix_of(line):
    m = re.match(r'^(\s*>\s*)', line)
    return m.group(1) if m else ''

def apply_lines(lines, target):
    """Return new lines whose flatten() == target, keeping line breaks where possible."""
    content = [(i, ln) for i, ln in enumerate(lines)
               if not re.fullmatch(r'\s*>?\s*-{3,}\s*', ln) and re.sub(r'^\s*>\s*', '', ln).strip()]
    if not content:
        return [target]
    # flattened source with the offset where each content line starts
    flat, starts = '', []
    for n, (i, ln) in enumerate(content):
        s = re.sub(r'^\s*>\s*', '', ln).strip()
        if n:
            flat += '' if cjk else ' '
        starts.append(len(flat))
        flat += s
    flat = re.sub(r' +(?=[”’])', '', flat)  # same rule as flatten (offsets drift slightly; fine)
    sm = difflib.SequenceMatcher(None, flat, target, autojunk=False)
    ops = sm.get_opcodes()
    def mapped(o):
        for tag, i1, i2, j1, j2 in ops:
            if i1 <= o < i2 or (o == i2 == len(flat)):
                return j1 + (o - i1) if tag == 'equal' else j1
        return len(target)
    cuts = []
    for n in range(1, len(content)):
        p = mapped(starts[n])
        if cjk:
            if 0 < p < len(target) and not PUNCT_START.match(target[p:]) and target[p - 1] != ' ' and target[p] != ' ':
                cuts.append((p, n))
        else:
            # the break must sit on a space in the target
            for q in (p, p - 1, p + 1):
                if 0 < q < len(target) and target[q - 1] == ' ' and not PUNCT_START.match(target[q:]):
                    cuts.append((q, n)); break
    segs, last, idx = [], 0, [0]
    for p, n in cuts:
        if p > last:
            segs.append(target[last:p]); idx.append(n); last = p
    segs.append(target[last:])
    idx = idx[:len(segs)]
    out = []
    for s, n in zip(segs, idx):
        s = s.strip()
        if not s:
            continue
        out.append(prefix_of(content[n][1]) + s)
    # keep mid-verse '---' lines only if the target has nothing to say about them (R2 drops them)
    return out

def md_replace(md, head_rx, verse, old_lines, new_lines):
    lines = md.split('\n')
    hi = next((i for i, l in enumerate(lines) if re.fullmatch(head_rx.format(v=verse), l.strip())), None)
    if hi is None:
        raise ValueError(f'header for verse {verse} not found')
    nxt = next((i for i in range(hi + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
    olds = [re.sub(r'^\s*>\s*', '', l).strip() for l in old_lines if re.sub(r'^\s*>\s*', '', l).strip() and not re.fullmatch(r'-{3,}', re.sub(r'^\s*>\s*', '', l).strip())]
    body_idx = [i for i in range(hi + 1, nxt) if lines[i].strip() and not re.fullmatch(r'>?\s*-{3,}', lines[i].strip())]
    if not body_idx:
        raise ValueError(f'empty md body for verse {verse}')
    a, b = body_idx[0], body_idx[-1]
    lines[a:b + 1] = render_body(new_lines).split('\n')
    return '\n'.join(lines)

rc = repo_chapters(root, lang)
base = repo_chapters(base_root, lang) if base_root else None
r2doc, r2 = r2_chapters(r2path)
report = {'verses_changed': 0, 'chapters_changed': 0, 'renumbered': [], 'kept_repo': 0, 'files': []}
samples = []
for key in sorted(rc):
    jf, d = rc[key]
    rv = r2[key]
    vs = [v for v in d['verses'] if 'verse' in v]
    mf = jf.replace('/json/', '/md/')[:-5] + '.md'
    md = open(mf, encoding='utf-8').read() if os.path.exists(mf) else None
    changed = False
    if len(vs) == len(rv):
        bvs = [v for v in base[key][1]['verses'] if 'verse' in v] if base else None
        for n, (v, r) in enumerate(zip(vs, rv)):
            cur = flatten(v['text'], cjk)
            if cur == r:
                continue
            if base is not None and cur != flatten(bvs[n]['text'], cjk):
                report['kept_repo'] += 1
                continue
            new = apply_lines(v['text'], r)
            assert flatten(new, cjk) == r, (key, v['verse'], new, r)
            if md is not None:
                head_rx = r'## .*?' + str(d['chapter']) + r':{v}'
                md = md_replace(md, head_rx, v['verse'], v['text'], new)
            if len(samples) < 6:
                samples.append((key, v['verse'], v['text'], new))
            v['text'] = new
            changed = True
            report['verses_changed'] += 1
    else:
        # renumbered chapter: rebuild verse list from R2, reusing the most similar repo verse's layout
        bvs = [v for v in base[key][1]['verses'] if 'verse' in v] if base else None
        newvs = []
        for j, r in enumerate(rv):
            best, bs = None, 0
            for n, v in enumerate(vs):
                src = flatten(bvs[n]['text'], cjk) if base else flatten(v['text'], cjk)
                s = difflib.SequenceMatcher(None, src, r, autojunk=False).ratio()
                if s > bs:
                    best, bs = n, s
            if base is not None and bs == 1.0:
                # R2 kept this verse as in the original: keep the revised repo text
                newvs.append({'verse': j + 1, 'text': vs[best]['text']})
            else:
                newvs.append({'verse': j + 1, 'text': apply_lines(vs[best]['text'], r) if bs > 0.5 else [r]})
        # keep separators after the verse number they followed
        seps, lastv = {}, 0
        for v in d['verses']:
            if 'verse' in v:
                lastv = v['verse']
            else:
                seps.setdefault(lastv, []).append(v)
        out = []
        for v in newvs:
            out.append(v)
            out += seps.get(v['verse'], [])
        report['renumbered'].append((key, len(vs), len(rv)))
        d['verses'] = out
        if md is not None:
            md = render_md(md, d)
        changed = True
    if changed:
        report['chapters_changed'] += 1
        report['files'] += [jf, mf]
        if write:
            nl = '\n' if open(jf, encoding='utf-8').read().endswith('\n') else ''
            with open(jf, 'w', encoding='utf-8') as f:
                f.write(json.dumps(d, ensure_ascii=False, indent=4) + nl)
            if md is not None:
                with open(mf, 'w', encoding='utf-8') as f:
                    f.write(md)

print(lang, {k: v for k, v in report.items() if k != 'files'})
for s in samples[:4]:
    print('  ', s[0], s[1], '\n     old:', s[2], '\n     new:', s[3])
