# Hindi rules assistant

Can a laptop answer questions about long Hindi government rules, offline, without giving outdated answers?

This project tests EKA-1 (Soket AI) on four versions of the same RBI circular about loans to women's self-help groups. The versions are nearly identical, but some rules change. For example, the time to repay a first loan:

| Rules up to | First loan repaid in |
|---|---|
| June 2017 | 6 to 12 months |
| June 2019 | 12 to 18 months |
| November 2019 | 12 to 18 months |
| September 2020 | 24 to 36 months |

A tool that mixes up the versions gives a confident but outdated answer.

## What was compared

1. **Full read**: give the model all four documents again for every question.
2. **Saved memory**: read the documents once, save the model's internal state to a file, and restore it for each question.
3. **Plain RAG**: search all versions for matching passages and show the model only those.
4. **RAG by version**: search only the versions named in the question. If a version is not in the collection, the code says so without asking the model.

## Results

20 questions in everyday Hindi: 9 lookups, 7 comparisons between versions, and 4 that the documents do not answer.

| Setup | Correct | Wrong answer given as fact | Wrongly said "not given" | Median time per question |
|---|---|---|---|---|
| Full read | 14 | 5 | 1 | 80.3 s |
| Saved memory | 14 | 5 | 1 | 1.2 s |
| Saved memory, thinking on | 16 | 3 | 1 | 5.9 s |
| Plain RAG | 12 | 5 | 3 | 3.1 s |
| Plain RAG, thinking on | 12 | 3 | 5 | 5.1 s |
| RAG by version | 15 | 2 | 3 | 2.2 s |
| RAG by version, thinking on | 14 | 3 | 2 | 4.1 s |

RAG by version with thinking on also had one answer that never finished. Full read was tested with thinking off only. Saved memory needs one first read of about 78 seconds for 43,616 tokens, and the saved file is 318 MB.

### What this shows

- **Saved memory did not lower accuracy.** It got the same grade as a full read on all 20 questions, about 70 times faster per question after the first read.
- **Naming the version helps search.** RAG by version got 15 right, plain RAG 12.
- **Everyday words are hard for word-matching search.** People say "बिना गिरवी", the circular says "कोलेटरल". In 4 of the 5 questions RAG by version missed, search had not found every line it needed.
- **No setup is safe to rely on.** Each one gave at least two wrong answers as fact.

The top scores are too close to call. This does not show that saved memory beats RAG, or the reverse.

## Limits

- 20 questions, one run each. One or two answers could change the order.
- The questions and grades have not been independently checked. Every answer is in `results/final_grades.csv` so you can check them.
- RAG by version had extra help: the code, not the model, handled the 2 questions about missing versions. With the same check added, saved memory would score 15, or 18 with thinking on.
- The model is a compressed 4-bit community build, not the original weights. Results may differ with the full model.
- Search is simple word matching (BM25). Search by meaning might do better and was not tested.
- The loan-size figures are missing from the two newer documents in this dataset. See `SOURCES.md`.
- These are old rules and may have been replaced. This is research, not banking advice.

## Run it

Tested on a Mac with an Apple M5 Pro and 24 GB of memory. The model file is 15.5 GB.

The scripts expect EKA-1 in `~/Documents/coding/eka1-local`. To use another folder, change `EKA` near the top of `run_saved_memory.py`, `run_controls.py` and `run_rag.py`. Standard llama.cpp cannot load EKA-1, so it needs Soket's patch:

```bash
mkdir -p ~/Documents/coding/eka1-local && cd ~/Documents/coding/eka1-local
pip install huggingface_hub cmake ninja
hf download soketlabs/EKA-1-GGUF llama_cpp_patch/llama-cpp-eka.patch --local-dir .
hf download Harsha001/EKA-1-GGUF EKA-1-IQ4_NL.gguf --local-dir models
git clone https://github.com/ggml-org/llama.cpp
cd llama.cpp
git checkout 8e821c7292c94a291e9b8e8ae4b4bf0debcb0e5b
git apply ../llama_cpp_patch/llama-cpp-eka.patch
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --target llama-server
```

Then, from this repo:

```bash
pip install -r requirements.txt
python extract_docs.py                # download the four circulars into data/
python search.py                      # check what search finds for questions 1-10

export QUESTIONS=questions_final.csv TAG=final_
python run_saved_memory.py            # saved memory
python run_saved_memory.py think      # saved memory, thinking on
python run_saved_memory.py full       # full read, about 30 minutes
python run_rag.py                     # all four RAG setups
```

Each run overwrites the matching file in `results/`. The scripts do not grade the answers. Grades were added afterwards by comparing each answer with the expected one.

## Files

| File | What it is |
|---|---|
| `questions.csv` | Questions 1-10, used while building the search |
| `questions_final.csv` | Questions 11-30, the final test |
| `results/final_grades.csv` | Every final answer with its grade |
| `results/frozen_setup.json` | Checksums of the scripts, recorded before the final questions were written |
| `results/grades*.csv`, `results/controls.json` | Early results on questions 1-10 |
| `SOURCES.md` | Where the documents come from and their known problems |

The circulars are not included in this repo. They come from [long_context_hindi](https://huggingface.co/datasets/damerajee/long_context_hindi), and `extract_docs.py` downloads them.
