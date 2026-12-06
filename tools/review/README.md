# Review tools

Small Python scripts used to review and fix the translations in `lang/`. Run them with `python3 -I`, from the repo root (`.` below).

| Script | What it does |
|---|---|
| `flag.py . <lang> <first_book> <last_book> catalog.json out.json` | Lists suspicious verses of one language in a book range, with the corrected en-GB and pt-BR text of each one beside it. |
| `setverse.py . <lang> <book> <chapter> <verse> '<JSON array of lines>'` | Sets one verse in the chapter's JSON and its md file together. |
| `setchapter.py . <lang> <book> <chapter> '<JSON array of verses>'` | Rewrites a whole chapter, for renumbering. |
| `apply.py` | Applies a flattened text (the app's JSON on R2) to the repo, keeping the line layout. |
| `catalog.json` | The `[book, chapter, verse]` entries already fixed in en/pt/ja/zh/it: the same verses are worth checking in every other language. |

`flag.py` looks for these problems:
- placeholder verses such as `[14]`, `[4]` or a bare `.`;
- leftover translation-assistant messages;
- lines split in the middle of a word, or lines holding only a punctuation mark;
- verses much shorter or longer than the same verse in en-GB and pt-BR.

Three passages came out wrong in the source English, so every language translated from it inherited the errors:
- Jeremiah 47:2–7;
- Jeremiah 51, all of it;
- 1 Chronicles 11:21.

They need retranslating from the corrected en-GB, not just fixing. All three are in `catalog.json`.

Versification follows the app: 1 Samuel 20 has 43 verses, 1 Kings 22 has 54 and 2 Corinthians 13 has 13.
