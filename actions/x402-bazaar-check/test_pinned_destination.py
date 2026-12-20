#!/usr/bin/env python3
"""Offline checks that probes connect only to addresses already validated."""

from __future__ import annotations

import importlib.util
import io
import json
import socket
import ssl
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

ACTION = Path(__file__).resolve().parent


def load_checker():
    spec = importlib.util.spec_from_file_location("x402_bazaar_check", ACTION / "x402_bazaar_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = load_checker()
PUBLIC_V4 = "8.8.8.8"
PUBLIC_V4_B = "1.1.1.1"
PUBLIC_V6 = "2606:4700:4700::1111"
SELLER = "seller.example"
OTHER = "other.example"


def addrinfo(ip, family=socket.AF_INET):
    if family == socket.AF_INET6:
        return (family, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip, 0, 0, 0))
    return (family, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip, 0))


def http_response(status, headers, body=b""):
    reason = {200: "OK", 204: "No Content", 302: "Found", 402: "Payment Required"}.get(status, "OK")
    lines = [f"HTTP/1.1 {status} {reason}", f"Content-Length: {len(body)}", "Connection: close"]
    for key, value in headers:
        lines.append(f"{key}: {value}")
    return ("\r\n".join(lines) + "\r\n\r\n").encode("ascii") + body


class FakeSocket:
    def __init__(self, family, responses, connects, fail_hosts):
        self.family = family
        self._responses = responses
        self._connects = connects
        self._fail_hosts = fail_hosts
        self._buffer = b""
        self.timeout = None
        self.closed = False

    def settimeout(self, timeout):
        self.timeout = timeout

    def connect(self, address):
        self._connects.append(address)
        host = address[0]
        if host in self._fail_hosts:
            raise OSError("synthetic connect failure")
        if not self._responses:
            raise OSError("no synthetic response")
        self._buffer = self._responses.pop(0)

    def setsockopt(self, *_args):
        return None

    def sendall(self, data):
        self.sent = getattr(self, "sent", b"") + data
        FakeSocket.last_sent = self.sent
        FakeSocket.sent_log.append(self.sent)

    def send(self, data):
        self.sendall(data)
        return len(data)

    def makefile(self, _mode):
        return io.BytesIO(self._buffer)

    def close(self):
        self.closed = True

    def shutdown(self, _how):
        return None


FakeSocket.last_sent = b""
FakeSocket.sent_log = []


class FakeSSLContext:
    def __init__(self):
        self.check_hostname = True
        self.verify_mode = ssl.CERT_REQUIRED
        self.server_names = []

    def wrap_socket(self, sock, server_hostname=None):
        self.server_names.append(server_hostname)
        return sock


class PinTests(unittest.TestCase):
    def setUp(self):
        FakeSocket.last_sent = b""
        FakeSocket.sent_log = []
        self.connects = []
        self.lookups = []
        self.responses = []
        self.fail_hosts = set()
        self.resolver = {}
        self.ssl_context = FakeSSLContext()

    def fake_getaddrinfo(self, host, port, family=0, type=0, proto=0, flags=0):
        self.lookups.append((host, port))
        if host not in self.resolver:
            raise socket.gaierror("synthetic lookup miss")
        return list(self.resolver[host])

    def fake_socket(self, family, socktype, proto=0):
        return FakeSocket(family, self.responses, self.connects, self.fail_hosts)

    def patched(self):
        stack = ExitStack()
        stack.enter_context(mock.patch.object(MOD.socket, "getaddrinfo", side_effect=self.fake_getaddrinfo))
        stack.enter_context(mock.patch.object(MOD.socket, "socket", side_effect=self.fake_socket))
        stack.enter_context(mock.patch.object(MOD.socket, "create_connection", side_effect=AssertionError("hostname connect")))
        stack.enter_context(mock.patch.object(MOD.ssl, "create_default_context", return_value=self.ssl_context))
        return stack

    def test_https_connects_to_validated_address_once(self):
        self.resolver[SELLER] = [addrinfo(PUBLIC_V4)]
        self.responses.append(http_response(402, [("PAYMENT-REQUIRED", "e30=")], b""))
        parsed = MOD.checked_parts(f"https://{SELLER}/resource")
        with self.patched():
            refusal, records = MOD.checked_url(f"https://{SELLER}/resource", False)
            self.assertIsNone(refusal)
            observed = MOD.send_once(parsed, "GET", 5, records)
        self.assertEqual(observed["status"], 402)
        self.assertEqual(self.lookups, [(SELLER, None)])
        self.assertEqual(self.connects, [(PUBLIC_V4, 443)])
        self.assertEqual(self.ssl_context.server_names, [SELLER])
        self.assertTrue(self.ssl_context.check_hostname)
        self.assertEqual(self.ssl_context.verify_mode, ssl.CERT_REQUIRED)
        sent = FakeSocket.last_sent.decode("iso-8859-1")
        self.assertIn(f"Host: {SELLER}\r\n", sent)
        self.assertIn("User-Agent: ", sent)
        self.assertIn("Accept: ", sent)
        self.assertIn("X-Pilot-QA: 1\r\n", sent)
        self.assertNotIn(PUBLIC_V4, sent.split("\r\n", 1)[0])

    def test_rebinding_lookup_cannot_change_the_connect_target(self):
        answers = [
            [addrinfo(PUBLIC_V4)],
            [addrinfo(PUBLIC_V4_B)],
        ]

        def switching(host, port, family=0, type=0, proto=0, flags=0):
            self.lookups.append((host, port))
            return list(answers[min(len(self.lookups) - 1, 1)])

        self.responses.append(http_response(402, [("PAYMENT-REQUIRED", "e30=")], b""))
        parsed = MOD.checked_parts(f"https://{SELLER}/resource")
        with mock.patch.object(MOD.socket, "getaddrinfo", side_effect=switching), mock.patch.object(
            MOD.socket, "socket", side_effect=self.fake_socket
        ), mock.patch.object(
            MOD.socket, "create_connection", side_effect=AssertionError("hostname connect")
        ), mock.patch.object(MOD.ssl, "create_default_context", return_value=self.ssl_context):
            refusal, records = MOD.checked_url(f"https://{SELLER}/resource", False)
            self.assertIsNone(refusal)
            MOD.send_once(parsed, "GET", 5, records)
        self.assertEqual(len(self.lookups), 1)
        self.assertEqual(self.connects, [(PUBLIC_V4, 443)])
        self.assertNotIn((PUBLIC_V4_B, 443), self.connects)

    def test_non_public_resolution_is_refused_without_connect(self):
        self.resolver[SELLER] = [addrinfo("10.0.0.1")]
        with self.patched():
            probe, observed = MOD.probe_method(f"https://{SELLER}/resource", "GET", 5, False)
        self.assertIsNone(observed)
        self.assertIn("non-public", probe["error"])
        self.assertEqual(self.connects, [])
        self.assertEqual(self.lookups, [(SELLER, None)])

    def test_failed_first_validated_address_recovers_on_the_next(self):
        self.resolver[SELLER] = [addrinfo(PUBLIC_V4), addrinfo(PUBLIC_V4_B)]
        self.fail_hosts.add(PUBLIC_V4)
        self.responses.append(http_response(402, [("PAYMENT-REQUIRED", "e30=")], b""))
        with self.patched():
            probe, observed = MOD.probe_method(f"https://{SELLER}/resource", "GET", 5, False)
        self.assertIsNone(probe["error"])
        self.assertEqual(observed["status"], 402)
        self.assertEqual(self.lookups, [(SELLER, None)])
        self.assertEqual(self.connects, [(PUBLIC_V4, 443), (PUBLIC_V4_B, 443)])
        self.assertEqual(self.ssl_context.server_names, [SELLER])

    def test_ipv6_keeps_tls_name_and_host(self):
        self.resolver[SELLER] = [addrinfo(PUBLIC_V6, socket.AF_INET6)]
        self.responses.append(http_response(204, [], b""))
        with self.patched():
            probe, observed = MOD.probe_method(f"https://{SELLER}/resource", "OPTIONS", 5, False)
        self.assertEqual(observed["status"], 204)
        self.assertEqual(self.connects, [(PUBLIC_V6, 443, 0, 0)])
        self.assertEqual(self.ssl_context.server_names, [SELLER])
        sent = FakeSocket.last_sent.decode("iso-8859-1")
        self.assertIn(f"Host: {SELLER}\r\n", sent)
        self.assertEqual(probe["status"], 204)

    def test_redirect_validates_each_hop_and_pins_each_address(self):
        self.resolver[SELLER] = [addrinfo(PUBLIC_V4)]
        self.resolver[OTHER] = [addrinfo(PUBLIC_V4_B)]
        self.responses.extend([
            http_response(302, [("Location", f"https://{OTHER}/resource")], b""),
            http_response(402, [("PAYMENT-REQUIRED", "e30=")], b""),
        ])
        with self.patched():
            probe, observed = MOD.probe_method(f"https://{SELLER}/go", "GET", 5, False)
        self.assertIsNone(probe["error"])
        self.assertEqual(probe["redirects"], 1)
        self.assertEqual(observed["status"], 402)
        self.assertEqual(self.lookups, [(SELLER, None), (OTHER, None)])
        self.assertEqual(self.connects, [(PUBLIC_V4, 443), (PUBLIC_V4_B, 443)])
        self.assertEqual(self.ssl_context.server_names, [SELLER, OTHER])
        hosts = [chunk.decode("iso-8859-1") for chunk in FakeSocket.sent_log]
        self.assertTrue(any(f"Host: {SELLER}\r\n" in item for item in hosts))
        self.assertTrue(any(f"Host: {OTHER}\r\n" in item for item in hosts))

    def test_redirect_to_non_public_host_does_not_connect_there(self):
        self.resolver[SELLER] = [addrinfo(PUBLIC_V4)]
        self.resolver[OTHER] = [addrinfo("10.0.0.1")]
        self.responses.append(http_response(302, [("Location", f"https://{OTHER}/resource")], b""))
        with self.patched():
            probe, observed = MOD.probe_method(f"https://{SELLER}/go", "GET", 5, False)
        self.assertIsNone(observed)
        self.assertIn("non-public", probe["error"])
        self.assertEqual(self.connects, [(PUBLIC_V4, 443)])
        self.assertEqual(self.lookups, [(SELLER, None), (OTHER, None)])

    def test_empty_records_fail_closed_without_hostname_fallback(self):
        parsed = MOD.checked_parts(f"https://{SELLER}/resource")
        with mock.patch.object(MOD.socket, "getaddrinfo", side_effect=AssertionError("dns")), mock.patch.object(
            MOD.socket, "create_connection", side_effect=AssertionError("hostname connect")
        ), mock.patch.object(MOD.ssl, "create_default_context", return_value=self.ssl_context):
            with self.assertRaises(OSError):
                MOD.send_once(parsed, "GET", 5, [])

    def test_default_tls_context_keeps_verification(self):
        context = ssl.create_default_context()
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        source = (ACTION / "x402_bazaar_check.py").read_text(encoding="utf-8")
        self.assertIn("ssl.create_default_context()", source)
        self.assertNotIn("_create_unverified_context", source)
        self.assertNotIn("CERT_NONE", source)
        self.assertRegex(MOD.VERSION, r"^\d+\.\d+\.\d+$")
        self.assertEqual(MOD.USER_AGENT.split()[0], f"{MOD.CHECKER}/{MOD.VERSION}")

    def test_saved_mode_source_still_has_no_probe_entry(self):
        source = (ACTION / "x402_bazaar_check.py").read_text(encoding="utf-8")
        self.assertIn('mode": "offline-saved"', source)
        report = MOD.saved_report("matching", True, {"bazaar": True}, {"present": True, "bazaar": True})
        self.assertFalse(report["network"])
        self.assertEqual(json.dumps(report).count("offline-saved"), 1)


if __name__ == "__main__":
    unittest.main()
