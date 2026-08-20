# -*- coding: utf-8 -*-
"""Транспорт LAN-игры: TCP-сервер/клиент + UDP-обнаружение серверов в локалке.

Формат кадра: 4 байта длины (big-endian) + zlib(JSON, utf-8).
Всё сетевое общение крутится в фоновых потоках, игровой цикл только
забирает готовые сообщения через poll() и кладёт свои через send().
"""
import errno
import json
import socket
import struct
import threading
import time
import zlib

try:
    import queue
except ImportError:                                  # pragma: no cover
    import Queue as queue

DEFAULT_PORT = 50913
DISCOVERY_PORT = 50914
DISCOVERY_MAGIC = b"FARMSURVIVAL?"
MAX_FRAME = 8 * 1024 * 1024
HEAD = struct.Struct(">I")


# --------------------------------------------------------------------------- утилиты
def encode(obj):
    return zlib.compress(json.dumps(obj, ensure_ascii=False,
                                    separators=(",", ":")).encode("utf-8"), 1)


def decode(blob):
    return json.loads(zlib.decompress(blob).decode("utf-8"))


def local_ip():
    """IP этой машины в локальной сети (реальные пакеты не шлём)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"
    finally:
        s.close()


def _recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


def _read_frame(sock):
    head = _recv_exact(sock, HEAD.size)
    if head is None:
        return None
    (size,) = HEAD.unpack(head)
    if size == 0 or size > MAX_FRAME:
        return None
    body = _recv_exact(sock, size)
    if body is None:
        return None
    return decode(body)


# --------------------------------------------------------------------------- соединение
class _Peer(object):
    """Одно TCP-соединение: поток чтения + поток записи с очередью."""

    def __init__(self, sock, addr, cid, inbox):
        self.sock = sock
        self.addr = addr
        self.cid = cid
        self.inbox = inbox
        self.outbox = queue.Queue()
        self.alive = True
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except Exception:
            pass
        self.rt = threading.Thread(target=self._read_loop, name="peer-r%d" % cid)
        self.wt = threading.Thread(target=self._write_loop, name="peer-w%d" % cid)
        self.rt.daemon = self.wt.daemon = True
        self.rt.start()
        self.wt.start()

    def _read_loop(self):
        try:
            while self.alive:
                msg = _read_frame(self.sock)
                if msg is None:
                    break
                self.inbox.put((self.cid, msg))
        except Exception:
            pass
        self.close(notify=True)

    def _write_loop(self):
        while self.alive:
            item = self.outbox.get()
            if item is None:
                break
            try:
                self.sock.sendall(HEAD.pack(len(item)) + item)
            except Exception:
                break
        self.close(notify=True)

    def send_raw(self, blob):
        if not self.alive:
            return
        if self.outbox.qsize() > 60:                 # клиент не успевает — режем хвост
            try:
                while self.outbox.qsize() > 20:
                    self.outbox.get_nowait()
            except Exception:
                pass
        self.outbox.put(blob)

    def send(self, obj):
        self.send_raw(encode(obj))

    def close(self, notify=False):
        if not self.alive:
            return
        self.alive = False
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass
        try:
            self.outbox.put_nowait(None)
        except Exception:
            pass
        if notify:
            self.inbox.put((self.cid, {"t": "_disconnect"}))


# --------------------------------------------------------------------------- сервер
class LanServer(object):
    """Слушает TCP-порт и отвечает на UDP-запросы поиска игр в локальной сети."""

    def __init__(self, name="FARM SURVIVAL", port=DEFAULT_PORT, max_players=8, info_cb=None):
        self.name = name
        self.port = port
        self.max_players = max_players
        self.info_cb = info_cb or (lambda: {})
        self.inbox = queue.Queue()
        self.peers = {}
        self.running = False
        self._next_cid = 1
        self._lock = threading.Lock()
        self.sock = None
        self.udp = None
        self.error = None

    def start(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        base = self.port
        for attempt in range(12):                    # порт занят — берём следующий
            try:
                self.sock.bind(("", base + attempt))
                self.port = base + attempt
                break
            except socket.error as e:
                if e.errno not in (errno.EADDRINUSE, errno.EACCES) or attempt == 11:
                    self.error = str(e)
                    raise
        self.sock.listen(8)
        self.sock.settimeout(.5)
        self.running = True
        t = threading.Thread(target=self._accept_loop, name="lan-accept")
        t.daemon = True
        t.start()
        self._start_discovery()
        return self.port

    def _start_discovery(self):
        try:
            self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.udp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                self.udp.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            except Exception:
                pass
            self.udp.bind(("", DISCOVERY_PORT))
            self.udp.settimeout(.5)
        except Exception:
            self.udp = None                          # без автопоиска — подключение по IP
            return
        t = threading.Thread(target=self._discovery_loop, name="lan-discovery")
        t.daemon = True
        t.start()

    def _discovery_loop(self):
        while self.running:
            try:
                data, addr = self.udp.recvfrom(1024)
            except socket.timeout:
                continue
            except Exception:
                break
            if not data.startswith(DISCOVERY_MAGIC):
                continue
            info = {"t": "server", "name": self.name, "port": self.port,
                    "players": len(self.peers) + 1, "max": self.max_players}
            try:
                info.update(self.info_cb() or {})
            except Exception:
                pass
            try:
                self.udp.sendto(json.dumps(info, ensure_ascii=False).encode("utf-8"), addr)
            except Exception:
                pass

    def _accept_loop(self):
        while self.running:
            try:
                sock, addr = self.sock.accept()
            except socket.timeout:
                continue
            except Exception:
                break
            if len(self.peers) >= self.max_players - 1:
                try:
                    sock.close()
                except Exception:
                    pass
                continue
            with self._lock:
                cid = self._next_cid
                self._next_cid += 1
            # событие о подключении кладём ДО старта потоков чтения,
            # иначе первое сообщение клиента может обогнать его
            self.inbox.put((cid, {"t": "_connect", "addr": addr[0]}))
            self.peers[cid] = _Peer(sock, addr, cid, self.inbox)

    def stop(self):
        self.running = False
        for p in list(self.peers.values()):
            p.close()
        self.peers.clear()
        for s in (self.sock, self.udp):
            try:
                if s:
                    s.close()
            except Exception:
                pass

    def poll(self, limit=4000):
        out = []
        for _ in range(limit):
            try:
                cid, msg = self.inbox.get_nowait()
            except queue.Empty:
                break
            if msg.get("t") == "_disconnect":
                self.peers.pop(cid, None)
            out.append((cid, msg))
        return out

    def send(self, cid, obj):
        p = self.peers.get(cid)
        if p:
            p.send(obj)

    def broadcast(self, obj, skip=None):
        if not self.peers:
            return
        blob = encode(obj)
        for cid, p in list(self.peers.items()):
            if cid != skip:
                p.send_raw(blob)

    def kick(self, cid):
        p = self.peers.pop(cid, None)
        if p:
            p.close()


# --------------------------------------------------------------------------- клиент
class LanClient(object):
    def __init__(self):
        self.sock = None
        self.inbox = queue.Queue()
        self.connected = False
        self.error = None
        self._peer = None

    def connect(self, host, port=DEFAULT_PORT, timeout=6.0):
        try:
            self.sock = socket.create_connection((host, int(port)), timeout)
            self.sock.settimeout(None)
        except Exception as e:
            self.error = str(e)
            return False
        self._peer = _Peer(self.sock, (host, port), 0, self.inbox)
        self.connected = True
        return True

    def poll(self, limit=4000):
        out = []
        for _ in range(limit):
            try:
                _, msg = self.inbox.get_nowait()
            except queue.Empty:
                break
            if msg.get("t") == "_disconnect":
                self.connected = False
            out.append(msg)
        return out

    def send(self, obj):
        if self._peer:
            self._peer.send(obj)

    def close(self):
        self.connected = False
        if self._peer:
            self._peer.close()
        self._peer = None


# --------------------------------------------------------------------------- поиск игр
def discover(timeout=1.2, port=DISCOVERY_PORT):
    """Ищет LAN-серверы. Возвращает [{name, host, port, players, max, day}]."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    except Exception:
        pass
    s.settimeout(.2)
    targets = ["255.255.255.255", "127.0.0.1"]
    ip = local_ip()
    if ip.count(".") == 3 and not ip.startswith("127."):
        targets.append(ip.rsplit(".", 1)[0] + ".255")
    for host in targets:
        try:
            s.sendto(DISCOVERY_MAGIC, (host, port))
        except Exception:
            pass
    found, seen, t_end = [], set(), time.time() + timeout
    while time.time() < t_end:
        try:
            data, addr = s.recvfrom(2048)
        except socket.timeout:
            continue
        except Exception:
            break
        try:
            info = json.loads(data.decode("utf-8"))
        except Exception:
            continue
        if info.get("t") != "server":
            continue
        key = (addr[0], info.get("port"))
        if key in seen:
            continue
        seen.add(key)
        found.append({"name": info.get("name", "FARM SURVIVAL"), "host": addr[0],
                      "port": int(info.get("port", DEFAULT_PORT)),
                      "players": info.get("players", 1), "max": info.get("max", 8),
                      "day": info.get("day", 1), "seed": info.get("seed", 0)})
    s.close()
    return found


class Discovery(object):
    """Фоновый поиск серверов, чтобы не морозить кадр в меню."""

    def __init__(self):
        self.results = []
        self.busy = False
        self.last = 0.0

    def refresh(self, timeout=1.2):
        if self.busy:
            return
        self.busy = True

        def work():
            try:
                self.results = discover(timeout)
            except Exception:
                self.results = []
            self.busy = False
            self.last = time.time()

        t = threading.Thread(target=work, name="lan-discover")
        t.daemon = True
        t.start()
