"""Actual matching application echo health check, not just TCP connect."""
import os
import socket
import uuid


def main():
    host = os.getenv("FACTORY_HEALTH_HOST", "127.0.0.1")
    port = int(os.getenv("FACTORY_TCP_PORT", "8687"))
    session = str(uuid.uuid4())
    with socket.create_connection((host, port), timeout=5) as sock:
        with sock.makefile("rb") as stream:
            for seq in range(1, 4):
                data = f"FT1|000000000000000|{session}|{seq}|{'0123456789abcdef' * 16}\n".encode()
                sock.sendall(data)
                if stream.readline(1025) != data:
                    raise RuntimeError("factory echo mismatch: wrong service or bad connection")
    print("Factory TCP echo: 3/3 OK")


if __name__ == "__main__":
    main()
