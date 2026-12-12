"""Download the four RBI DAY-NRLM master circulars (Hindi) into data/.

Source: huggingface.co/datasets/damerajee/long_context_hindi (filtered from
ai4bharat/sangraha). The text stays in data/, which git ignores.
"""
import json
import os

import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download

REPO = "damerajee/long_context_hindi"
# file name -> (shard, doc_id, instructions included up to, phrase that proves it)
DOCS = {
    "nrlm_2017-06.txt": (0, "bbd29c0a33785b3b836749d941d7988e1a960062", "2017-06-30", "30 जून 2017 तक"),
    "nrlm_2019-06.txt": (1, "bf319a392f58706a2ea5adf4a0cffad107073612", "2019-06-30", "30 जून 2019 तक"),
    "nrlm_2019-11.txt": (0, "cb0b89062559e64aa89c9484701943b0a481bb26", "2019-11-26", "26 नवंबर 2019 तक"),
    "nrlm_2020-09.txt": (0, "27e904bf8877a1312dcc10e4acef0e270686c1e2", "2020-09-18", "18 सितंबर 2020 तक"),
}

os.makedirs("data", exist_ok=True)
index = []
for name, (shard, doc_id, upto, phrase) in DOCS.items():
    path = hf_hub_download(REPO, f"data/train-{shard:05d}-of-00051.parquet", repo_type="dataset")
    table = pq.read_table(path, filters=[("doc_id", "=", doc_id)])
    assert table.num_rows == 1, (name, table.num_rows)
    text = table["text"][0].as_py()
    assert phrase in text[:2500], f"{name}: expected date not found"
    with open(f"data/{name}", "w", encoding="utf-8") as f:
        f.write(text)
    index.append({"file": name, "doc_id": doc_id, "instructions_up_to": upto, "chars": len(text)})
    print(name, len(text), "chars")
with open("data/index.json", "w") as f:
    json.dump(index, f, indent=2)
