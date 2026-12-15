import csv, json, os, subprocess, sys, time

T0 = time.time()
BUDGET = 108  # o executor corta em 120 s
CFG = {"keyword": "dentistas em Goiânia GO", "city": "Goiânia, GO", "limit": 15, "nome": ""}
if os.path.exists("run_config.json"):
    CFG.update(json.load(open("run_config.json", encoding="utf-8")))

ORDEM = [
    "title", "category", "categories", "address", "complete_address", "phone", "emails",
    "website", "instagram", "facebook", "linkedin", "tiktok", "youtube", "x",
    "review_rating", "review_count", "reviews_per_rating", "open_hours", "descriptions",
    "about", "user_reviews", "link", "latitude", "longitude", "plus_code", "timezone", "images",
]


def left():
    return int(BUDGET - (time.time() - T0))


def sh(a, t):
    try:
        p = subprocess.run(a, capture_output=True, text=True, timeout=max(t, 1))
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return 124, "[tempo esgotado]"


def cortar(v, n):
    v = " ".join((v or "").split())
    return v if len(v) <= n else v[:n] + "..."


def ler(path):
    csv.field_size_limit(10 ** 8)
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def mostrar_lista(rows):
    print(len(rows), "lugares")
    for i, r in enumerate(rows, 1):
        campos = ("title", "phone", "emails", "website", "review_rating", "address")
        print(i, "|", " | ".join(cortar(r.get(k), 70) or "-" for k in campos))


def mostrar_perfil(rows, nome):
    alvo = next((r for r in rows if nome.lower() in (r.get("title") or "").lower()), None)
    if alvo is None:
        print("Nao achei '" + nome + "' nesta busca. Resultados:")
        for r in rows:
            print("-", cortar(r.get("title"), 60))
        return
    print("PERFIL DA CLINICA (dados do Google Maps)")
    for k in ORDEM:
        v = cortar(alvo.get(k), 700)
        if v:
            print(f"{k}: {v}")
    if len(rows) > 1:
        print("outros resultados:", "; ".join(cortar(r.get("title"), 40) for r in rows if r is not alvo))


def main():
    py = sys.executable
    nome = (CFG.get("nome") or "").strip()
    try:
        c, o = sh([py, "scripts/engine.py", "start"], 60)
        print(o.strip()[-300:])
        if c == 0:
            base = [py, "scripts/scrape.py"]
            comum = ["--city", CFG["city"], "--depth", "1", "--lang", "pt", "--country", "br",
                     "--no-deep-emails", "--out", "out.csv"]
            if nome:
                args = base + [CFG["keyword"]] + comum + [
                    "--limit", "20", "--full",
                    "--max-time", str(max(left() - 30, 20))]
            else:
                args = base + [CFG["keyword"]] + comum + [
                    "--limit", str(CFG["limit"]),
                    "--max-time", str(max(left() - 30, 20))]
            c, o = sh(args, left() - 12)
            print(o.strip()[-300:])
    finally:
        sh([py, "scripts/engine.py", "stop"], 10)
    if os.path.exists("out.csv"):
        rows = ler("out.csv")
        if not rows:
            print("sem resultado")
            sys.exit(1)
        mostrar_perfil(rows, nome) if nome else mostrar_lista(rows)
    else:
        print("sem resultado")
        sys.exit(1)


if __name__ == "__main__":
    main()
