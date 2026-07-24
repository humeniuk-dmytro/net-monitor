import asyncio

from sqlalchemy import select

from net_monitor import scheduler
from net_monitor.main import app
from net_monitor.models import Host, LatencyRecord


async def test_lifespan_starts_and_stops_scheduler():
    async with app.router.lifespan_context(app):
        assert scheduler.scheduler.running
    await asyncio.sleep(0)  # AsyncIOScheduler.shutdown() runs on the next loop iteration
    assert not scheduler.scheduler.running


async def test_ping_all_hosts_records_latency(monkeypatch, db_sessionmaker):
    async with db_sessionmaker() as db:
        db.add(Host(hostname="example.com"))
        db.add(Host(hostname="static.example.com", ip="192.0.2.10"))
        db.add(Host(hostname="paused.example.com", is_active=False))
        await db.commit()

    pinged = []

    async def fake_ping(target):
        pinged.append(target)
        return 42.0, "ok"

    monkeypatch.setattr(scheduler, "ping_host", fake_ping)
    monkeypatch.setattr(scheduler, "AsyncSessionLocal", db_sessionmaker)

    await scheduler.ping_all_hosts()

    # inactive host skipped; explicit IP wins over hostname
    assert sorted(pinged) == ["192.0.2.10", "example.com"]

    async with db_sessionmaker() as db:
        records = (await db.execute(select(LatencyRecord))).scalars().all()
    assert len(records) == 2
    assert all(r.latency_ms == 42.0 and r.status == "ok" for r in records)
