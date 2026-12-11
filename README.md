<<<<<<< HEAD
# Ethical Cybersecurity Lab

A collection of cybersecurity learning projects for education and authorized
testing. Only run tools on networks and systems you own or have permission to
test.

## Local Network Scanner

[`network_scanner.py`](network_scanner.py) discovers devices that respond to
ping on the current computer's private IPv4 `/24` network. It detects the
private IPv4 address selected for the default network route, builds that
network, and pings the other host addresses concurrently.

The scanner uses only the Python standard library and requires the system
`ping` command. It uses platform-specific ping arguments for Windows and
non-Windows systems; availability and behavior can vary by platform.

### Run

Requires Python 3. Run from this directory:

```powershell
python network_scanner.py
```
# Scan common ports
python network_scanner.py 192.168.1.10

# Scan selected ports
python network_scanner.py 192.168.1.0/24 -p 22,80,443,8080

# Scan a small IP range
python network_scanner.py 192.168.1.10-50 -p 1-1024

# Save the report
python network_scanner.py 192.168.1.0/24 -o report.json

# Show all options
python network_scanner.py --help

The script has no command-line options. It prints the detected local address,
the `/24` network, and the devices that responded. If no other devices respond,
it reports that no hosts were found.

### How it works

1. Determines the IPv4 address chosen for the default network route using a
   UDP socket.
2. Checks that the detected address is private, not loopback, and not
   link-local.
3. Creates the corresponding `/24` IPv4 network and excludes the scanner's
   own address.
4. Runs one system ping per remaining host, using up to 32 worker threads.

On Windows it runs `ping -n 1 -w 700`; on other systems it runs
`ping -c 1 -W 1`. Hosts are listed only when the ping command exits
successfully. Scan setup and subprocess errors are reported, and the program
returns a nonzero exit status if scanning fails.

See [LOCAL_NETWORK_SCANNER.md](LOCAL_NETWORK_SCANNER.md) for details and
limitations.
=======
<div align="center">

# 🔍 Python Network Scanner

**A fast, lightweight, dependency-free network scanner for host discovery, port scanning, and service identification.**

![Python](https://img.shields.io/badge/python-3.7%2B-blue?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

</div>

---

## 📑 Table of Contents

- [About the Project](#-about-the-project)
- [Features](#-features)
- [Getting Started](#-getting-started)
- [Usage](#-usage)
- [Examples](#-examples)
- [Sample Output](#-sample-output)
- [How It Works](#-how-it-works)
- [Project Structure](#-project-structure)
- [Limitations](#-limitations)
- [Troubleshooting](#-troubleshooting)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)
- [License](#-license)
- [Disclaimer](#%EF%B8%8F-disclaimer)

---

## 📖 About the Project

A network scanner is a core tool in cybersecurity. It maps which devices are present on a network and which services they expose. This project is a compact scanner written in pure Python that:

1. Systematically scans IP ranges
2. Identifies which hosts are active
3. Discovers open TCP ports on those hosts
4. Gathers information about the services running on them

It is ideal for learning how tools like Nmap work under the hood, for auditing your own home or lab network, and as a base for building more advanced security tooling.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🎯 **Flexible targets** | Single IP, hostname, CIDR block, or IP range |
| 📡 **Host discovery** | ICMP ping with automatic TCP-probe fallback |
| ⚡ **Multithreaded scanning** | Fast concurrent TCP connect scans |
| 🏷️ **Service identification** | Maps open ports to service names (ssh, http, mysql, ...) |
| 🪧 **Banner grabbing** | Reads service banners and HTTP `Server` headers |
| 🌐 **Reverse DNS** | Resolves hostnames for live hosts |
| 💾 **JSON export** | Save results for reports or further processing |
| 🖥️ **Cross-platform** | Windows, Linux, and macOS |
| 📦 **Zero dependencies** | Python standard library only |

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.7 or newer**: check with `python --version`
- No third-party packages required

### Installation

```bash
# Clone the repository
git clone https://github.com/<your-username>/network-scanner.git

# Move into the project folder
cd network-scanner

# Verify it works
python network_scanner.py --help
```

You can also download `network_scanner.py` directly and run it.

---

## 💻 Usage

```bash
python network_scanner.py <target> [options]
```

### Target formats

| Format | Example |
|---|---|
| Single IP | `192.168.1.10` |
| Hostname | `server.example.com` |
| CIDR block | `192.168.1.0/24` |
| Short range | `192.168.1.10-50` |
| Full range | `192.168.1.10-192.168.1.50` |

### Options

| Option | Description | Default |
|---|---|---|
| `-p`, `--ports` | Ports to scan, e.g. `22,80,443` or `1-1024` | 28 common ports |
| `-t`, `--timeout` | Socket timeout in seconds | `1.0` |
| `-w`, `--workers` | Number of scanning threads | `100` |
| `--no-ping` | Skip ICMP; use TCP probes for discovery | off |
| `--skip-discovery` | Treat every target as up and scan it | off |
| `--no-banner` | Disable banner grabbing | off |
| `-o`, `--output` | Save results to a JSON file | none |
| `-h`, `--help` | Show help and exit | n/a |

---

## 🧪 Examples

**Scan an entire subnet on common ports**
```bash
python network_scanner.py 192.168.1.0/24
```

**Scan a single host on ports 1-1024**
```bash
python network_scanner.py 192.168.1.10 -p 1-1024
```

**Scan specific ports, use TCP-only discovery, and save a JSON report**
```bash
python network_scanner.py 192.168.1.0/24 -p 22,80,443,8080 --no-ping -o report.json
```

**Scan a host that blocks ping, with a longer timeout**
```bash
python network_scanner.py 10.0.0.5 --skip-discovery -t 2
```

**Scan an IP range quickly without banners**
```bash
python network_scanner.py 192.168.1.10-50 --no-banner -w 200
```

---

## 📺 Sample Output

```text
==============================================================
 Network Scanner | 2026-12-10 11:30:02
 Targets: 254 host(s) | Ports per host: 28
==============================================================
[!] Only scan systems you are authorised to test.

[*] Discovering live hosts ...
    [+] 192.168.1.1 is up
    [+] 192.168.1.10 is up
[*] 2 host(s) up.

[*] Scanning 192.168.1.10 (server.local) ...
    PORT      SERVICE         BANNER
    22/tcp    ssh             SSH-2.0-OpenSSH_9.2
    80/tcp    http            HTTP/1.0 200 OK | Server: nginx

--------------------------------------------------------------
 Done: 2 host(s) up, 2 open port(s), 6.4s
--------------------------------------------------------------
```

<details>
<summary><b>JSON report format</b> (click to expand)</summary>

```json
{
  "scan_time": "2026-12-10T11:30:08",
  "target": "192.168.1.0/24",
  "duration_seconds": 6.4,
  "hosts": [
    {
      "ip": "192.168.1.10",
      "hostname": "server.local",
      "open_ports": [
        { "port": 22, "service": "ssh", "banner": "SSH-2.0-OpenSSH_9.2" },
        { "port": 80, "service": "http", "banner": "HTTP/1.0 200 OK | Server: nginx" }
      ]
    }
  ]
}
```

</details>

---

## ⚙️ How It Works

```text
  Target input ──► Expand to IP list ──► Host discovery ──► Port scan ──► Banner grab ──► Report
  (CIDR/range)     (ipaddress module)    (ICMP, then TCP)   (threads)     (service info)   (console/JSON)
```

1. **Parse targets.** The `ipaddress` module expands CIDR blocks and ranges into individual addresses.
2. **Discover hosts.** Each IP gets an ICMP ping through the system `ping` command. If that fails, the scanner tries TCP connections to common ports. A *refused* connection still proves the host is alive.
3. **Scan ports.** A `ThreadPoolExecutor` runs `socket.connect_ex()` against each port in parallel. A return value of `0` means the port is open.
4. **Identify services.** Open ports are matched against a built-in table, then the operating system's service database.
5. **Grab banners.** The scanner reads any greeting the service sends. For web ports it sends an HTTP `HEAD` request first.
6. **Report.** Results print to the console and can be exported to JSON.

---

## 📁 Project Structure

```text
network-scanner/
├── network_scanner.py   # Main scanner script
└── README.md            # Project documentation
```

---

## ⚠️ Limitations

- TCP connect scanning only (no SYN, UDP, or stealth scans)
- IPv4 only
- HTTPS ports (such as 443) will usually show no banner, because the scanner does not negotiate TLS
- Firewalls and IDS/IPS systems can block or detect connect scans
- Results are a snapshot in time, since hosts and services change

---

## 🛠️ Troubleshooting

| Problem | Solution |
|---|---|
| No hosts found, but you know they exist | Try `--no-ping`, or `--skip-discovery` if hosts block all probes |
| Scan is very slow | Lower the timeout (`-t 0.5`) or scan fewer ports |
| "Too many open files" errors | Lower the thread count, e.g. `-w 50` |
| Open ports being missed on slow links | Raise the timeout, e.g. `-t 3` |
| `ping` not found | Install `iputils-ping` (Linux) or use `--no-ping` |

---

## 🗺️ Roadmap

- [x] Host discovery (ICMP + TCP)
- [x] Multithreaded TCP port scanning
- [x] Service identification and banner grabbing
- [x] JSON export
- [ ] UDP scanning (DNS, SNMP)
- [ ] ARP scan with MAC vendor lookup (via `scapy`)
- [ ] OS fingerprinting (TTL and TCP window analysis)
- [ ] TLS banner and certificate grabbing
- [ ] CVE lookup from service banners
- [ ] IPv6 support
- [ ] HTML reports, GUI (Tkinter), or web dashboard (Flask)

---

## 🤝 Contributing

Contributions are welcome.

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m "Add my feature"`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

Please keep the code readable, add comments where logic is not obvious, and avoid adding third-party dependencies unless they are optional.

---

## 📄 License

Distributed under the **MIT License**. See the `LICENSE` file for details.

---

## ⚖️ Disclaimer

This tool is intended for **educational purposes and authorized security testing only**. Only scan networks and devices that you own or have **explicit written permission** to test. Unauthorized scanning may violate laws and policies in your country or organization. The author assumes no liability for misuse or damage caused by this tool.

---

<div align="center">

Made with 🐍 Python

</div>
>>>>>>> 09f78be461ebf0005203b5e87ef5cebe6b600896
