async def test_health_is_public(client):
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_protected_route_requires_bearer_token(client):
    response = await client.post("/analyze", json={"audio_url": "https://example.com/song.wav"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing bearer token"


async def test_wrong_bearer_token_is_rejected(client):
    response = await client.post(
        "/analyze",
        headers={"Authorization": "Bearer not-the-token"},
        json={"audio_url": "https://example.com/song.wav"},
    )

    assert response.status_code == 401


async def test_openapi_declares_bearer_security(client):
    schema = (await client.get("/openapi.json")).json()

    assert schema["paths"]["/analyze"]["post"]["security"]
    assert schema["components"]["securitySchemes"]
