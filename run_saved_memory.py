"""Load all four circulars into EKA-1 once, save its memory, then ask every question from that saved state.

Usage: python run_saved_memory.py [think] [full]
"""
import csv, json, os, signal, subprocess, sys, time, urllib.request

EKA = os.path.expanduser("~/Documents/coding/eka1-local")
URL = "http://127.0.0.1:8099"
SLOTS = os.path.abspath("data/slots") + "/"
DOCS = [("nrlm_2017-06.txt", "जून 2017"), ("nrlm_2019-06.txt", "जून 2019"),
        ("nrlm_2019-11.txt", "नवंबर 2019"), ("nrlm_2020-09.txt", "सितंबर 2020")]
THINK = "think" in sys.argv[1:]
FULL = "full" in sys.argv[1:]   # re-read everything for each question instead of restoring
QUESTIONS = os.environ.get("QUESTIONS", "questions.csv")
TAG = os.environ.get("TAG", "")
MAX_NEW = 4000 if THINK else 250
RULE = ("ऊपर दिए गए दस्तावेज़ों के आधार पर ही उत्तर दीजिए। प्रश्न में बताए गए संस्करण का ध्यान रखिए। "
        "यदि उत्तर दस्तावेज़ों में नहीं है, तो लिखिए: दस्तावेज़ों में नहीं दिया गया है। उत्तर संक्षेप में दीजिए।")


def post(path, body):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=900))


def tokens(text):
    return post("/tokenize", {"content": text, "parse_special": True, "add_special": False})["tokens"]


os.makedirs(SLOTS, exist_ok=True)
os.makedirs("results", exist_ok=True)
server = subprocess.Popen(
    [EKA + "/llama.cpp/build/bin/llama-server", "-m", EKA + "/models/EKA-1-IQ4_NL.gguf",
     "--override-kv", "eka.ssm.norm_epsilon=float:1e-5", "-ngl", "99", "-c", "49152", "-np", "1", "--jinja",
     "--host", "127.0.0.1", "--port", "8099", "--slot-save-path", SLOTS],
    stdout=open(SLOTS + "server.log", "w"), stderr=subprocess.STDOUT)
try:
    while True:
        if server.poll() is not None:
            sys.exit("server stopped, see data/slots/server.log")
        try:
            urllib.request.urlopen(URL + "/health", timeout=2)
            break
        except OSError:
            time.sleep(1)
    template = post("/apply-template", {"messages": [{"role": "user", "content": "@@D@@"}],
                                        "chat_template_kwargs": {"enable_thinking": THINK}})["prompt"]
    before, after = template.split("@@D@@")
    print("template:", repr(before[-200:]), "|", repr(after), flush=True)
    body = "".join(f"===== संस्करण: {label} =====\n{open('data/' + name).read().strip()}\n\n" for name, label in DOCS)
    doc = tokens(before + body)
    t = time.time()
    post("/completion", {"prompt": doc, "n_predict": 0, "temperature": 0, "cache_prompt": True})
    read_s = time.time() - t
    post("/slots/0?action=save", {"filename": "all.bin"})
    size = os.path.getsize(SLOTS + "all.bin") / 1e6
    print(f"read {len(doc)} tokens in {read_s:.1f}s, saved {size:.0f} MB", flush=True)
    out = []
    for q in csv.DictReader(open(QUESTIONS, encoding="utf-8-sig")):
        if FULL:
            post("/slots/0?action=erase", {})
        else:
            post("/slots/0?action=restore", {"filename": "all.bin"})
        t = time.time()
        r = post("/completion", {"prompt": doc + tokens(f"{RULE}\n\nप्रश्न: {q['question']}{after}"),
                                 "n_predict": MAX_NEW, "temperature": 0, "cache_prompt": not FULL})
        row = {"id": q["id"], "type": q["type"], "expected": q["answer"], "got": r["content"].strip(),
               "seconds": round(time.time() - t, 2), "reused": r["timings"].get("cache_n"),
               "newly_read": r["timings"]["prompt_n"], "stopped": r.get("stop_type"), "new_tokens": r["timings"]["predicted_n"]}
        out.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    json.dump({"doc_tokens": len(doc), "read_seconds": round(read_s, 1), "saved_mb": round(size), "answers": out},
              open(f"results/{TAG}{'full_read' if FULL else 'saved_memory'}{'_think' if THINK else ''}.json", "w"), ensure_ascii=False, indent=2)
finally:
    if server.poll() is None:
        server.send_signal(signal.SIGTERM)
        server.wait(60)
