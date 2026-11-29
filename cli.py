"""Command-line interface: python -m netprobe <command>"""
from __future__ import annotations

import argparse
import json
import sys
import time

from . import __version__, chat, discovery, dns_tools, scanner


def cmd_scan(a):
    ports = scanner.parse_ports(a.ports)
    start = time.time()
    print(f"Scanning {a.host} ({len(ports)} ports)...")
    res = scanner.scan(a.host, ports, a.timeout, a.workers, not a.no_banner)
    if a.json:
        print(json.dumps([r.__dict__ for r in res], indent=2))
        return
    print(f"\n{'PORT':<8}{'STATE':<8}{'SERVICE':<14}BANNER")
    for r in res:
        print(f"{r.port:<8}{r.state:<8}{r.service:<14}{r.banner}")
    print(f"\n{len(res)} open port(s) in {time.time() - start:.2f}s")


def cmd_sweep(a):
    cidr = a.cidr or f"{discovery.local_ip()}/24"
    print(f"Sweeping {cidr} ...")
    hosts = discovery.sweep(cidr, timeout=a.timeout)
    for h in hosts:
        print(f"{h.ip:<16}{h.hostname or '-':<36}(responded on port {h.open_port})")
    print(f"\n{len(hosts)} host(s) alive")


def cmd_dns(a):
    if a.target.replace(".", "").isdigit():
        print(f"{a.target} -> {dns_tools.reverse(a.target)}")
        return
    r = dns_tools.lookup(a.target)
    for k, v in r.items():
        for ip in v:
            print(f"{k:<5}{ip}")
    if not any(r.values()):
        print("No records found")


def cmd_server(a):
    srv = chat.ChatServer(a.host, a.port)
    try:
        srv.start()
    except KeyboardInterrupt:
        print("\n[server] shutting down")
        srv.stop()


def cmd_client(a):
    chat.run_client(a.host, a.port)


def build_parser():
    p = argparse.ArgumentParser(prog="netprobe", description="Networking toolkit")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="TCP port scan with banner grabbing")
    s.add_argument("host")
    s.add_argument("-p", "--ports", default="1-1024", help="e.g. 22,80,443 or 1-1024")
    s.add_argument("-t", "--timeout", type=float, default=1.0)
    s.add_argument("-w", "--workers", type=int, default=100)
    s.add_argument("--no-banner", action="store_true")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_scan)

    s = sub.add_parser("sweep", help="Discover live hosts on a network")
    s.add_argument("cidr", nargs="?", help="e.g. 192.168.1.0/24 (default: your /24)")
    s.add_argument("-t", "--timeout", type=float, default=0.5)
    s.set_defaults(fn=cmd_sweep)

    s = sub.add_parser("dns", help="DNS lookup (name or reverse)")
    s.add_argument("target")
    s.set_defaults(fn=cmd_dns)

    s = sub.add_parser("chat-server", help="Run the chat server")
    s.add_argument("--host", default="0.0.0.0")
    s.add_argument("--port", type=int, default=5000)
    s.set_defaults(fn=cmd_server)

    s = sub.add_parser("chat-client", help="Join a chat server")
    s.add_argument("host")
    s.add_argument("--port", type=int, default=5000)
    s.set_defaults(fn=cmd_client)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.fn(args)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
