"""Local network address discovery."""

from __future__ import annotations

import ipaddress
import os
import socket
from dataclasses import dataclass

LOOPBACK = "127.0.0.1"
WILDCARD = "0.0.0.0"
DEFAULT_ROUTE_PROBES = ("8.8.8.8", "1.1.1.1", "192.0.2.1")


@dataclass(frozen=True)
class LocalAddress:
    """One IPv4 address of this machine."""

    address: str
    interface: str = ""

    @property
    def is_loopback(self) -> bool:
        return ipaddress.ip_address(self.address).is_loopback


def is_usable(address: str) -> bool:
    """True for a routable IPv4 address a phone could reach."""
    try:
        parsed = ipaddress.ip_address(address)
    except ValueError:
        return False
    return (
        parsed.version == 4
        and not parsed.is_loopback
        and not parsed.is_link_local
        and not parsed.is_multicast
        and not parsed.is_unspecified
    )


def primary_ipv4() -> str | None:
    """The address of the interface that carries the default route.

    A UDP socket connect() sends nothing; it only asks the kernel which local
    address it would use, which is exactly the interface the phone can reach.
    """
    for probe in DEFAULT_ROUTE_PROBES:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.settimeout(0.5)
                sock.connect((probe, 53))
                address = sock.getsockname()[0]
        except OSError:
            continue
        if is_usable(address):
            return address
    return None


def _interface_addresses() -> list[LocalAddress]:
    """Enumerate interface addresses where the platform allows it (POSIX)."""
    found: list[LocalAddress] = []
    try:
        import fcntl
        import struct

        names = [name for _, name in socket.if_nameindex()]
    except ImportError, OSError, AttributeError:
        return found

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        for name in names:
            try:
                packed = fcntl.ioctl(
                    sock.fileno(),
                    0x8915,
                    struct.pack("256s", name.encode("utf-8")[:15]),
                )
                found.append(LocalAddress(socket.inet_ntoa(packed[20:24]), name))
            except OSError:
                continue
    finally:
        sock.close()
    return found


def _hostname_addresses() -> list[str]:
    addresses: list[str] = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            addresses.append(info[4][0])
    except OSError:
        pass
    return addresses


def list_ipv4_addresses(include_loopback: bool = True) -> list[LocalAddress]:
    """Every IPv4 address this machine has, usable ones first."""
    seen: dict[str, LocalAddress] = {}
    for item in _interface_addresses():
        seen.setdefault(item.address, item)
    for address in _hostname_addresses():
        seen.setdefault(address, LocalAddress(address))
    primary = primary_ipv4()
    if primary:
        seen.setdefault(primary, LocalAddress(primary))

    result = [
        item
        for item in seen.values()
        if is_usable(item.address) or (include_loopback and item.is_loopback)
    ]
    result.sort(key=lambda item: (item.is_loopback, item.address))
    return result


def get_local_ip(preferred: str | None = None) -> str:
    """The address to put in the share URL, or loopback when nothing is reachable."""
    if preferred and preferred not in (WILDCARD, ""):
        return preferred
    primary = primary_ipv4()
    if primary:
        return primary
    for item in list_ipv4_addresses(include_loopback=False):
        return item.address
    return LOOPBACK


def is_reachable_from_network() -> bool:
    """False when the only address we have is loopback."""
    return any(
        not item.is_loopback for item in list_ipv4_addresses(include_loopback=False)
    )


def probe_socket_options(os_name: str | None = None) -> list[tuple[int, int]]:
    """The socket options a probe needs to answer "is this port free?" honestly.

    On POSIX, SO_REUSEADDR only means "do not wait for a socket the kernel is
    still holding in TIME_WAIT", so a probe that sets it still fails while
    another program is listening. Windows gives the same name the opposite
    meaning: a socket that asks for it may bind a port another program is
    listening on, so a probe with it reports a busy port as free, the program
    starts, and the bind then fails or the two programs share the traffic.
    Windows has SO_EXCLUSIVEADDRUSE for the meaning we want: the bind fails if
    anyone else holds the port, which is the answer POSIX gives us for free.
    """
    name = os.name if os_name is None else os_name
    if name != "nt":
        return [(socket.SOL_SOCKET, socket.SO_REUSEADDR)]
    exclusive = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
    return [] if exclusive is None else [(socket.SOL_SOCKET, exclusive)]


def probe_bind(host: str, port: int) -> OSError | None:
    """Try to take host:port the way the server would.

    Returns the error the bind raised, or None when the address is free. The
    socket is always closed, so a probe never holds the port it just tested.
    """
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        for level, option in probe_socket_options():
            probe.setsockopt(level, option, 1)
        probe.bind((host, port))
    except OSError as error:
        return error
    finally:
        probe.close()
    return None


def find_free_port(host: str, start: int, tries: int = 20) -> int | None:
    """The first port at or after `start` that this machine can bind.

    A share that refuses to start because something else holds 8000 is a poor
    experience when 8001 is sitting there free.
    """
    for port in range(start, min(start + tries, 65536)):
        if probe_bind(host, port) is None:
            return port
    return None
