import asyncio
import socket

from net_monitor import pinger

PING_OK = b"""PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.
64 bytes from 8.8.8.8: icmp_seq=1 ttl=118 time=12.3 ms

--- 8.8.8.8 ping statistics ---
1 packets transmitted, 1 received, 0% packet loss, time 0ms
rtt min/avg/max/mdev = 12.300/12.300/12.300/0.000 ms
"""

PING_LOST = b"""PING 192.0.2.1 (192.0.2.1) 56(84) bytes of data.

--- 192.0.2.1 ping statistics ---
1 packets transmitted, 0 received, 100% packet loss, time 0ms
"""


class FakeProc:
    def __init__(self, stdout: bytes, returncode: int):
        self._stdout = stdout
        self.returncode = returncode

    async def communicate(self):
        return self._stdout, b""


def patch_ping(monkeypatch, proc_factory):
    monkeypatch.setattr(pinger.socket, "gethostbyname", lambda hostname: "8.8.8.8")

    async def fake_exec(*args, **kwargs):
        return proc_factory()

    monkeypatch.setattr(pinger.asyncio, "create_subprocess_exec", fake_exec)


async def test_ping_ok(monkeypatch):
    patch_ping(monkeypatch, lambda: FakeProc(PING_OK, 0))
    assert await pinger.ping_host("dns.google") == (12.3, "ok")


async def test_ping_packet_loss(monkeypatch):
    patch_ping(monkeypatch, lambda: FakeProc(PING_LOST, 1))
    assert await pinger.ping_host("192.0.2.1") == (None, "timeout")


async def test_ping_unresolvable_hostname(monkeypatch):
    def raise_gaierror(hostname):
        raise socket.gaierror

    monkeypatch.setattr(pinger.socket, "gethostbyname", raise_gaierror)
    assert await pinger.ping_host("definitely-not-a-real-host.invalid") == (None, "error")


async def test_ping_timeout(monkeypatch):
    class HangingProc:
        returncode = None

        async def communicate(self):
            raise asyncio.TimeoutError

    patch_ping(monkeypatch, HangingProc)
    assert await pinger.ping_host("8.8.8.8") == (None, "timeout")


async def test_ping_binary_missing(monkeypatch):
    monkeypatch.setattr(pinger.socket, "gethostbyname", lambda hostname: "8.8.8.8")

    async def fake_exec(*args, **kwargs):
        raise FileNotFoundError("ping not found")

    monkeypatch.setattr(pinger.asyncio, "create_subprocess_exec", fake_exec)
    assert await pinger.ping_host("8.8.8.8") == (None, "error")
