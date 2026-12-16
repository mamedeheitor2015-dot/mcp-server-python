
import os, re, json, secrets, subprocess, tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

def get_token():
    f = Path.home() / ".executor_token"
    if not f.exists():
        f.write_text(secrets.token_urlsafe(32))
        f.chmod(0o600)
    return f.read_text().strip()

TOKEN = get_token()
PORT = 8000
TIMEOUT = 120

def detect(project):
    if (project/"requirements.txt").exists() or any(
        (project/x).exists() for x in ["main.py","app.py","run.py","bot.py"]
    ):
        entry = next((x for x in ["main.py","app.py","run.py","bot.py"]
                      if (project/x).exists()), None)
        if entry:
            return "python:3.12-slim", "python -m pip install -r requirements.txt 2>/dev/null; python " + entry

    if (project/"package.json").exists():
        data = json.loads((project/"package.json").read_text())
        script = data.get("scripts", {})
        cmd = "npm install && "
        cmd += "npm start" if "start" in script else (
            "node index.js" if (project/"index.js").exists() else "node main.js"
        )
        return "node:22-bookworm-slim", cmd

    if (project/"go.mod").exists():
        return "golang:1.23", "go run ."

    if (project/"pom.xml").exists():
        return "maven:3.9-eclipse-temurin-21", "mvn -B package"

    if (project/"composer.json").exists():
        return "composer:2", "composer install --no-interaction && php index.php"

    if (project/"Gemfile").exists():
        return "ruby:3.3", "bundle install && bundle exec ruby main.rb"

    if (project/"Cargo.toml").exists():
        return "rust:1.83", "cargo run --release"

    if (project/"Makefile").exists():
        return "gcc:14", "make"

    if any(project.glob("*.c")):
        return "gcc:14", "gcc *.c -o /tmp/program && /tmp/program"

    if any(project.glob("*.cpp")):
        return "gcc:14", "g++ -std=c++17 *.cpp -o /tmp/program && /tmp/program"

    return None, None

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/execute":
            return self.send_json(404, {"erro":"Rota não encontrada"})
        if self.headers.get("Authorization") != "Bearer " + TOKEN:
            return self.send_json(401, {"erro":"Token inválido"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0 or size > 10000:
                return self.send_json(400, {"erro":"Tamanho inválido"})
            data = json.loads(self.rfile.read(size))
            url = data.get("url", "")
            if not re.fullmatch(
                r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?", url
            ):
                return self.send_json(400, {"erro":"URL GitHub inválida"})

            with tempfile.TemporaryDirectory() as temp:
                folder = Path(temp)/"projeto"
                clone = subprocess.run(
                    ["git","clone","--depth","1",url.rstrip("/"),str(folder)],
                    capture_output=True,text=True,timeout=60
                )
                if clone.returncode:
                    return self.send_json(400, {
                        "erro":"Falha ao clonar","detalhes":clone.stderr[-2500:]
                    })

                image, command = detect(folder)
                if not image:
                    return self.send_json(400, {
                        "erro":"Linguagem ou ponto de entrada não reconhecido."
                    })

                run = subprocess.run([
                    "docker","run","--rm",
                    "--network","bridge",
                    "--memory","2g","--cpus","1",
                    "--pids-limit","256",
                    "--cap-drop","ALL",
                    "--security-opt","no-new-privileges",
                    "-v",str(folder)+":/workspace:rw",
                    "-w","/workspace",
                    image,"sh","-lc",command
                ],capture_output=True,text=True,timeout=TIMEOUT)

                return self.send_json(200,{
                    "status":"concluido" if run.returncode == 0 else "erro",
                    "imagem":image,
                    "codigo_saida":run.returncode,
                    "saida":run.stdout[-6000:],
                    "erros":run.stderr[-6000:]
                })
        except subprocess.TimeoutExpired:
            self.send_json(408,{"erro":"Tempo limite excedido"})
        except Exception as e:
            self.send_json(500,{"erro":str(e)})

    def log_message(self,*args):
        pass

print("Executor multilinguagem iniciado na porta",PORT)
HTTPServer(("0.0.0.0",PORT),Handler).serve_forever()
