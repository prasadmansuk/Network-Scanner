<<<<<<< HEAD
#!/usr/bin/env python3
"""
Network Scanner - host discovery, port scanning, banner grabbing.

Standard library only. Works on Windows, Linux and macOS.

ONLY scan networks you own or have explicit written permission to test.

Examples:
    python network_scanner.py 192.168.1.0/24
    python network_scanner.py 192.168.1.10 -p 1-1024
    python network_scanner.py 192.168.1.0/24 -p 22,80,443,8080 --no-ping -o report.json
"""

import argparse
import concurrent.futures
import ipaddress
import json
import platform
import socket
import subprocess
import sys
import time
from datetime import datetime

# Well-known ports -> service names (fallback when the OS lookup fails)
COMMON_SERVICES = {
    21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http",
    110: "pop3", 111: "rpcbind", 135: "msrpc", 139: "netbios-ssn", 143: "imap",
    443: "https", 445: "smb", 465: "smtps", 587: "submission", 993: "imaps",
    995: "pop3s", 1433: "mssql", 1521: "oracle", 3306: "mysql", 3389: "rdp",
    5432: "postgresql", 5900: "vnc", 6379: "redis", 8000: "http-alt",
    8080: "http-proxy", 8443: "https-alt", 27017: "mongodb",
}

# Ports used for a TCP "is anyone home?" probe when ICMP is blocked
DISCOVERY_PORTS = [80, 443, 22, 445, 135, 3389, 8080]

DEFAULT_PORTS = sorted(COMMON_SERVICES)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def parse_ports(spec: str):
    """Parse '22,80,100-200' into a sorted list of ints."""
    ports = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            lo, hi = int(lo), int(hi)
            if lo > hi:
                lo, hi = hi, lo
            ports.update(range(lo, hi + 1))
        else:
            ports.add(int(part))
    bad = [p for p in ports if not 1 <= p <= 65535]
    if bad:
        raise ValueError(f"Invalid port(s): {bad[:5]}")
    return sorted(ports)


def parse_targets(target: str):
    """Accept a single IP, a CIDR block, a range (a.b.c.d-e) or a hostname."""
    target = target.strip()
    try:
        if "/" in target:
            net = ipaddress.ip_network(target, strict=False)
            hosts = list(net.hosts()) or list(net)
            return [str(h) for h in hosts]
        if "-" in target and target.count(".") == 3:
            start_str, end = target.split("-", 1)
            start = ipaddress.ip_address(start_str)
            if "." in end:
                stop = ipaddress.ip_address(end)
            else:  # shorthand: 192.168.1.10-50
                prefix = start_str.rsplit(".", 1)[0]
                stop = ipaddress.ip_address(f"{prefix}.{end}")
            if int(stop) < int(start):
                raise ValueError("range end is before range start")
            return [str(ipaddress.ip_address(i)) for i in range(int(start), int(stop) + 1)]
        return [str(ipaddress.ip_address(target))]
    except ValueError:
        # Not an IP -> try DNS
        try:
            return [socket.gethostbyname(target)]
        except socket.gaierror:
            raise SystemExit(f"[!] Could not understand target: {target}")


def service_name(port: int) -> str:
    if port in COMMON_SERVICES:
        return COMMON_SERVICES[port]
    try:
        return socket.getservbyport(port, "tcp")
    except OSError:
        return "unknown"


# --------------------------------------------------------------------------
# Host discovery
# --------------------------------------------------------------------------
def icmp_ping(ip: str, timeout: float) -> bool:
    """Use the system ping command (no admin rights needed)."""
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", str(int(timeout * 1000)), ip]
    elif system == "darwin":
        cmd = ["ping", "-c", "1", "-W", str(int(timeout * 1000)), ip]
    else:
        cmd = ["ping", "-c", "1", "-W", str(max(1, int(timeout))), ip]
    try:
        result = subprocess.run(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=timeout + 2,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def tcp_probe(ip: str, timeout: float) -> bool:
    """Host is 'up' if any common port answers (open or actively refused)."""
    for port in DISCOVERY_PORTS:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(timeout)
                code = s.connect_ex((ip, port))
                # 0 = open, 111/10061 = connection refused (host is alive)
                if code in (0, 111, 10061):
                    return True
        except OSError:
            continue
    return False


def is_host_up(ip: str, timeout: float, use_ping: bool) -> bool:
    if use_ping and icmp_ping(ip, timeout):
        return True
    return tcp_probe(ip, timeout)


def resolve_hostname(ip: str) -> str:
    try:
        return socket.gethostbyaddr(ip)[0]
    except (socket.herror, socket.gaierror, OSError):
        return ""


# --------------------------------------------------------------------------
# Port scanning + banner grabbing
# --------------------------------------------------------------------------
def grab_banner(sock: socket.socket, ip: str, port: int) -> str:
    """Try to read a service banner; poke HTTP-like ports with a HEAD request."""
    try:
        if port in (80, 8000, 8080, 8443, 443):
            request = f"HEAD / HTTP/1.0\r\nHost: {ip}\r\n\r\n".encode()
            sock.sendall(request)
        data = sock.recv(1024)
        text = data.decode("utf-8", errors="ignore").strip()
        # Keep only the first meaningful line(s)
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not lines:
            return ""
        if lines[0].startswith("HTTP/"):
            server = next((l for l in lines if l.lower().startswith("server:")), "")
            return f"{lines[0]} | {server}" if server else lines[0]
        return lines[0][:100]
    except (socket.timeout, OSError):
        return ""


def scan_port(ip: str, port: int, timeout: float, grab: bool):
    """Return a dict if the port is open, else None."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            if s.connect_ex((ip, port)) != 0:
                return None
            info = {"port": port, "service": service_name(port), "banner": ""}
            if grab:
                info["banner"] = grab_banner(s, ip, port)
            return info
    except OSError:
        return None


def scan_host(ip: str, ports, timeout: float, grab: bool, workers: int):
    open_ports = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(scan_port, ip, p, timeout, grab) for p in ports]
        for fut in concurrent.futures.as_completed(futures):
            res = fut.result()
            if res:
                open_ports.append(res)
    return sorted(open_ports, key=lambda d: d["port"])


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Simple network scanner (host discovery + port scan + banners)."
    )
    ap.add_argument("target", help="IP, CIDR (192.168.1.0/24), range (192.168.1.10-50) or hostname")
    ap.add_argument("-p", "--ports", default=None,
                    help="Ports, e.g. 22,80,443 or 1-1024 (default: common ports)")
    ap.add_argument("-t", "--timeout", type=float, default=1.0, help="Socket timeout in seconds (default 1.0)")
    ap.add_argument("-w", "--workers", type=int, default=100, help="Threads for port scanning (default 100)")
    ap.add_argument("--no-ping", action="store_true", help="Skip ICMP; use TCP probes only for discovery")
    ap.add_argument("--skip-discovery", action="store_true", help="Treat every target as up and scan it")
    ap.add_argument("--no-banner", action="store_true", help="Disable banner grabbing")
    ap.add_argument("-o", "--output", help="Save results to a JSON file")
    args = ap.parse_args()

    try:
        ports = parse_ports(args.ports) if args.ports else DEFAULT_PORTS
    except ValueError as exc:
        sys.exit(f"[!] {exc}")

    targets = parse_targets(args.target)
    if len(targets) > 65536:
        sys.exit("[!] Target range too large (max 65536 hosts).")

    print("=" * 62)
    print(f" Network Scanner | {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f" Targets: {len(targets)} host(s) | Ports per host: {len(ports)}")
    print("=" * 62)
    print("[!] Only scan systems you are authorised to test.\n")

    start = time.time()

    # ---- Phase 1: host discovery ----
    if args.skip_discovery:
        live_hosts = targets
    else:
        print("[*] Discovering live hosts ...")
        live_hosts = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(100, len(targets))) as pool:
            fut_map = {
                pool.submit(is_host_up, ip, args.timeout, not args.no_ping): ip
                for ip in targets
            }
            for fut in concurrent.futures.as_completed(fut_map):
                ip = fut_map[fut]
                if fut.result():
                    live_hosts.append(ip)
                    print(f"    [+] {ip} is up")
        live_hosts.sort(key=lambda x: ipaddress.ip_address(x))
        print(f"[*] {len(live_hosts)} host(s) up.\n")

    # ---- Phase 2: port scan ----
    results = []
    for ip in live_hosts:
        hostname = resolve_hostname(ip)
        label = f"{ip} ({hostname})" if hostname else ip
        print(f"[*] Scanning {label} ...")
        open_ports = scan_host(ip, ports, args.timeout, not args.no_banner, args.workers)
        results.append({"ip": ip, "hostname": hostname, "open_ports": open_ports})

        if open_ports:
            print(f"    {'PORT':<10}{'SERVICE':<16}BANNER")
            for p in open_ports:
                print(f"    {str(p['port']) + '/tcp':<10}{p['service']:<16}{p['banner']}")
        else:
            print("    No open ports found.")
        print()

    elapsed = time.time() - start
    total_open = sum(len(r["open_ports"]) for r in results)
    print("-" * 62)
    print(f" Done: {len(live_hosts)} host(s) up, {total_open} open port(s), {elapsed:.1f}s")
    print("-" * 62)

    if args.output:
        report = {
            "scan_time": datetime.now().isoformat(timespec="seconds"),
            "target": args.target,
            "duration_seconds": round(elapsed, 2),
            "hosts": results,
        }
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(f"[+] Results saved to {args.output}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Scan interrupted by user.")
=======
#!/usr/bin/env python3
"""
Network Scanner - host discovery, port scanning, banner grabbing.

Standard library only. Works on Windows, Linux and macOS.

ONLY scan networks you own or have explicit written permission to test.

Examples:
    python network_scanner.py 192.168.1.0/24
    python network_scanner.py 192.168.1.10 -p 1-1024
    python network_scanner.py 192.168.1.0/24 -p 22,80,443,8080 --no-ping -o report.json
"""

import argparse
import concurrent.futures
import ipaddress
import json
import platform
import socket
import subprocess
import sys
import time
from datetime import datetime

# Well-known ports -> service names (fallback when the OS lookup fails)
COMMON_SERVICES = {
    21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http",
    110: "pop3", 111: "rpcbind", 135: "msrpc", 139: "netbios-ssn", 143: "imap",
    443: "https", 445: "smb", 465: "smtps", 587: "submission", 993: "imaps",
    995: "pop3s", 1433: "mssql", 1521: "oracle", 3306: "mysql", 3389: "rdp",
    5432: "postgresql", 5900: "vnc", 6379: "redis", 8000: "http-alt",
    8080: "http-proxy", 8443: "https-alt", 27017: "mongodb",
}

# Ports used for a TCP "is anyone home?" probe when ICMP is blocked
DISCOVERY_PORTS = [80, 443, 22, 445, 135, 3389, 8080]

DEFAULT_PORTS = sorted(COMMON_SERVICES)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def parse_ports(spec: str):
    """Parse '22,80,100-200' into a sorted list of ints."""
    ports = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            lo, hi = int(lo), int(hi)
            if lo > hi:
                lo, hi = hi, lo
            ports.update(range(lo, hi + 1))
        else:
            ports.add(int(part))
    bad = [p for p in ports if not 1 <= p <= 65535]
    if bad:
        raise ValueError(f"Invalid port(s): {bad[:5]}")
    return sorted(ports)


def parse_targets(target: str):
    """Accept a single IP, a CIDR block, a range (a.b.c.d-e) or a hostname."""
    target = target.strip()
    try:
        if "/" in target:
            net = ipaddress.ip_network(target, strict=False)
            hosts = list(net.hosts()) or list(net)
            return [str(h) for h in hosts]
        if "-" in target and target.count(".") == 3:
            start_str, end = target.split("-", 1)
            start = ipaddress.ip_address(start_str)
            if "." in end:
                stop = ipaddress.ip_address(end)
            else:  # shorthand: 192.168.1.10-50
                prefix = start_str.rsplit(".", 1)[0]
                stop = ipaddress.ip_address(f"{prefix}.{end}")
            if int(stop) < int(start):
                raise ValueError("range end is before range start")
            return [str(ipaddress.ip_address(i)) for i in range(int(start), int(stop) + 1)]
        return [str(ipaddress.ip_address(target))]
    except ValueError:
        # Not an IP -> try DNS
        try:
            return [socket.gethostbyname(target)]
        except socket.gaierror:
            raise SystemExit(f"[!] Could not understand target: {target}")


def service_name(port: int) -> str:
    if port in COMMON_SERVICES:
        return COMMON_SERVICES[port]
    try:
        return socket.getservbyport(port, "tcp")
    except OSError:
        return "unknown"


# --------------------------------------------------------------------------
# Host discovery
# --------------------------------------------------------------------------
def icmp_ping(ip: str, timeout: float) -> bool:
    """Use the system ping command (no admin rights needed)."""
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", str(int(timeout * 1000)), ip]
    elif system == "darwin":
        cmd = ["ping", "-c", "1", "-W", str(int(timeout * 1000)), ip]
    else:
        cmd = ["ping", "-c", "1", "-W", str(max(1, int(timeout))), ip]
    try:
        result = subprocess.run(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=timeout + 2,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def tcp_probe(ip: str, timeout: float) -> bool:
    """Host is 'up' if any common port answers (open or actively refused)."""
    for port in DISCOVERY_PORTS:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(timeout)
                code = s.connect_ex((ip, port))
                # 0 = open, 111/10061 = connection refused (host is alive)
                if code in (0, 111, 10061):
                    return True
        except OSError:
            continue
    return False


def is_host_up(ip: str, timeout: float, use_ping: bool) -> bool:
    if use_ping and icmp_ping(ip, timeout):
        return True
    return tcp_probe(ip, timeout)


def resolve_hostname(ip: str) -> str:
    try:
        return socket.gethostbyaddr(ip)[0]
    except (socket.herror, socket.gaierror, OSError):
        return ""


# --------------------------------------------------------------------------
# Port scanning + banner grabbing
# --------------------------------------------------------------------------
def grab_banner(sock: socket.socket, ip: str, port: int) -> str:
    """Try to read a service banner; poke HTTP-like ports with a HEAD request."""
    try:
        if port in (80, 8000, 8080, 8443, 443):
            request = f"HEAD / HTTP/1.0\r\nHost: {ip}\r\n\r\n".encode()
            sock.sendall(request)
        data = sock.recv(1024)
        text = data.decode("utf-8", errors="ignore").strip()
        # Keep only the first meaningful line(s)
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not lines:
            return ""
        if lines[0].startswith("HTTP/"):
            server = next((l for l in lines if l.lower().startswith("server:")), "")
            return f"{lines[0]} | {server}" if server else lines[0]
        return lines[0][:100]
    except (socket.timeout, OSError):
        return ""


def scan_port(ip: str, port: int, timeout: float, grab: bool):
    """Return a dict if the port is open, else None."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            if s.connect_ex((ip, port)) != 0:
                return None
            info = {"port": port, "service": service_name(port), "banner": ""}
            if grab:
                info["banner"] = grab_banner(s, ip, port)
            return info
    except OSError:
        return None


def scan_host(ip: str, ports, timeout: float, grab: bool, workers: int):
    open_ports = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(scan_port, ip, p, timeout, grab) for p in ports]
        for fut in concurrent.futures.as_completed(futures):
            res = fut.result()
            if res:
                open_ports.append(res)
    return sorted(open_ports, key=lambda d: d["port"])


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Simple network scanner (host discovery + port scan + banners)."
    )
    ap.add_argument("target", help="IP, CIDR (192.168.1.0/24), range (192.168.1.10-50) or hostname")
    ap.add_argument("-p", "--ports", default=None,
                    help="Ports, e.g. 22,80,443 or 1-1024 (default: common ports)")
    ap.add_argument("-t", "--timeout", type=float, default=1.0, help="Socket timeout in seconds (default 1.0)")
    ap.add_argument("-w", "--workers", type=int, default=100, help="Threads for port scanning (default 100)")
    ap.add_argument("--no-ping", action="store_true", help="Skip ICMP; use TCP probes only for discovery")
    ap.add_argument("--skip-discovery", action="store_true", help="Treat every target as up and scan it")
    ap.add_argument("--no-banner", action="store_true", help="Disable banner grabbing")
    ap.add_argument("-o", "--output", help="Save results to a JSON file")
    args = ap.parse_args()

    try:
        ports = parse_ports(args.ports) if args.ports else DEFAULT_PORTS
    except ValueError as exc:
        sys.exit(f"[!] {exc}")

    targets = parse_targets(args.target)
    if len(targets) > 65536:
        sys.exit("[!] Target range too large (max 65536 hosts).")

    print("=" * 62)
    print(f" Network Scanner | {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f" Targets: {len(targets)} host(s) | Ports per host: {len(ports)}")
    print("=" * 62)
    print("[!] Only scan systems you are authorised to test.\n")

    start = time.time()

    # ---- Phase 1: host discovery ----
    if args.skip_discovery:
        live_hosts = targets
    else:
        print("[*] Discovering live hosts ...")
        live_hosts = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(100, len(targets))) as pool:
            fut_map = {
                pool.submit(is_host_up, ip, args.timeout, not args.no_ping): ip
                for ip in targets
            }
            for fut in concurrent.futures.as_completed(fut_map):
                ip = fut_map[fut]
                if fut.result():
                    live_hosts.append(ip)
                    print(f"    [+] {ip} is up")
        live_hosts.sort(key=lambda x: ipaddress.ip_address(x))
        print(f"[*] {len(live_hosts)} host(s) up.\n")

    # ---- Phase 2: port scan ----
    results = []
    for ip in live_hosts:
        hostname = resolve_hostname(ip)
        label = f"{ip} ({hostname})" if hostname else ip
        print(f"[*] Scanning {label} ...")
        open_ports = scan_host(ip, ports, args.timeout, not args.no_banner, args.workers)
        results.append({"ip": ip, "hostname": hostname, "open_ports": open_ports})

        if open_ports:
            print(f"    {'PORT':<10}{'SERVICE':<16}BANNER")
            for p in open_ports:
                print(f"    {str(p['port']) + '/tcp':<10}{p['service']:<16}{p['banner']}")
        else:
            print("    No open ports found.")
        print()

    elapsed = time.time() - start
    total_open = sum(len(r["open_ports"]) for r in results)
    print("-" * 62)
    print(f" Done: {len(live_hosts)} host(s) up, {total_open} open port(s), {elapsed:.1f}s")
    print("-" * 62)

    if args.output:
        report = {
            "scan_time": datetime.now().isoformat(timespec="seconds"),
            "target": args.target,
            "duration_seconds": round(elapsed, 2),
            "hosts": results,
        }
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(f"[+] Results saved to {args.output}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Scan interrupted by user.")
>>>>>>> 09f78be461ebf0005203b5e87ef5cebe6b600896
        sys.exit(1)