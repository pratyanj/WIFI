import socket
import threading
import time
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

import psutil


class AppTrafficTracker:
    """
    Tracks per-process network usage by sniffing packets and mapping them to PIDs.
    Designed to degrade gracefully when optional dependencies/permissions are missing.
    """

    def __init__(self, enabled: bool = True, prefer_backend: str = "pydivert"):
        self.enabled = enabled
        self.prefer_backend = prefer_backend
        self.running = False
        self.backend_name: Optional[str] = None
        self.error: Optional[str] = None

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._capture_thread: Optional[threading.Thread] = None
        self._divert_handle = None
        self._sniffer = None

        self._process_name_cache: Dict[int, str] = {}
        self._connection_cache: Dict[Tuple[str, str, int, str, int], int] = {}
        self._connection_cache_ts = 0.0
        self._connection_refresh_seconds = 1.0
        self._local_ips = self._collect_local_ips()

        self._total_usage = defaultdict(
            lambda: {"name": "Unknown", "download": 0, "upload": 0}
        )
        self._delta_usage = defaultdict(
            lambda: {"name": "Unknown", "download": 0, "upload": 0}
        )

        self._pydivert_ok, self._pydivert_err = self._check_pydivert()
        self._scapy_ok, self._scapy_err = self._check_scapy()
        self._select_backend()

    def _check_pydivert(self):
        try:
            import pydivert  # noqa: F401

            return True, None
        except Exception as exc:  # pragma: no cover - platform dependent
            return False, str(exc)

    def _check_scapy(self):
        try:
            from scapy.all import AsyncSniffer  # noqa: F401

            return True, None
        except Exception as exc:  # pragma: no cover - optional dependency
            return False, str(exc)

    def _select_backend(self):
        if not self.enabled:
            self.backend_name = None
            self.error = "App tracking disabled by configuration."
            return

        order = ["pydivert", "scapy"] if self.prefer_backend == "pydivert" else ["scapy", "pydivert"]
        for backend in order:
            if backend == "pydivert" and self._pydivert_ok:
                self.backend_name = "pydivert"
                self.error = None
                return
            if backend == "scapy" and self._scapy_ok:
                self.backend_name = "scapy"
                self.error = None
                return

        self.backend_name = None
        self.error = (
            "No packet backend available. Install pydivert or scapy. "
            f"pydivert error: {self._pydivert_err}; scapy error: {self._scapy_err}"
        )

    def start(self) -> bool:
        if not self.enabled or not self.backend_name:
            return False
        if self.running:
            return True

        self.running = True
        self._stop_event.clear()
        self._capture_thread = threading.Thread(target=self._run_capture, daemon=True)
        self._capture_thread.start()
        return True

    def stop(self):
        self.running = False
        self._stop_event.set()

        if self._divert_handle is not None:
            try:
                self._divert_handle.close()
            except Exception:
                pass
            self._divert_handle = None

        if self._sniffer is not None:
            try:
                self._sniffer.stop()
            except Exception:
                pass
            self._sniffer = None

        if self._capture_thread and self._capture_thread.is_alive():
            self._capture_thread.join(timeout=2.0)

    def _run_capture(self):
        try:
            if self.backend_name == "pydivert":
                self._run_pydivert()
            elif self.backend_name == "scapy":
                self._run_scapy()
        except Exception as exc:
            self.error = f"{self.backend_name} capture failed: {exc}"
            self.running = False

            # Fallback once if alternate backend exists
            alternate = "scapy" if self.backend_name == "pydivert" else "pydivert"
            if (
                not self._stop_event.is_set()
                and ((alternate == "scapy" and self._scapy_ok) or (alternate == "pydivert" and self._pydivert_ok))
            ):
                self.backend_name = alternate
                self.error = None
                self.running = True
                try:
                    if alternate == "scapy":
                        self._run_scapy()
                    else:
                        self._run_pydivert()
                except Exception as second_exc:
                    self.error = f"{alternate} capture failed: {second_exc}"
                    self.running = False

    def _run_pydivert(self):  # pragma: no cover - windows/driver dependent
        import pydivert

        kwargs = {}
        flag_enum = getattr(pydivert, "Flag", None)
        sniff_flag = getattr(flag_enum, "SNIFF", None) if flag_enum else None
        if sniff_flag is not None:
            kwargs["flags"] = sniff_flag

        with pydivert.WinDivert("(ip or ipv6) and (tcp or udp)", **kwargs) as handle:
            self._divert_handle = handle
            while not self._stop_event.is_set():
                packet = handle.recv()
                self._handle_pydivert_packet(packet)

                # If sniff flag is unavailable we re-inject packets so traffic is not interrupted.
                if sniff_flag is None:
                    try:
                        handle.send(packet)
                    except Exception:
                        pass

        self._divert_handle = None
        self.running = False

    def _run_scapy(self):  # pragma: no cover - environment dependent
        from scapy.all import AsyncSniffer

        self._sniffer = AsyncSniffer(
            filter="tcp or udp",
            prn=self._handle_scapy_packet,
            store=False,
        )
        self._sniffer.start()

        while not self._stop_event.wait(0.2):
            pass

        try:
            self._sniffer.stop()
        except Exception:
            pass
        self._sniffer = None
        self.running = False

    def _handle_pydivert_packet(self, packet):  # pragma: no cover - backend dependent
        proto = "tcp" if getattr(packet, "tcp", False) else "udp" if getattr(packet, "udp", False) else None
        if not proto:
            return

        src_ip = str(getattr(packet, "src_addr", ""))
        dst_ip = str(getattr(packet, "dst_addr", ""))
        src_port = int(getattr(packet, "src_port", 0) or 0)
        dst_port = int(getattr(packet, "dst_port", 0) or 0)
        if not src_ip or not dst_ip or src_port == 0 or dst_port == 0:
            return

        outbound = bool(getattr(packet, "is_outbound", False))
        size = self._packet_size(packet)
        pid = self._lookup_pid(proto, src_ip, src_port, dst_ip, dst_port)
        self._record_usage(pid, size, outbound)

    def _handle_scapy_packet(self, packet):  # pragma: no cover - backend dependent
        from scapy.layers.inet import IP, TCP, UDP
        from scapy.layers.inet6 import IPv6

        ip_layer = None
        if IP in packet:
            ip_layer = packet[IP]
        elif IPv6 in packet:
            ip_layer = packet[IPv6]
        else:
            return

        proto = None
        src_port = 0
        dst_port = 0

        if TCP in packet:
            proto = "tcp"
            src_port = int(packet[TCP].sport)
            dst_port = int(packet[TCP].dport)
        elif UDP in packet:
            proto = "udp"
            src_port = int(packet[UDP].sport)
            dst_port = int(packet[UDP].dport)

        if not proto:
            return

        src_ip = str(ip_layer.src)
        dst_ip = str(ip_layer.dst)
        src_is_local = src_ip in self._local_ips
        dst_is_local = dst_ip in self._local_ips

        if not src_is_local and not dst_is_local:
            return

        outbound = src_is_local and not dst_is_local
        size = len(packet)
        pid = self._lookup_pid(proto, src_ip, src_port, dst_ip, dst_port)
        self._record_usage(pid, size, outbound)

    def _lookup_pid(
        self, proto: str, src_ip: str, src_port: int, dst_ip: str, dst_port: int
    ) -> Optional[int]:
        self._refresh_connection_cache_if_needed()

        key = (proto, src_ip, src_port, dst_ip, dst_port)
        reverse_key = (proto, dst_ip, dst_port, src_ip, src_port)
        pid = self._connection_cache.get(key)
        if pid is None:
            pid = self._connection_cache.get(reverse_key)
        
        # Fallback to wildcard/listen matching for UDP or server sockets
        if pid is None:
            pid = self._connection_cache.get((proto, src_ip, src_port))
        if pid is None:
            pid = self._connection_cache.get((proto, dst_ip, dst_port))
        if pid is None:
            pid = self._connection_cache.get((proto, "0.0.0.0", src_port))
        if pid is None:
            pid = self._connection_cache.get((proto, "0.0.0.0", dst_port))
        if pid is None:
            pid = self._connection_cache.get((proto, "::", src_port))
        if pid is None:
            pid = self._connection_cache.get((proto, "::", dst_port))
            
        return pid

    def _refresh_connection_cache_if_needed(self):
        now = time.time()
        if now - self._connection_cache_ts < self._connection_refresh_seconds:
            return

        updated = {}
        try:
            for conn in psutil.net_connections(kind="inet"):
                proto = None
                if conn.type == socket.SOCK_STREAM:
                    proto = "tcp"
                elif conn.type == socket.SOCK_DGRAM:
                    proto = "udp"
                if not proto:
                    continue

                laddr = self._normalize_addr(conn.laddr)
                raddr = self._normalize_addr(conn.raddr)
                if not laddr:
                    continue

                if raddr:
                    updated[(proto, laddr[0], laddr[1], raddr[0], raddr[1])] = conn.pid
                    updated[(proto, raddr[0], raddr[1], laddr[0], laddr[1])] = conn.pid
                else:
                    updated[(proto, laddr[0], laddr[1])] = conn.pid
        except Exception:
            # Keep previous cache on transient failures.
            return

        self._connection_cache = updated
        self._connection_cache_ts = now

    def _record_usage(self, pid: Optional[int], packet_size: int, outbound: bool):
        if packet_size <= 0:
            return

        bucket_pid = pid if pid is not None else -1
        name = self._process_name(bucket_pid)

        with self._lock:
            self._total_usage[bucket_pid]["name"] = name
            self._delta_usage[bucket_pid]["name"] = name

            if outbound:
                self._total_usage[bucket_pid]["upload"] += packet_size
                self._delta_usage[bucket_pid]["upload"] += packet_size
            else:
                self._total_usage[bucket_pid]["download"] += packet_size
                self._delta_usage[bucket_pid]["download"] += packet_size

    def _process_name(self, pid: int) -> str:
        if pid < 0:
            return "Unknown"
        if pid in self._process_name_cache:
            return self._process_name_cache[pid]
        try:
            name = psutil.Process(pid).name()
        except Exception:
            name = "Unknown"
        self._process_name_cache[pid] = name
        return name

    def _collect_local_ips(self):
        local_ips = {"127.0.0.1", "::1"}
        try:
            for addresses in psutil.net_if_addrs().values():
                for addr in addresses:
                    if addr.family in (socket.AF_INET, socket.AF_INET6):
                        local_ips.add(str(addr.address).split("%")[0])
        except Exception:
            pass
        return local_ips

    @staticmethod
    def _normalize_addr(addr) -> Optional[Tuple[str, int]]:
        if not addr:
            return None
        if hasattr(addr, "ip") and hasattr(addr, "port"):
            return str(addr.ip), int(addr.port)
        if isinstance(addr, tuple) and len(addr) >= 2:
            return str(addr[0]), int(addr[1])
        return None

    @staticmethod
    def _packet_size(packet) -> int:
        raw = getattr(packet, "raw", None)
        if raw is not None:
            try:
                return len(raw)
            except Exception:
                pass

        packet_len = getattr(packet, "packet_len", None)
        if isinstance(packet_len, int):
            return packet_len

        try:
            return len(bytes(packet))
        except Exception:
            return 0

    def drain_usage_deltas(self) -> List[dict]:
        with self._lock:
            rows = []
            for pid, usage in self._delta_usage.items():
                download = int(usage["download"])
                upload = int(usage["upload"])
                total = download + upload
                if total <= 0:
                    continue
                rows.append(
                    {
                        "pid": pid,
                        "process_name": usage["name"],
                        "download_bytes": download,
                        "upload_bytes": upload,
                        "total_bytes": total,
                    }
                )
            self._delta_usage.clear()
        rows.sort(key=lambda x: x["total_bytes"], reverse=True)
        return rows

    def get_top_apps(self, limit: int = 5) -> List[dict]:
        with self._lock:
            rows = []
            for pid, usage in self._total_usage.items():
                download = int(usage["download"])
                upload = int(usage["upload"])
                total = download + upload
                if total <= 0:
                    continue
                rows.append(
                    {
                        "pid": pid,
                        "process_name": usage["name"],
                        "download_bytes": download,
                        "upload_bytes": upload,
                        "total_bytes": total,
                    }
                )
        rows.sort(key=lambda x: x["total_bytes"], reverse=True)
        return rows[: max(0, limit)]

    def get_status(self) -> dict:
        return {
            "enabled": self.enabled,
            "backend": self.backend_name,
            "running": self.running,
            "error": self.error,
        }
