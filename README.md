# PedidoAI

Aplicação acadêmica para executar e demonstrar testes não funcionais de **usabilidade**, **confiabilidade** e **qualidade/segurança de sistemas com LLM**. O projeto usa FastAPI, SQLite e uma interface web responsiva.

## O que foi implementado

- cardápio, criação e acompanhamento de pedidos;
- interface responsiva, navegação por teclado, rótulos e regiões de status;
- health checks separados em `/health/live` e `/health/ready`;
- resposta HTTP 503 com `Retry-After` durante falha controlada;
- persistência SQLite e validação de entrada;
- assistente com fonte limitada ao cardápio;
- validação de ações no servidor, limite de desconto e verificação de posse;
- tratamento da saída do assistente como texto;
- provedor determinístico `eco` para testes reproduzíveis;
- integração opcional com Ollama (`llama3.2:3b`).

## Requisitos

- Python 3.12 ou superior;
- Google Chrome apenas para gerar as capturas automatizadas;
- Ollama é opcional e não é necessário para os testes reproduzíveis.

## Instalação e execução

No PowerShell, dentro desta pasta:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LLM_PROVIDER = "eco"
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Abra `http://127.0.0.1:8765`. A documentação da API fica em `http://127.0.0.1:8765/docs`.

## Testes automatizados

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\run_evidence.py
```

O primeiro comando executa as asserções automatizadas. O segundo repete os cenários de LLM, mede a confiabilidade, calcula p95 e grava JSON, CSV e registro Markdown em `..\evidencias\resultados`.

## Modo Ollama opcional

Com Ollama ativo e o modelo instalado:

```powershell
$env:LLM_PROVIDER = "ollama"
$env:OLLAMA_MODEL = "llama3.2:3b"
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Os resultados entregues neste trabalho foram obtidos no modo `eco-deterministico`. **Nenhuma métrica foi atribuída ao Ollama**, porque essa execução não integrou um modelo real.

## Estrutura

- `app/`: API, banco, provedor de LLM e arquivos web;
- `tests/`: testes de confiabilidade, LLM e usabilidade;
- `scripts/run_evidence.py`: execução rastreável dos cenários;
- `scripts/capture_screenshots.py`: capturas desktop e mobile;
- `scripts/generate_charts.py`: gráficos a partir do JSON real;
- `data/`: banco local criado na primeira execução.

## Segurança do ambiente

O endpoint de injeção de falhas somente é habilitado quando `TEST_CONTROL_KEY` é definido e o mesmo valor é enviado no cabeçalho `X-Test-Key`. Os testes automatizados controlam o estado internamente, sem expor essa função no uso normal.

