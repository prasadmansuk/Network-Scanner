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
