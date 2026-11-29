# Story scripts

Plain text: each non-empty line is a scene (lines starting with # are ignored). Visuals are chosen automatically:
numbers in the line become a counting-number card, words found in the Arabic keyword table become a stock photo, the rest rotate through 3D and chart cards.

YAML for full control:
```yaml
voice: egypt-male        # egypt-male|egypt-female|saudi-*|uae-*|english-*
style: hormozi           # hormozi|mrbeast|behind|podcast|cinematic|motion3d|numbers
music: auto              # auto|none|hype|chill|cinematic|path
scenes:
  - say: "نص التعليق الصوتي"
    visual: "stock:coffee shop"     # or stock | numbers:30% | bars:20,40,80 | 3d:cube|torus|octa | list:a;b;c | logo | kinetic | image:path | video:path
    title: "عنوان اختياري على الكارت"
    hold: 0.5                       # seconds of silence after the line
```
Add `[stock: english words]` inside a line to force a stock query. Put your own keyword pairs in library/keywords.yaml (arabic: english). Drop your own images/videos into library/ and name them with the keywords (coffee-shop.jpg); local files win over web stock.

`--idea "..."` writes a draft script. Without an LLM it is a generic hook/problem/solution/CTA frame: write the real script yourself for good results, or set O1M_LLM_URL, O1M_LLM_KEY, O1M_LLM_MODEL (any OpenAI-compatible endpoint) to have one drafted.
