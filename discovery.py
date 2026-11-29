"""Host discovery (TCP-connect sweep) - works without root privileges."""
from __future__ import annotations

import ipaddress
import socket
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import List, Optional

PROBE_PORTS = (80, 443, 22, 445, 139, 135, 3389, 53, 8080)


@dataclass
class Host:
    ip: str
    hostname: Optional[str]
    open_port: int


def local_ip() -> str:
    """Best-effort detection of this machine's LAN IP."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packet is actually sent
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def _probe(ip: str, ports, timeout: float) -> Optional[Host]:
    for port in ports:
        try:
            with socket.create_connection((ip, port), timeout=timeout):
                try:
                    name = socket.gethostbyaddr(ip)[0]
                except OSError:
                    name = None
                return Host(ip, name, port)
        except ConnectionRefusedError:
            # Refused means the host answered with RST -> it is alive
            try:
                name = socket.gethostbyaddr(ip)[0]
            except OSError:
                name = None
            return Host(ip, name, port)
        except OSError:
            continue
    return None


def sweep(cidr: str, ports=PROBE_PORTS, timeout: float = 0.5, workers: int = 128) -> List[Host]:
    """Sweep a network like 192.168.1.0/24 and return responsive hosts."""
    net = ipaddress.ip_network(cidr, strict=False)
    if net.num_addresses > 4096:
        raise ValueError("Network too large (max /20 = 4096 addresses)")
    hosts = [str(h) for h in net.hosts()] or [str(net.network_address)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        found = pool.map(lambda ip: _probe(ip, ports, timeout), hosts)
    return sorted((h for h in found if h), key=lambda h: ipaddress.ip_address(h.ip))
