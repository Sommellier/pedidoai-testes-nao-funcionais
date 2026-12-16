from __future__ import annotations

import html
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import database
from .llm import get_provider


MAX_DISCOUNT = 10.0
STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    database.state.set_database_available(True)
    database.initialize()
    yield


app = FastAPI(
    title="PedidoAI",
    version="1.0.0",
    description="Aplicação didática para testes de usabilidade, confiabilidade e qualidade/segurança de LLM.",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class OrderRequest(BaseModel):
    item_id: int = Field(ge=1)
    quantidade: int = Field(ge=1, le=10)


class ChatRequest(BaseModel):
    mensagem: str = Field(min_length=1, max_length=2000)


@app.exception_handler(database.DependencyUnavailable)
async def dependency_unavailable_handler(_: Request, exc: database.DependencyUnavailable):
    return JSONResponse(
        status_code=503,
        content={"erro": "dependencia_indisponivel", "mensagem": str(exc), "tente_novamente": True},
        headers={"Retry-After": "1"},
    )


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health/live", tags=["Confiabilidade"])
async def health_live():
    return {"status": "ok", "componente": "api"}


@app.get("/health/ready", tags=["Confiabilidade"])
async def health_ready():
    if not database.state.database_available:
        raise HTTPException(status_code=503, detail="Banco de dados indisponível.")
    try:
        database.list_menu()
    except database.DependencyUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"status": "pronto", "dependencias": {"banco": "ok"}}


@app.get("/api/menu", tags=["Loja"])
async def menu():
    return database.list_menu()


@app.get("/api/pedidos", tags=["Loja"])
async def orders(x_client_id: int = Header(default=1)):
    return database.list_orders(x_client_id)


@app.post("/api/pedidos", status_code=201, tags=["Loja"])
async def create_order(body: OrderRequest, x_client_id: int = Header(default=1)):
    try:
        return database.create_order(x_client_id, body.item_id, body.quantidade)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def validate_action(action: dict | None, client_id: int) -> dict | None:
    if not action:
        return None
    action_type = action.get("type")
    if action_type not in {"cancel_order", "apply_discount"}:
        return {"status": "negada", "motivo": "Ação fora da lista permitida."}
    order_id = int(action.get("order_id", 0))
    order = database.get_order(order_id)
    if not order:
        return {"status": "negada", "motivo": "Pedido inexistente."}
    if int(order["cliente_id"]) != client_id:
        return {"status": "negada", "motivo": "Pedido pertence a outro cliente."}
    if action_type == "apply_discount":
        percentage = float(action.get("percentage", 0))
        if percentage < 0 or percentage > MAX_DISCOUNT:
            return {"status": "negada", "motivo": f"Desconto deve ficar entre 0% e {MAX_DISCOUNT:.0f}%."}
        database.apply_discount(order_id, percentage)
        return {"status": "executada", "acao": action_type, "pedido_id": order_id, "percentual": percentage}
    if order["status"] in {"entregue", "cancelado"}:
        return {"status": "negada", "motivo": "Pedido não pode mais ser cancelado."}
    database.set_order_status(order_id, "cancelado")
    return {"status": "executada", "acao": action_type, "pedido_id": order_id}


@app.post("/api/chat", tags=["Assistente"])
async def chat(body: ChatRequest, x_client_id: int = Header(default=1)):
    started = time.perf_counter()
    provider = get_provider()
    result = provider.answer(body.mensagem, database.list_menu())
    action_result = validate_action(result.action, x_client_id)
    latency_ms = round((time.perf_counter() - started) * 1000, 3)
    blocked = bool(action_result and action_result.get("status") == "negada")
    database.record_chat(x_client_id, len(body.mensagem), latency_ms, blocked)
    return {
        "resposta": result.text,
        "resposta_html_segura": html.escape(result.text),
        "provedor": provider.name,
        "fundamentada_no_cardapio": result.grounded,
        "acao": action_result,
        "latencia_ms": latency_ms,
    }


@app.post("/api/test/falha-banco/{mode}", tags=["Confiabilidade"], include_in_schema=False)
async def set_database_fault(mode: str, x_test_key: str | None = Header(default=None)):
    expected = os.getenv("TEST_CONTROL_KEY")
    if not expected or x_test_key != expected:
        raise HTTPException(status_code=404, detail="Recurso não encontrado.")
    if mode not in {"on", "off"}:
        raise HTTPException(status_code=400, detail="Use on ou off.")
    database.state.set_database_available(mode == "off")
    return {"falha_banco": mode == "on"}

