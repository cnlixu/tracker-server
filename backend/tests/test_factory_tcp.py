"""Factory framing and real loopback TCP tests; no DB required."""
import asyncio
import unittest

from backend.app.factory_protocol import parse_probe
from backend.app.factory_tcp_server import FactoryServer


def probe(seq=1, session="01234567-89ab-cdef-0123-456789abcdef"):
    return f"FT1|862288087606784|{session}|{seq}|{'0123456789abcdef' * 16}\n".encode()


class ProtocolTests(unittest.TestCase):
    def test_valid(self):
        p = parse_probe(probe())
        self.assertEqual(p.imei, "862288087606784")
        self.assertEqual(p.sequence, 1)

    def test_reject(self):
        for data in (b"", probe()[:-1], b"7e0100\n", probe().replace(b"FT1", b"FT2"),
                     probe().replace(b"862288087606784", b"1"), probe(4),
                     probe(session="bad"), probe().replace(b"0123456789abcdef" * 16, b"x" * 256),
                     probe() + probe(), b"x" * 1025 + b"\n"):
            with self.subTest(data=data[:40]), self.assertRaises(ValueError):
                parse_probe(data)


class ServerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.app = FactoryServer(timeout=0.2, max_clients=4)
        self.server = await asyncio.start_server(self.app.handle, "127.0.0.1", 0, limit=1024)
        self.port = self.server.sockets[0].getsockname()[1]

    async def asyncTearDown(self):
        self.server.close()
        await self.server.wait_closed()
        await asyncio.sleep(0.25)

    async def connect(self):
        return await asyncio.open_connection("127.0.0.1", self.port)

    async def test_split_and_coalesced(self):
        r, w = await self.connect()
        w.write(probe()[:10]); await w.drain()
        w.write(probe()[10:] + probe(2) + probe(3)); await w.drain()
        self.assertEqual(await r.readexactly(len(probe()) * 3), probe() + probe(2) + probe(3))
        self.assertEqual(await r.read(), b"")
        w.close(); await w.wait_closed()

    async def test_wrong_identity_sequence_or_payload_closes(self):
        for bad in (probe(3), probe(2, "ffffffff-89ab-cdef-0123-456789abcdef"), b"x\n"):
            r, w = await self.connect()
            w.write(probe()); await w.drain(); self.assertEqual(await r.readline(), probe())
            w.write(bad); await w.drain(); self.assertEqual(await r.read(), b"")
            w.close(); await w.wait_closed()

    async def test_timeout_and_oversize(self):
        for bad in (b"", b"x" * 2048):
            r, w = await self.connect()
            w.write(bad); await w.drain(); self.assertEqual(await r.read(), b"")
            w.close(); await w.wait_closed()

    async def test_client_limit(self):
        self.app.max_clients = 1
        r1, w1 = await self.connect()
        r2, w2 = await self.connect()
        self.assertEqual(await r2.read(), b"")
        w1.close(); w2.close(); await w1.wait_closed(); await w2.wait_closed()


if __name__ == "__main__":
    unittest.main()
