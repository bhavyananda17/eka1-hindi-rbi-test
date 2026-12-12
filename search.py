"""Split the circulars into passages and search them with BM25, optionally only in the versions a question names."""
import csv, math, re
from collections import Counter

DOCS = {"जून 2017": "nrlm_2017-06.txt", "जून 2019": "nrlm_2019-06.txt",
        "नवंबर 2019": "nrlm_2019-11.txt", "सितंबर 2020": "nrlm_2020-09.txt"}
MONTHS = "जनवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्टूबर|नवंबर|दिसंबर"
ENDINGS = ("ियों", "ाओं", "ियां", "ों", "ें", "ीं", "ी", "े", "ा", "ो", "ि")
PASSAGE_CHARS = 900
PER_VERSION = 4   # passages per named version
PLAIN_TOTAL = 8   # passages when searching everything


def words(text):
    out = []
    for w in re.findall(r"[ऀ-ॣ०-ॿ]+|[A-Za-z]+|\d+", text):
        for e in ENDINGS:
            if w.endswith(e) and len(w) - len(e) >= 2:
                w = w[:-len(e)]
                break
        out.append(w.lower())
    return out


def load_passages():
    passages = []
    for version, name in DOCS.items():
        lines = [(i, l.strip()) for i, l in enumerate(open("data/" + name, encoding="utf-8").read().splitlines(), 1) if l.strip()]
        block = []
        for item in lines:
            block.append(item)
            if sum(len(l) for _, l in block) >= PASSAGE_CHARS:
                passages.append((version, block))
                block = [item] if len(item[1]) < 300 else []   # repeat a short last line in the next passage
        if block:
            passages.append((version, block))
    return [{"version": v, "lines": [i for i, _ in b], "text": "\n".join(l for _, l in b)} for v, b in passages]


class Search:
    def __init__(self):
        self.passages = load_passages()
        self.counts = [Counter(words(p["text"])) for p in self.passages]
        self.avg = sum(sum(c.values()) for c in self.counts) / len(self.counts)
        seen = Counter(w for c in self.counts for w in c)
        n = len(self.counts)
        self.idf = {w: math.log(1 + (n - d + .5) / (d + .5)) for w, d in seen.items()}

    def top(self, query, k, version=None):
        q, scored = set(words(query)), []
        for p, c in zip(self.passages, self.counts):
            if version and p["version"] != version:
                continue
            size = 1.5 * (.25 + .75 * sum(c.values()) / self.avg)
            scored.append((sum(self.idf[w] * c[w] * 2.5 / (c[w] + size) for w in q if w in c), p))
        return [p for _, p in sorted(scored, key=lambda x: -x[0])[:k]]

    def plain(self, question):
        return self.top(question, PLAIN_TOTAL)

    def by_version(self, question):
        """Return (passages, versions the question names that we do not have)."""
        named = list(dict.fromkeys(re.findall(rf"(?:{MONTHS}) 20\d\d", question)))
        missing = [v for v in named if v not in DOCS]
        query = re.sub(rf"(?:{MONTHS}) 20\d\d", " ", question)
        return [p for v in named if v in DOCS for p in self.top(query, PER_VERSION, v)], missing


if __name__ == "__main__":   # did search find the lines that hold the answer?
    s = Search()
    print(len(s.passages), "passages")
    by_file = {f: v for v, f in DOCS.items()}
    for q in csv.DictReader(open("questions.csv", encoding="utf-8-sig")):
        need = [(by_file[x.split(":")[0]], int(x.split(":")[1])) for x in q["source"].split("; ") if x]
        found = lambda ps: sum(any(p["version"] == v and i in p["lines"] for p in ps) for v, i in need)
        f, missing = s.by_version(q["question"])
        print(q["id"], f"answer lines found: plain {found(s.plain(q['question']))}/{len(need)}, by version {found(f)}/{len(need)}",
              "missing version " + str(missing) if missing else "")
