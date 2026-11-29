"""Multi-client TCP chat: threaded server + interactive client.

Protocol: UTF-8 text, one message per line ('\n' terminated).
Server commands:  /users   /msg <nick> <text>   /nick <new>   /quit
"""
from __future__ import annotations

import socket
import threading
from typing import Dict


class ChatServer:
    def __init__(self, host: str = "0.0.0.0", port: int = 5000):
        self.host, self.port = host, port
        self.clients: Dict[socket.socket, str] = {}
        self.lock = threading.Lock()
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._running = threading.Event()

    # ---------- helpers ----------
    def _send(self, conn: socket.socket, text: str) -> None:
        try:
            conn.sendall((text + "\n").encode())
        except OSError:
            self._drop(conn)

    def _broadcast(self, text: str, exclude: socket.socket | None = None) -> None:
        with self.lock:
            targets = [c for c in self.clients if c is not exclude]
        for c in targets:
            self._send(c, text)

    def _drop(self, conn: socket.socket) -> None:
        with self.lock:
            nick = self.clients.pop(conn, None)
        try:
            conn.close()
        except OSError:
            pass
        if nick:
            self._broadcast(f"* {nick} left the chat")

    def _nick_taken(self, nick: str) -> bool:
        with self.lock:
            return nick.lower() in (n.lower() for n in self.clients.values())

    # ---------- per-client thread ----------
    def _handle(self, conn: socket.socket, addr) -> None:
        f = conn.makefile("r", encoding="utf-8", errors="replace", newline="\n")
        try:
            self._send(conn, "Welcome! Enter a nickname:")
            nick = (f.readline() or "").strip()[:20]
            while not nick or " " in nick or self._nick_taken(nick):
                self._send(conn, "Invalid or taken nickname (no spaces). Try again:")
                line = f.readline()
                if not line:
                    return self._drop(conn)
                nick = line.strip()[:20]
            with self.lock:
                self.clients[conn] = nick
            self._send(conn, f"Hi {nick}! Commands: /users /msg <nick> <text> /nick <new> /quit")
            self._broadcast(f"* {nick} joined the chat", exclude=conn)

            for line in f:
                msg = line.strip()
                if not msg:
                    continue
                with self.lock:
                    nick = self.clients.get(conn, nick)
                if msg == "/quit":
                    break
                elif msg == "/users":
                    with self.lock:
                        names = ", ".join(sorted(self.clients.values()))
                    self._send(conn, f"* Online: {names}")
                elif msg.startswith("/msg "):
                    parts = msg.split(" ", 2)
                    if len(parts) < 3:
                        self._send(conn, "* Usage: /msg <nick> <text>")
                        continue
                    with self.lock:
                        target = next((c for c, n in self.clients.items()
                                       if n.lower() == parts[1].lower()), None)
                    if target:
                        self._send(target, f"[PM from {nick}] {parts[2]}")
                        self._send(conn, f"[PM to {parts[1]}] {parts[2]}")
                    else:
                        self._send(conn, f"* No such user: {parts[1]}")
                elif msg.startswith("/nick "):
                    new = msg[6:].strip()[:20]
                    if not new or " " in new or self._nick_taken(new):
                        self._send(conn, "* Invalid or taken nickname")
                    else:
                        with self.lock:
                            self.clients[conn] = new
                        self._broadcast(f"* {nick} is now known as {new}")
                else:
                    self._broadcast(f"{nick}: {msg}")
        except OSError:
            pass
        finally:
            self._drop(conn)

    # ---------- lifecycle ----------
    def start(self, block: bool = True) -> None:
        self.sock.bind((self.host, self.port))
        self.port = self.sock.getsockname()[1]  # supports port=0
        self.sock.listen(50)
        self._running.set()
        print(f"[server] listening on {self.host}:{self.port}")
        if block:
            self._accept_loop()
        else:
            threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self) -> None:
        while self._running.is_set():
            try:
                conn, addr = self.sock.accept()
            except OSError:
                break
            threading.Thread(target=self._handle, args=(conn, addr), daemon=True).start()

    def stop(self) -> None:
        self._running.clear()
        with self.lock:
            conns = list(self.clients)
        for c in conns:
            try:
                c.close()
            except OSError:
                pass
        self.sock.close()


def run_client(host: str, port: int) -> None:
    sock = socket.create_connection((host, port), timeout=10)
    sock.settimeout(None)
    stop = threading.Event()

    def receiver():
        try:
            for line in sock.makefile("r", encoding="utf-8", errors="replace"):
                print(line.rstrip())
        except OSError:
            pass
        finally:
            stop.set()
            print("[disconnected] press Enter to exit")

    threading.Thread(target=receiver, daemon=True).start()
    try:
        while not stop.is_set():
            line = input()
            if stop.is_set():
                break
            sock.sendall((line + "\n").encode())
            if line.strip() == "/quit":
                break
    except (EOFError, KeyboardInterrupt, OSError):
        pass
    finally:
        try:
            sock.close()
        except OSError:
            pass
