# 🛰️ NetProbe

A lightweight, **zero-dependency** networking toolkit written in pure Python (standard library only).
It demonstrates core networking concepts: TCP sockets, multithreading, concurrency, DNS, and client/server protocol design.

![Python](https://img.shields.io/badge/python-3.9%2B-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

## Features

| Module | What it does | Concepts shown |
|---|---|---|
| `scan` | Multithreaded TCP port scanner with service names + **banner grabbing** | Sockets, thread pools, timeouts, HTTP probing |
| `sweep` | Discovers live hosts on a subnet (no root needed) | CIDR math, TCP connect / RST detection, reverse DNS |
| `dns` | Forward (A/AAAA) and reverse lookups | Name resolution |
| `chat-server` / `chat-client` | Multi-client chat room with private messages and nicknames | Client-server model, threading, locks, line-based protocol |

## Install & Run

```bash
git clone https://github.com/<your-username>/netprobe.git
cd netprobe
python -m netprobe --help        # no installation needed
# optional: pip install -e .     # gives you the `netprobe` command
```

## Usage

### Port scanner
```bash
python -m netprobe scan scanme.nmap.org -p 1-1024
python -m netprobe scan 127.0.0.1 -p 22,80,443,8080 --json
```
```
PORT    STATE   SERVICE       BANNER
22      open    ssh           SSH-2.0-OpenSSH_6.6.1p1 Ubuntu-2ubuntu2.13
80      open    http          HTTP/1.1 200 OK
```

### Host discovery
```bash
python -m netprobe sweep                  # auto-detects your /24
python -m netprobe sweep 192.168.1.0/24
```

### DNS
```bash
python -m netprobe dns github.com
python -m netprobe dns 8.8.8.8
```

### Chat
```bash
# terminal 1
python -m netprobe chat-server --port 5000
# terminals 2, 3...
python -m netprobe chat-client 127.0.0.1 --port 5000
```
In-chat commands: `/users`, `/msg <nick> <text>`, `/nick <new>`, `/quit`

## Architecture

```
netprobe/
├── scanner.py     # ThreadPoolExecutor + socket.create_connection + banner grab
├── discovery.py   # subnet sweep using ipaddress module
├── dns_tools.py   # getaddrinfo / gethostbyaddr wrappers
├── chat.py        # thread-per-client server, shared state guarded by a Lock
└── cli.py         # argparse sub-commands
```

The chat protocol is plain UTF-8 text, one message per line, so you can even test it with `nc 127.0.0.1 5000`.

## Tests
```bash
python -m unittest discover -v tests
```

## ⚠️ Legal / Ethical Notice
Only scan hosts and networks **you own or have explicit permission to test**. Unauthorized scanning may be illegal.
`scanme.nmap.org` is provided by the Nmap project for legal test scans.

## Ideas for Extension
- TLS-encrypted chat (`ssl` module) · UDP scanning · async version with `asyncio` · traceroute (raw sockets) · web dashboard

## License
MIT
