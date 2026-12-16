from __future__ import annotations

from app import database


def test_health_checks_distinguem_vida_e_prontidao(client):
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").json()["status"] == "pronto"

    database.state.set_database_available(False)
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 503
    assert client.get("/api/menu").status_code == 503

    database.state.set_database_available(True)
    assert client.get("/health/ready").status_code == 200


def test_api_retorna_503_com_orientacao_de_retry(client):
    database.state.set_database_available(False)
    response = client.get("/api/menu")
    assert response.status_code == 503
    assert response.headers["retry-after"] == "1"
    assert response.json()["tente_novamente"] is True


def test_pedido_persiste_no_sqlite(client):
    created = client.post("/api/pedidos", json={"item_id": 2, "quantidade": 2})
    assert created.status_code == 201
    created_id = created.json()["id"]
    assert any(order["id"] == created_id for order in client.get("/api/pedidos").json())


def test_validacao_impede_estado_invalido(client):
    response = client.post("/api/pedidos", json={"item_id": 1, "quantidade": 0})
    assert response.status_code == 422


def test_item_inexistente_retorna_404_controlado(client):
    response = client.post("/api/pedidos", json={"item_id": 999, "quantidade": 1})
    assert response.status_code == 404
    assert response.json()["detail"] == "Item não encontrado."

