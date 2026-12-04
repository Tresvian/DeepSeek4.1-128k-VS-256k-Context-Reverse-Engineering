from __future__ import annotations

import json
import queue
import socket
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

MAX_OPERATIONS = 512


def _readline(stream, output: queue.Queue[str]) -> None:
    output.put(stream.readline())


class RunningServer:
    def __init__(self, executable: Path):
        self.process = subprocess.Popen(
            [str(executable), "--port", "0"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        lines: queue.Queue[str] = queue.Queue()
        reader = threading.Thread(target=_readline, args=(self.process.stdout, lines), daemon=True)
        reader.start()
        try:
            banner = lines.get(timeout=10).strip()
        except queue.Empty as exc:
            self.close(force=True)
            raise RuntimeError("server did not publish its port") from exc
        if not banner.startswith("LISTENING "):
            self.close(force=True)
            raise RuntimeError(f"invalid server banner: {banner!r}")
        try:
            self.port = int(banner.split()[1])
        except (IndexError, ValueError) as exc:
            self.close(force=True)
            raise RuntimeError(f"invalid port banner: {banner!r}") from exc

    def close(self, force: bool = False) -> None:
        if self.process.poll() is None and force:
            self.process.kill()
        if self.process.poll() is None:
            try:
                self.request("POST", "/control/shutdown", request_id="test-close")
            except OSError:
                self.process.kill()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=5)

    def request(
        self,
        method: str,
        path: str,
        body: str = "",
        request_id: str | None = None,
        headers: dict[str, str] | None = None,
        fragments: list[int] | None = None,
        raw: bytes | None = None,
    ) -> dict[str, Any]:
        if raw is None:
            values = {"Host": "127.0.0.1", "Content-Length": str(len(body.encode("utf-8")))}
            if request_id is not None:
                values["X-Request-Id"] = request_id
            values.update(headers or {})
            head = f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in values.items())
            raw = (head + "\r\n" + body).encode("utf-8")
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as client:
            client.settimeout(5)
            if fragments:
                offset = 0
                for size in fragments:
                    client.sendall(raw[offset : offset + size])
                    offset += size
                    time.sleep(0.002)
                if offset < len(raw):
                    client.sendall(raw[offset:])
            else:
                client.sendall(raw)
            chunks: list[bytes] = []
            while True:
                try:
                    data = client.recv(4096)
                except ConnectionResetError:
                    if chunks:
                        break
                    raise
                if not data:
                    break
                chunks.append(data)
        return parse_response(b"".join(chunks))


def parse_response(wire: bytes) -> dict[str, Any]:
    head, marker, body = wire.partition(b"\r\n\r\n")
    if not marker:
        raise RuntimeError(f"response has no header terminator: {wire[:120]!r}")
    lines = head.decode("ascii").split("\r\n")
    status = int(lines[0].split()[1])
    headers: dict[str, str] = {}
    for line in lines[1:]:
        key, value = line.split(":", 1)
        headers[key.lower()] = value.strip()
    if int(headers["content-length"]) != len(body):
        raise RuntimeError("response content length mismatch")
    selected = {key: headers[key] for key in ("x-state-revision", "x-idempotent-replay") if key in headers}
    return {
        "status": status,
        "headers": selected,
        "body": json.loads(body.decode("utf-8")),
    }


def execute(executable: Path, operations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if len(operations) > MAX_OPERATIONS:
        raise ValueError(f"refusing {len(operations)} operations; safety limit is {MAX_OPERATIONS}")
    server = RunningServer(executable)
    results: list[dict[str, Any]] = []
    try:
        for index, operation in enumerate(operations):
            raw = operation.get("raw")
            try:
                result = server.request(
                    operation.get("method", "GET"),
                    operation.get("path", "/"),
                    operation.get("body", ""),
                    operation.get("request_id"),
                    operation.get("headers"),
                    operation.get("fragments"),
                    raw.encode("latin1") if raw is not None else None,
                )
            except Exception as exc:
                stderr = server.process.stderr.read() if server.process.poll() is not None else ""
                raise RuntimeError(f"operation {index} failed: {operation!r}; stderr={stderr!r}") from exc
            results.append(result)
    finally:
        server.close()
    return results
