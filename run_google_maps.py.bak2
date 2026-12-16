import csv, json, os, subprocess, sys, time
T0 = time.time()
CFG = {"keyword": "coffee shops in Austin TX", "city": "Austin, TX", "limit": 15}
if os.path.exists("run_config.json"):
    CFG.update(json.load(open("run_config.json", encoding="utf-8")))
def sh(a, t):
    try:
        p = subprocess.run(a, capture_output=True, text=True, timeout=max(t, 1))
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return 124, "[tempo esgotado]"
py = sys.executable
try:
    c, o = sh([py, "scripts/engine.py", "start"], 60)
    print(o.strip()[-500:])
    if c == 0:
        left = int(105 - (time.time() - T0))
        c, o = sh([py, "scripts/scrape.py", CFG["keyword"], "--city", CFG["city"], "--depth", "1",
                   "--max-time", str(max(left - 25, 10)), "--limit", str(CFG["limit"]),
                   "--no-deep-emails", "--out", "out.csv"], left - 10)
        print(o.strip()[-800:])
finally:
    sh([py, "scripts/engine.py", "stop"], 10)
if os.path.exists("out.csv"):
    rows = list(csv.DictReader(open("out.csv", encoding="utf-8-sig")))
    print(len(rows), "lugares")
    for r in rows[:30]:
        print(" | ".join((r.get(k) or "-") for k in ("title", "phone", "emails", "website", "review_rating"))[:170])
else:
    print("sem resultado")
    sys.exit(1)
