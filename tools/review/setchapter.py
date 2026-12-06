"""Replace all verses of a chapter (for renumbering), in JSON and md.

Usage: python3 -I setchapter.py <repo_root> <lang> <book_no> <chapter> <verses_json>
  verses_json: JSON array, one entry per verse in order; each entry is an array of lines.
Section separators ({"text": ["---"]}) are kept after the verse number they followed.
"""
import sys, os, json, glob, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import render_md
root, lang, book, chap, vs = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), json.loads(sys.argv[5])
assert all(isinstance(v, list) and v and all(isinstance(x, str) and x.strip() for x in v) for v in vs)
jf = next(f for f in glob.glob(f'{root}/lang/{lang}/*/json/*.json')
          if int(re.match(r'(\d+)', f.split('/')[-3]).group(1)) == book and int(re.search(r'(\d+)\.json$', f).group(1)) == chap)
raw = open(jf, encoding='utf-8').read(); d = json.loads(raw)
seps, last = {}, 0
for v in d['verses']:
    if 'verse' in v: last = v['verse']
    else: seps.setdefault(last, []).append(v)
out = []
for i, lines in enumerate(vs, 1):
    out.append({'verse': i, 'text': lines}); out += seps.get(i, [])
d['verses'] = out
open(jf, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=4) + ('\n' if raw.endswith('\n') else ''))
mf = jf.replace('/json/', '/md/')[:-5] + '.md'
if os.path.exists(mf):
    old_md = open(mf, encoding='utf-8').read()
    new_md = render_md(old_md, d)
    open(mf, 'w', encoding='utf-8').write(new_md)
print(jf, len(vs), 'verses')
