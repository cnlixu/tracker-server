"""Standalone factory echo service. No DB, phone binding or credentials."""
import asyncio
import logging
import os

from .factory_protocol import MAX_LINE, parse_probe

LOGGER = logging.getLogger("factory.tcp")


class FactoryServer:
    def __init__(self, timeout=10.0, max_clients=32):
        self.timeout = timeout
        self.max_clients = max_clients
        self.clients = 0

    async def handle(self, reader, writer):
        admitted = self.clients < self.max_clients
        if admitted:
            self.clients += 1
        try:
            if not admitted:
                return
            identity = None
            for expected in range(1, 4):
                line = await asyncio.wait_for(reader.readline(), self.timeout)
                if not line:
                    return
                probe = parse_probe(line)
                current = (probe.imei, probe.session)
                if probe.sequence != expected or (identity is not None and identity != current):
                    raise ValueError("identity or sequence mismatch")
                identity = current
                writer.write(line)
                await asyncio.wait_for(writer.drain(), self.timeout)
                LOGGER.info("echo imei=%s session=%s seq=%d bytes=%d", *current, expected, len(line))
        except (ValueError, asyncio.TimeoutError, ConnectionError, OSError) as exc:
            LOGGER.warning("probe rejected/connection ended: %s", type(exc).__name__)
        finally:
            writer.close()
            try:
                await asyncio.wait_for(writer.wait_closed(), 1)
            except (asyncio.TimeoutError, ConnectionError, OSError):
                pass
            if admitted:
                self.clients -= 1


async def run_server():
    host = os.getenv("FACTORY_TCP_HOST", "0.0.0.0")
    port = int(os.getenv("FACTORY_TCP_PORT", "8687"))
    timeout = float(os.getenv("FACTORY_TCP_TIMEOUT", "10"))
    max_clients = int(os.getenv("FACTORY_MAX_CLIENTS", "32"))
    if not host or not 1 <= port <= 65535 or not 1 <= timeout <= 60 or not 1 <= max_clients <= 500:
        raise ValueError("invalid FACTORY_TCP_* configuration")
    app = FactoryServer(timeout, max_clients)
    server = await asyncio.start_server(app.handle, host, port, limit=MAX_LINE)
    LOGGER.info("FACTORY ONLY listening %s:%s", host, port)
    async with server:
        await server.serve_forever()


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    try:
        asyncio.run(run_server())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
