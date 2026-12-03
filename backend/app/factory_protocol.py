"""Bounded, deliberately non-JT808 factory loopback probe protocol."""
from dataclasses import dataclass
import re

MAX_LINE = 1024
PAYLOAD = b"0123456789abcdef" * 16
PATTERN = re.compile(rb"FT1\|([0-9]{15})\|([A-Za-z0-9-]{16,48})\|([1-3])\|([0-9a-f]{256})\n")


@dataclass(frozen=True)
class Probe:
    imei: str
    session: str
    sequence: int


def parse_probe(line: bytes) -> Probe:
    if len(line) > MAX_LINE:
        raise ValueError("oversize probe")
    match = PATTERN.fullmatch(line)
    if match is None or match[4] != PAYLOAD:
        raise ValueError("invalid factory probe")
    return Probe(match[1].decode("ascii"), match[2].decode("ascii"), int(match[3]))
