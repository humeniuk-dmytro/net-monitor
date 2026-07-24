async def test_create_host(client):
    r = await client.post("/api/hosts", json={"hostname": "8.8.8.8"})
    assert r.status_code == 201
    assert r.json()["hostname"] == "8.8.8.8"


async def test_create_duplicate_host(client):
    await client.post("/api/hosts", json={"hostname": "8.8.8.8"})
    r = await client.post("/api/hosts", json={"hostname": "8.8.8.8"})
    assert r.status_code == 409


async def test_create_host_empty_hostname(client):
    r = await client.post("/api/hosts", json={"hostname": ""})
    assert r.status_code == 422


async def test_create_host_hostname_too_long(client):
    r = await client.post("/api/hosts", json={"hostname": "a" * 256})
    assert r.status_code == 422


async def test_create_host_rejects_markup_in_hostname(client):
    r = await client.post("/api/hosts", json={"hostname": "<img src=x onerror=alert(1)>"})
    assert r.status_code == 422


async def test_create_host_rejects_invalid_ip(client):
    r = await client.post("/api/hosts", json={"hostname": "ok.example", "ip": "not an ip"})
    assert r.status_code == 422


async def test_list_hosts(client):
    await client.post("/api/hosts", json={"hostname": "1.1.1.1"})
    r = await client.get("/api/hosts")
    assert r.status_code == 200
    assert len(r.json()) >= 1


async def test_get_host(client):
    created = await client.post("/api/hosts", json={"hostname": "github.com"})
    r = await client.get(f"/api/hosts/{created.json()['id']}")
    assert r.status_code == 200


async def test_get_host_not_found(client):
    r = await client.get("/api/hosts/99999")
    assert r.status_code == 404


async def test_delete_host(client):
    created = await client.post("/api/hosts", json={"hostname": "delete.me"})
    hid = created.json()["id"]
    assert (await client.delete(f"/api/hosts/{hid}")).status_code == 204
    assert (await client.get(f"/api/hosts/{hid}")).status_code == 404


async def test_delete_host_not_found(client):
    r = await client.delete("/api/hosts/99999")
    assert r.status_code == 404


async def test_healthz(client):
    r = await client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


async def test_dashboard_served(client):
    r = await client.get("/")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert "Network Latency Monitor" in r.text
