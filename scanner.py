"""Multithreaded TCP port scanner with banner grabbing."""
from __future__ import annotations

import socket
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Iterable, List

HTTP_PORTS = {80, 8000, 8080, 8888}


@dataclass
class PortResult:
    port: int
    state: str          # "open"
    service: str
    banner: str = ""


def parse_ports(spec: str) -> List[int]:
    """Parse '22,80,100-200' into a sorted list of unique ports."""
    ports = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            lo, hi = int(lo), int(hi)
            if lo > hi:
                raise ValueError(f"Invalid range: {part}")
            ports.update(range(lo, hi + 1))
        else:
            ports.add(int(part))
    bad = [p for p in ports if not 1 <= p <= 65535]
    if bad:
        raise ValueError(f"Ports out of range (1-65535): {sorted(bad)[:5]}")
    return sorted(ports)


def service_name(port: int) -> str:
    try:
        return socket.getservbyport(port, "tcp")
    except OSError:
        return "unknown"


def _grab_banner(sock: socket.socket, host: str, port: int) -> str:
    try:
        if port in HTTP_PORTS:
            sock.sendall(f"HEAD / HTTP/1.0\r\nHost: {host}\r\n\r\n".encode())
        data = sock.recv(256)
        return data.decode(errors="replace").strip().splitlines()[0][:100] if data.strip() else ""
    except (OSError, IndexError):
        return ""


def scan_port(host: str, port: int, timeout: float = 1.0, banner: bool = True):
    """Return PortResult if port is open, else None."""
    try:
        with socket.create_connection((host, port), timeout=timeout) as s:
            s.settimeout(timeout)
            text = _grab_banner(s, host, port) if banner else ""
            return PortResult(port, "open", service_name(port), text)
    except OSError:
        return None


def scan(host: str, ports: Iterable[int], timeout: float = 1.0,
         workers: int = 100, banner: bool = True) -> List[PortResult]:
    """Scan ports concurrently; returns open ports sorted by number."""
    results: List[PortResult] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(scan_port, host, p, timeout, banner) for p in ports]
        for f in as_completed(futures):
            r = f.result()
            if r:
                results.append(r)
    return sorted(results, key=lambda r: r.port)
