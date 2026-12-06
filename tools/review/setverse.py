"""Set one verse's lines in both the JSON and md file of a chapter.

Usage:
  python3 -I setverse.py <repo_root> <lang> <book_no> <chapter> <verse> <lines_json>
  lines_json: a JSON array of lines, e.g. '["first line", ">  poetry line"]'
Prints the old and new lines.
"""
import sys, os, json, glob, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import render_body, uses_hard_breaks

root, lang, book, chap, verse, lines = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), json.loads(sys.argv[6])
assert isinstance(lines, list) and lines and all(isinstance(x, str) and x.strip() for x in lines)
jf = None
for f in glob.glob(f'{root}/lang/{lang}/*/json/*.json'):
    if int(re.match(r'(\d+)', f.split('/')[-3]).group(1)) == book and int(re.search(r'(\d+)\.json$', f).group(1)) == chap:
        jf = f
        break
assert jf, 'chapter not found'
raw = open(jf, encoding='utf-8').read()
d = json.loads(raw)
v = next(x for x in d['verses'] if x.get('verse') == verse)
old = v['text']
v['text'] = lines
with open(jf, 'w', encoding='utf-8') as f:
    f.write(json.dumps(d, ensure_ascii=False, indent=4) + ('\n' if raw.endswith('\n') else ''))
mf = jf.replace('/json/', '/md/')[:-5] + '.md'
if os.path.exists(mf):
    md = open(mf, encoding='utf-8').read().split('\n')
    # Headings may use Persian or Arabic-Indic digits (fa-IR, ar-EG): compare with ASCII digits.
    ascii_digits = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
    hi = next(i for i, l in enumerate(md) if re.fullmatch(rf'## .*?\b{chap}:{verse}\s*', l.translate(ascii_digits)))
    nxt = next((i for i in range(hi + 1, len(md)) if md[i].startswith('## ')), len(md))
    body = [i for i in range(hi + 1, nxt) if md[i].strip() and not re.fullmatch(r'>?\s*-{3,}', md[i].strip())]
    a, b = body[0], body[-1]
    md[a:b + 1] = render_body(lines, uses_hard_breaks(md)).split('\n')
    with open(mf, 'w', encoding='utf-8') as f:
        f.write('\n'.join(md))
print(json.dumps({'file': jf, 'old': old, 'new': lines}, ensure_ascii=False))
