"""Answer every question from searched passages only. Runs plain and by-version search, thinking off and on."""
import ast, csv, json, os, signal, subprocess, sys, time, urllib.request
from search import Search

EKA = os.path.expanduser("~/Documents/coding/eka1-local")
URL = "http://127.0.0.1:8099"
# same instruction as the saved-memory test
RULE = next(ast.literal_eval(n.value) for n in ast.parse(open("run_saved_memory.py", encoding="utf-8").read()).body
            if isinstance(n, ast.Assign) and n.targets[0].id == "RULE")


def post(path, body):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=900))


search = Search()
questions = list(csv.DictReader(open(os.environ.get("QUESTIONS", "questions.csv"), encoding="utf-8-sig")))
server = subprocess.Popen(
    [EKA + "/llama.cpp/build/bin/llama-server", "-m", EKA + "/models/EKA-1-IQ4_NL.gguf",
     "--override-kv", "eka.ssm.norm_epsilon=float:1e-5", "-ngl", "99", "-c", "16384", "-np", "1", "--jinja",
     "--host", "127.0.0.1", "--port", "8099"], stdout=open("data/rag_server.log", "w"), stderr=subprocess.STDOUT)
out = []
try:
    while True:
        if server.poll() is not None:
            sys.exit("server stopped, see data/rag_server.log")
        try:
            urllib.request.urlopen(URL + "/health", timeout=2)
            break
        except OSError:
            time.sleep(1)
    for think in (False, True):
        for kind in ("plain", "by_version"):
            for q in questions:
                t = time.time()
                passages, missing = (search.plain(q["question"]), []) if kind == "plain" else search.by_version(q["question"])
                row = {"search": kind, "think": think, "id": q["id"], "expected": q["answer"]}
                if missing:   # decided by the code, the model is not asked
                    row.update(got="यह संस्करण उपलब्ध नहीं है: " + ", ".join(missing), answered_by="code", prompt_tokens=0)
                else:
                    body = "".join(f"===== संस्करण: {p['version']} =====\n{p['text']}\n\n" for p in passages)
                    prompt = post("/apply-template", {"messages": [{"role": "user", "content": f"{body}{RULE}\n\nप्रश्न: {q['question']}"}],
                                                      "chat_template_kwargs": {"enable_thinking": think}})["prompt"]
                    r = post("/completion", {"prompt": prompt, "n_predict": 4000 if think else 250, "temperature": 0, "cache_prompt": False})
                    row.update(got=r["content"].strip(), answered_by="model", prompt_tokens=r["timings"]["prompt_n"], stopped=r.get("stop_type"))
                row["seconds"] = round(time.time() - t, 2)
                out.append(row)
                show = dict(row, got=row["got"].rpartition("</think>")[2].strip() if "</think>" in row["got"] else row["got"][-600:])
                print(json.dumps(show, ensure_ascii=False), flush=True)
    os.makedirs("results", exist_ok=True)
    json.dump(out, open(f"results/{os.environ.get('TAG', '')}rag.json", "w"), ensure_ascii=False, indent=2)
finally:
    if server.poll() is None:
        server.send_signal(signal.SIGTERM)
        server.wait(60)
