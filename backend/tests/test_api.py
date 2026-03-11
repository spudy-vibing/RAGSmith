"""Tests for API endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


async def _make_request(method: str, url: str, **kwargs):
    """Make an HTTP request with a fresh client to avoid asyncpg pool conflicts."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, url, **kwargs)


@pytest.mark.asyncio
async def test_get_strategies():
    """GET /api/strategies returns registered strategies."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/strategies")
    assert response.status_code == 200
    data = response.json()
    assert "strategies" in data
    assert "total" in data
    assert data["total"] >= 2

    names = {s["name"] for s in data["strategies"]}
    assert "naive" in names
    assert "hybrid" in names


@pytest.mark.asyncio
async def test_get_strategy_by_name():
    """GET /api/strategies/{name} returns strategy info."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/strategies/naive")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "naive"
    assert data["display_name"] == "Naive RAG"
    assert "parameters" in data


@pytest.mark.asyncio
async def test_get_strategy_not_found():
    """GET /api/strategies/{name} returns 404 for unknown strategy."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/strategies/nonexistent")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_strategy_config():
    """GET /api/strategies/{name}/config returns configuration."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/strategies/naive/config")
    assert response.status_code == 200
    data = response.json()
    assert data["strategy_name"] == "naive"
    assert "parameters" in data
    assert "top_k" in data["parameters"]


@pytest.mark.asyncio
async def test_update_strategy_config():
    """PUT /api/strategies/{name}/config updates configuration."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.put(
            "/api/strategies/naive/config",
            json={"strategy_name": "naive", "parameters": {"top_k": 10}},
        )
    assert response.status_code == 200
    data = response.json()
    assert data["parameters"]["top_k"] == 10


@pytest.mark.asyncio
async def test_single_test_validation():
    """POST /api/tests/single validates request body."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Empty query should fail
        response = await client.post(
            "/api/tests/single",
            json={"query": "", "strategies": ["naive"]},
        )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_single_test_empty_strategies():
    """POST /api/tests/single rejects empty strategies list."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/tests/single",
            json={"query": "test query", "strategies": []},
        )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_tests_list():
    """GET /api/tests returns paginated test list."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/tests")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert "pages" in data


@pytest.mark.asyncio
async def test_get_test_not_found():
    """GET /api/tests/{id} returns 404 for unknown test."""
    response = await _make_request("GET", "/api/tests/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_test_not_found():
    """DELETE /api/tests/{id} returns 404 for unknown test."""
    response = await _make_request("DELETE", "/api/tests/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_documents_list():
    """GET /api/documents returns document list."""
    response = await _make_request("GET", "/api/documents")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
