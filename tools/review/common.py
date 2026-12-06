import json, os, re, glob
CJK = re.compile(r'[　-鿿＀-￯]')
def flatten(lines, cjk):
    out = []
    for ln in lines:
        s = re.sub(r'^\s*>\s*', '', ln)
        if re.fullmatch(r'\s*-{3,}\s*', s): continue
        s = s.strip()
        if s: out.append(s)
    t = ('' if cjk else ' ').join(out)
    t = re.sub(r'[ \t]+', ' ', t).strip()
    return re.sub(r' +(?=[”’])', '', t)
def repo_chapters(root, lang):
    """{(book, chapter): (json_path, data)}"""
    res = {}
    for jf in glob.glob(f'{root}/lang/{lang}/*/json/*.json'):
        b = int(re.match(r'(\d+)', jf.split('/')[-3]).group(1))
        d = json.load(open(jf, encoding='utf-8'))
        res[(b, int(d['chapter']))] = (jf, d)
    return res
def r2_chapters(path):
    d = json.load(open(path, encoding='utf-8'))
    return d, {(bi+1, ci+1): ch for bi, bk in enumerate(d['books']) for ci, ch in enumerate(bk['chapters'])}

def uses_hard_breaks(md_lines):
    """True when the md file ends lines inside a verse with two spaces (markdown hard break)."""
    return any(l.endswith('  ') and l.strip() for l in md_lines)

def hard_breaks(body):
    """Add the two-space hard break to every body line that is followed by another non-empty line."""
    ls = body.split('\n')
    return '\n'.join(l.rstrip() + '  ' if i + 1 < len(ls) and l.strip() and ls[i + 1].strip() else l
                     for i, l in enumerate(ls))

def render_body(lines, breaks=False):
    out = []
    prev_q = None
    for ln in lines:
        q = ln.lstrip().startswith('>')
        if out and prev_q is not None and q != prev_q:
            out.append('')
        out.append(ln)
        prev_q = q
    body = '\n'.join(out)
    return hard_breaks(body) if breaks else body

def render_md(old_md, d):
    """Rebuild a chapter md from JSON, reusing the old file's title and verse-header pattern."""
    title = old_md.split('\n', 1)[0]
    m = re.search(r'^## (.*?)(\d+):(\d+)\s*$', old_md, re.M)
    head = m.group(1)
    breaks = uses_hard_breaks(old_md.split('\n'))
    parts = [title, '']
    for v in d['verses']:
        if 'verse' not in v:
            parts += ['\n'.join(v['text']), '']
            continue
        parts += [f"## {head}{d['chapter']}:{v['verse']}", '', render_body(v['text'], breaks), '']
    return '\n'.join(parts)
