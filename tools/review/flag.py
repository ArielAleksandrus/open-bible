"""List suspicious verses of one language in a book range, with en-GB/pt-BR references.

Usage: python3 -I flag.py <repo_root> <lang> <first_book> <last_book> <catalog_json> <out_json>
"""
import sys, os, json, re, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import flatten, repo_chapters

root, lang, b1, b2, catp, outp = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
cjk = lang.split('-')[0] in ('ja', 'zh', 'ko')
cat = {tuple(x) for x in json.load(open(catp))}
L = repo_chapters(root, lang)
EN = repo_chapters(root, 'en-GB')
PT = repo_chapters(root, 'pt-BR')

def verses(ch):
    return {v['verse']: v['text'] for v in ch[1]['verses'] if 'verse' in v}

def scale(rc):
    t = [len(flatten(x, False)) for ch in rc.values() for x in verses(ch).values()]
    return sum(t) / len(t)
sL, sE, sP = scale(L), scale(EN), scale(PT)

PLACEHOLDER = re.compile(r'^\s*[\[\(]?\s*[\d۰-۹٠-٩]*\s*[\]\)]?\s*[.。．…\-–—]*\s*$')
ARTIFACT = re.compile(r'(markdown|chatgpt|openai|as an ai|would you like|shall i continue|due to (its|the) length|'
                      r'vuoi che|quer que eu|quieres que|voulez-vous que|möchten sie, dass|soll ich|wil je dat|vil du at|vill du att|haluatko|'
                      r'要我继续|続けますか|계속할까요|продолжить\?|\*\*|```)', re.I)
out = []
for key in sorted(L):
    if not (b1 <= key[0] <= b2):
        continue
    lv, ev, pv = verses(L[key]), verses(EN.get(key, (None, {'verses': []}))), verses(PT.get(key, (None, {'verses': []})))
    nums = sorted(set(lv) | set(ev))
    for n in nums:
        reasons = []
        lt = lv.get(n)
        if lt is None:
            reasons.append('missing in this language (en-GB has it)')
        elif n not in ev:
            reasons.append('extra verse (not in en-GB)')
        if lt is not None:
            f = flatten(lt, cjk)
            if PLACEHOLDER.match(f):
                reasons.append('placeholder/empty')
            if ARTIFACT.search('\n'.join(lt)):
                reasons.append('possible LLM artifact')
            if any(re.match(r'^\s*>?\s*[?!.,;:”’»)、。，！？]', x) for x in lt[1:]) or \
               any(re.search(r'[’\']$', a.strip()) and re.match(r'^\s*>?\s*\w', b) and not re.match(r'^\s*>?\s*[A-ZÀ-Ý]', b) for a, b in zip(lt, lt[1:])):
                reasons.append('line split mid-word or stray punctuation line')
            if any(re.fullmatch(r'\s*>?\s*-{3,}\s*', x) for x in lt):
                reasons.append("'---' line inside verse")
            if n in ev and n in pv:
                r1 = (len(f) / sL) / max(len(flatten(ev[n], False)) / sE, 1e-9)
                r2 = (len(f) / sL) / max(len(flatten(pv[n], False)) / sP, 1e-9)
                if (r1 < 0.45 and r2 < 0.45) or (r1 > 2.2 and r2 > 2.2):
                    reasons.append(f'length vs en/pt: {r1:.2f}/{r2:.2f} (truncated, merged or shifted?)')
        if (key[0], key[1], n) in cat:
            reasons.append('fixed in en/pt/ja/zh (check the same issue here)')
        if reasons:
            out.append({'book': key[0], 'chapter': key[1], 'verse': n, 'reasons': reasons,
                        'text': lt, 'en_GB': ev.get(n), 'pt_BR': pv.get(n)})
json.dump(out, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print(lang, b1, b2, 'flagged verses:', len(out), Counter(r.split(':')[0].split(' (')[0] for x in out for r in x['reasons']))
