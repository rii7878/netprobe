"""Simple DNS helpers built on the standard library."""
import socket
from typing import Dict, List


def lookup(name: str) -> Dict[str, List[str]]:
    """Forward lookup returning IPv4 and IPv6 addresses."""
    out: Dict[str, List[str]] = {"A": [], "AAAA": []}
    for family, key in ((socket.AF_INET, "A"), (socket.AF_INET6, "AAAA")):
        try:
            infos = socket.getaddrinfo(name, None, family, socket.SOCK_STREAM)
            out[key] = sorted({i[4][0] for i in infos})
        except socket.gaierror:
            pass
    return out


def reverse(ip: str) -> str:
    try:
        return socket.gethostbyaddr(ip)[0]
    except OSError:
        return "no PTR record"
