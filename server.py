from pathlib import Path
from mcp.server.fastmcp import FastMCP
import os
import json
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parent

mcp = FastMCP("GitHub Codespaces MCP")


@mcp.tool()
def ping() -> str:
    """Verifica se o servidor MCP está funcionando."""
    return "Servidor MCP conectado e funcionando!"

@mcp.tool()
def list_files(path: str = ".") -> list[str]:
    """Lista arquivos do repositório."""
    target = (ROOT / path).resolve()

    if not target.is_relative_to(ROOT):
        raise ValueError("Caminho não permitido.")

    ignored = {".git", ".venv", "__pycache__"}
    results = []

    for item in target.rglob("*"):
        if any(part in ignored for part in item.parts):
            continue
        if item.is_file():
            results.append(str(item.relative_to(ROOT)))

        if len(results) >= 200:
            break

    return results

@mcp.tool()
def read_file(path: str) -> str:
    """Lê um arquivo de texto do repositório."""
    target = (ROOT / path).resolve()

    if not target.is_relative_to(ROOT):
        raise ValueError("Caminho não permitido.")

    if not target.is_file():
        raise FileNotFoundError("Arquivo não encontrado.")

    if target.name.lower() in {
        ".env", "secrets.json", "credentials.json"
    }:
                raise ValueError("Arquivo protegido.")
        

    if target.stat().st_size > 150000:
        raise ValueError("Arquivo muito grande.")

    return target.read_text(encoding="utf-8")

CODESPACES_EXECUTOR_URL = os.environ.get(
"CODESPACES_EXECUTOR_URL", ""
    ).rstrip("/")

CODESPACES_EXECUTOR_TOKEN = os.environ.get(
        "CODESPACES_EXECUTOR_TOKEN", ""
        )
)                                                                                                                                                                        if __name__ == "__main__":
@mcp.tool()
def executar_no_codespaces(url: str) -> str:
    """Envia um repositório GitHub ao executor Python no Codespaces."""
    
        if not CODESPACES_EXECUTOR_URL:
                return "Erro: URL do executor não configurada."
                
                    if not CODESPACES_EXECUTOR_TOKEN:
                            return "Erro: token do executor não configurado."
                            
                                if not url.startswith("https://github.com/"):
                                        return "Erro: informe uma URL HTTPS do GitHub."
                                        
                                            payload = json.dumps({"url": url}).encode("utf-8")
                                            
                                                request = urllib.request.Request(
                                                        CODESPACES_EXECUTOR_URL + "/execute",
                                                                data=payload,
                                                                        headers={
                                                                                    "Content-Type": "application/json",
                                                                                                "Authorization": "Bearer " + CODESPACES_EXECUTOR_TOKEN
                                                                                                        },
                                                                                                                method="POST"
                                                                                                                    )
                                                                                                                    
                                                                                                                        try:
                                                                                                                                with urllib.request.urlopen(request, timeout=150) as response:
                                                                                                                                            return response.read().decode("utf-8")
                                                                                                                                            
                                                                                                                                                except urllib.error.HTTPError as error:
                                                                                                                                                        return "Erro HTTP: " + str(error.code)
                                                                                                                                                        
                                                                                                                                                            except Exception as error:
                                                                                                                                                                    return "Erro de comunicação: " + str(error)
                                                                                                                                                                                                                                                                                                                                                    mcp.run(transport="streamable-http")
                                                                                                                                                                if __name__ == "__main__":
                                                                                                                                                                        mcp.run(transport="streamable-http")                    