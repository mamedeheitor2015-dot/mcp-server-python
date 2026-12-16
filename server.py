from pathlib import Path
from mcp.server.fastmcp import FastMCP
import os
import json
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parent

mcp = FastMCP("GitHub Codespaces MCP", host="0.0.0.0", port=int(os.environ.get("PORT", "10000")))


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
        CODESPACES_EXECUTOR_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {CODESPACES_EXECUTOR_TOKEN.strip()}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=150) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return "Erro HTTP: " + str(error.code)
    except Exception as error:
        return "Erro de comunicação: " + str(error)


GOOGLE_PLACES_API_KEY = os.environ.get("GOOGLE_PLACES_API_KEY", "").strip()
PLACES_URL = "https://places.googleapis.com/v1/places:searchText"
PLACES_FIELDS = ",".join([
    "places.id", "places.displayName", "places.formattedAddress",
    "places.nationalPhoneNumber", "places.websiteUri", "places.googleMapsUri",
    "places.businessStatus", "places.primaryTypeDisplayName",
    "places.rating", "places.userRatingCount",
])


@mcp.tool()
def buscar_lugares(consulta: str, quantidade: int = 10) -> str:
    """Busca empresas no Google Places (ex.: 'manutenção industrial Goiânia GO').
    Retorna nome, endereço, telefone, SITE cadastrado, link do Maps e status.
    Site vazio no Maps é indício, não prova de que a empresa não tem site."""
    if not GOOGLE_PLACES_API_KEY:
        return "Erro: GOOGLE_PLACES_API_KEY não configurada no servidor."
    if not consulta.strip():
        return "Erro: informe a consulta."
    quantidade = max(1, min(int(quantidade), 20))
    payload = json.dumps({
        "textQuery": consulta.strip(),
        "languageCode": "pt-BR",
        "regionCode": "BR",
        "pageSize": quantidade,
    }).encode("utf-8")
    request = urllib.request.Request(
        PLACES_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": GOOGLE_PLACES_API_KEY,
            "X-Goog-FieldMask": PLACES_FIELDS,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            dados = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        corpo = error.read().decode("utf-8", errors="replace")[:300]
        return f"Erro HTTP {error.code} da Places API: {corpo}"
    except Exception as error:
        return "Erro de comunicação: " + str(error)
    resultado = []
    for lugar in dados.get("places", []):
        resultado.append({
            "nome": (lugar.get("displayName") or {}).get("text"),
            "categoria": (lugar.get("primaryTypeDisplayName") or {}).get("text"),
            "endereco": lugar.get("formattedAddress"),
            "telefone": lugar.get("nationalPhoneNumber"),
            "site": lugar.get("websiteUri"),
            "maps": lugar.get("googleMapsUri"),
            "status": lugar.get("businessStatus"),
            "nota": lugar.get("rating"),
            "avaliacoes": lugar.get("userRatingCount"),
        })
    return json.dumps(resultado, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
