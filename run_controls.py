"""Controls for run_saved_memory.py: (a) load only the version(s) each question needs, (b) full re-read without saved memory."""
import csv, json, os, signal, subprocess, sys, time, urllib.request

EKA = os.path.expanduser("~/Documents/coding/eka1-local")
URL = "http://127.0.0.1:8099"
SLOTS = os.path.abspath("data/slots") + "/"
DOCS = [("nrlm_2017-06.txt", "जून 2017"), ("nrlm_2019-06.txt", "जून 2019"),
        ("nrlm_2019-11.txt", "नवंबर 2019"), ("nrlm_2020-09.txt", "सितंबर 2020")]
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
                                        "chat_template_kwargs": {"enable_thinking": False}})["prompt"]
    before, after = template.split("@@D@@")
    need = {"1": [3], "2": [0, 1], "3": [2, 3], "4": [0], "5": [2], "6": [1], "7": [0, 1], "8": [2, 3], "9": [3], "10": [1]}
    questions = {q["id"]: q for q in csv.DictReader(open("questions.csv", encoding="utf-8-sig"))}
    out = []

    def run(kind, qid, which):
        q = questions[qid]
        body = "".join(f"===== संस्करण: {DOCS[i][1]} =====\n{open('data/' + DOCS[i][0]).read().strip()}\n\n" for i in which)
        prompt = tokens(before + body) + tokens(f"{RULE}\n\nप्रश्न: {q['question']}{after}")
        post("/slots/0?action=erase", {})
        t = time.time()
        r = post("/completion", {"prompt": prompt, "n_predict": 250, "temperature": 0, "cache_prompt": False})
        row = {"check": kind, "id": qid, "expected": q["answer"], "got": r["content"].strip(),
               "seconds": round(time.time() - t, 1), "prompt_tokens": len(prompt), "reused": r["timings"].get("cache_n")}
        out.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)

    for qid in questions:
        run("relevant_only", qid, need[qid])
    for qid in ("1", "5"):
        run("all_four_full_read", qid, [0, 1, 2, 3])
    json.dump(out, open("results/controls.json", "w"), ensure_ascii=False, indent=2)
finally:
    if server.poll() is None:
        server.send_signal(signal.SIGTERM)
        server.wait(60)
