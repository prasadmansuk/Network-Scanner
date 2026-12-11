<<<<<<< HEAD
# Local Network Scanner

This project detects devices that respond to ping on the current computer's
private IPv4 `/24` network. It is implemented in
[`network_scanner.py`](network_scanner.py) and requires only Python 3's
standard library.

Only run it on a network you own or are authorized to inspect.

## Run

From the project directory:

```powershell
python network_scanner.py
```

The script accepts no options or target arguments. It automatically detects
the IPv4 address selected for the default network route, then scans the
corresponding `/24` network.

## Discovery behavior

The scanner uses a UDP socket connected to `192.0.2.1:9` to determine the local
IPv4 address selected for the default network route. It does not send data to
that address. The detected address must be private and cannot be loopback or
link-local; otherwise, scanning fails with an error.

It creates the `/24` network containing that address, excludes the local
address, and sends one ping to every other usable host address. Up to 32
addresses are checked concurrently.

- Windows: `ping -n 1 -w 700 <address>`
- Other platforms: `ping -c 1 -W 1 <address>`

A host is reported only if its ping command returns success. Firewalls,
network configuration, or disabled ICMP responses may cause an active device
not to appear in the results.

## Output and errors

On success, the program prints the detected local address, network, and
addresses that responded. If none respond, it prints that no other devices
responded.

Errors from address detection or ping subprocesses are printed as a scan
failure, and the program exits with status 1. There is no built-in test
command.

## Limitations

- Scans only the detected IPv4 `/24`; the network size cannot be configured.
- Uses ICMP ping only; it does not scan TCP or UDP ports or grab banners.
- Does not scan IPv6 networks.
- A device that blocks or ignores ping may not be discovered.
- Requires the system `ping` command to be available.
=======
# Local Network Scanner

This project detects devices that respond to ping on the current computer's
private IPv4 `/24` network. It is implemented in
[`network_scanner.py`](network_scanner.py) and requires only Python 3's
standard library.

Only run it on a network you own or are authorized to inspect.

## Run

From the project directory:

```powershell
python network_scanner.py
```

The script accepts no options or target arguments. It automatically detects
the IPv4 address selected for the default network route, then scans the
corresponding `/24` network.

## Discovery behavior

The scanner uses a UDP socket connected to `192.0.2.1:9` to determine the local
IPv4 address selected for the default network route. It does not send data to
that address. The detected address must be private and cannot be loopback or
link-local; otherwise, scanning fails with an error.

It creates the `/24` network containing that address, excludes the local
address, and sends one ping to every other usable host address. Up to 32
addresses are checked concurrently.

- Windows: `ping -n 1 -w 700 <address>`
- Other platforms: `ping -c 1 -W 1 <address>`

A host is reported only if its ping command returns success. Firewalls,
network configuration, or disabled ICMP responses may cause an active device
not to appear in the results.

## Output and errors

On success, the program prints the detected local address, network, and
addresses that responded. If none respond, it prints that no other devices
responded.

Errors from address detection or ping subprocesses are printed as a scan
failure, and the program exits with status 1. There is no built-in test
command.

## Limitations

- Scans only the detected IPv4 `/24`; the network size cannot be configured.
- Uses ICMP ping only; it does not scan TCP or UDP ports or grab banners.
- Does not scan IPv6 networks.
- A device that blocks or ignores ping may not be discovered.
- Requires the system `ping` command to be available.
>>>>>>> 09f78be461ebf0005203b5e87ef5cebe6b600896
