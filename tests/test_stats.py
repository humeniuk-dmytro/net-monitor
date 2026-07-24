from datetime import datetime, timedelta, timezone

from net_monitor.models import LatencyRecord


async def create_host(client, hostname="stats.example.com"):
    r = await client.post("/api/hosts", json={"hostname": hostname})
    return r.json()["id"]


async def seed_records(db_session, host_id):
    now = datetime.now(timezone.utc)
    for ms in (10.0, 20.0, 30.0):
        db_session.add(
            LatencyRecord(
                host_id=host_id,
                latency_ms=ms,
                status="ok",
                timestamp=now - timedelta(minutes=5),
            )
        )
    db_session.add(
        LatencyRecord(
            host_id=host_id,
            latency_ms=None,
            status="timeout",
            timestamp=now - timedelta(minutes=5),
        )
    )
    db_session.add(
        LatencyRecord(
            host_id=host_id,
            latency_ms=500.0,
            status="ok",
            timestamp=now - timedelta(hours=2),
        )
    )
    await db_session.commit()


async def test_stats_empty(client):
    host_id = await create_host(client)
    r = await client.get(f"/api/hosts/{host_id}/stats")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 0
    assert body["avg_ms"] is None
    assert body["p95_ms"] is None


async def test_stats_last_hour(client, db_session):
    host_id = await create_host(client)
    await seed_records(db_session, host_id)
    r = await client.get(f"/api/hosts/{host_id}/stats?period=1h")
    body = r.json()
    assert body["count"] == 4  # 3 ok + 1 timeout, the 2h-old record excluded
    assert body["avg_ms"] == 20.0
    assert body["min_ms"] == 10.0
    assert body["max_ms"] == 30.0
    assert body["p95_ms"] == 30.0


async def test_stats_24h_includes_older_records(client, db_session):
    host_id = await create_host(client)
    await seed_records(db_session, host_id)
    r = await client.get(f"/api/hosts/{host_id}/stats?period=24h")
    body = r.json()
    assert body["count"] == 5
    assert body["max_ms"] == 500.0


async def test_stats_unknown_period_defaults_to_1h(client, db_session):
    host_id = await create_host(client)
    await seed_records(db_session, host_id)
    r = await client.get(f"/api/hosts/{host_id}/stats?period=nonsense")
    assert r.json()["count"] == 4


async def test_stats_host_not_found(client):
    r = await client.get("/api/hosts/99999/stats")
    assert r.status_code == 404


async def test_latency_history(client, db_session):
    host_id = await create_host(client)
    await seed_records(db_session, host_id)
    r = await client.get(f"/api/hosts/{host_id}/latency")
    assert r.status_code == 200
    records = r.json()
    assert len(records) == 5
    # chronological order, oldest first
    timestamps = [rec["timestamp"] for rec in records]
    assert timestamps == sorted(timestamps)


async def test_latency_history_limit(client, db_session):
    host_id = await create_host(client)
    await seed_records(db_session, host_id)
    r = await client.get(f"/api/hosts/{host_id}/latency?limit=2")
    assert len(r.json()) == 2


async def test_latency_history_host_not_found(client):
    r = await client.get("/api/hosts/99999/latency")
    assert r.status_code == 404
