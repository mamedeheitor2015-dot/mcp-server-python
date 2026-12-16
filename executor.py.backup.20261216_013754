import os
import re
import json
import shutil
import secrets
import subprocess
import tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

def _token():
    f = Path.home() / ".executor_token"
    if not f.is_file():
        f.write_text(secrets.token_urlsafe(32))
        f.chmod(0o600)
    return f.read_text().strip()


TOKEN = _token()
if len(TOKEN) < 20: raise SystemExit("Token ausente ou curto")
PORT = 8000
TIMEOUT = 120

print("\nTOKEN DO EXECUTOR:")
print("\nGuarde esse token em local seguro.\n")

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
            return self.send_json(404, {"erro": "Rota não encontrada"})

        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            return self.send_json(401, {"erro": "Token inválido"})

        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0 or size > 10000:
                return self.send_json(400, {"erro": "Tamanho inválido"})

            data = json.loads(self.rfile.read(size))
            url = data.get("url", "")

            if not re.fullmatch(
                r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
                url.rstrip("/")
            ):
                return self.send_json(400, {"erro": "URL pública do GitHub inválida"})

            url = url.rstrip("/")
            with tempfile.TemporaryDirectory() as temp:
                folder = Path(temp) / "projeto"

                clone = subprocess.run(
                    ["git", "clone", "--depth", "1", url, str(folder)],
                    capture_output=True, text=True, timeout=60
                )

                if clone.returncode != 0:
                    return self.send_json(400, {
                        "erro": "Falha ao clonar",
                        "detalhes": clone.stderr[-3000:]
                    })

                requirements = folder / "requirements.txt"
                if requirements.exists():
                    install = subprocess.run(
                        ["python", "-m", "pip", "install",
                         "--disable-pip-version-check",
                         "-r", str(requirements)],
                        cwd=folder, capture_output=True,
                        text=True, timeout=TIMEOUT
                    )
                    if install.returncode != 0:
                        return self.send_json(400, {
                            "erro": "Falha ao instalar dependências",
                            "detalhes": install.stderr[-3000:]
                        })

                candidates = [
                    "main.py", "app.py", "run.py", "bot.py"
                ]
                entry = next(
                    (folder / name for name in candidates
                     if (folder / name).is_file()),
                    None
                )

                aqui = Path(__file__).resolve().parent
                if (entry is None and (folder / "scripts" / "scrape.py").is_file()
                        and (aqui / "run_google_maps.py").is_file()):
                    entry = folder / "run.py"
                    shutil.copy(aqui / "run_google_maps.py", entry)
                    if (aqui / "run_config.json").is_file():
                        shutil.copy(aqui / "run_config.json", folder / "run_config.json")
                if entry is None:
                    return self.send_json(400, {
                        "erro": "Não encontrei main.py, app.py, run.py ou bot.py"
                    })

                env = {
                    "PATH": os.environ.get("PATH", ""),
                    "HOME": str(folder),
                    "PYTHONUNBUFFERED": "1"
                }

                result = subprocess.run(
                    ["python", str(entry)],
                    cwd=folder,
                    capture_output=True,
                    text=True,
                    timeout=TIMEOUT,
                    env=env
                )

                return self.send_json(200, {
                    "status": "concluido",
                    "arquivo": entry.name,
                    "codigo_saida": result.returncode,
                    "saida": result.stdout[-6000:],
                    "erros": result.stderr[-6000:]
                })

        except subprocess.TimeoutExpired:
            return self.send_json(408, {"erro": "Tempo limite de execução excedido"})
        except Exception as exc:
            return self.send_json(500, {"erro": str(exc)})

    def log_message(self, *args):
        pass

print(f"Executor iniciado na porta {PORT}")
HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
