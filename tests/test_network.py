import network
from network import (
    LocalAddress,
    get_local_ip,
    is_reachable_from_network,
    is_usable,
    list_ipv4_addresses,
    primary_ipv4,
)


def test_usable_addresses():
    assert is_usable("192.168.1.10")
    assert is_usable("10.0.2.15")
    assert not is_usable("127.0.0.1")
    assert not is_usable("169.254.1.1")
    assert not is_usable("0.0.0.0")
    assert not is_usable("::1")
    assert not is_usable("not-an-address")


def test_primary_ipv4_uses_the_default_route(monkeypatch):
    class FakeSocket:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def settimeout(self, value):
            return None

        def connect(self, target):
            return None

        def getsockname(self):
            return ("10.1.2.3", 50000)

    monkeypatch.setattr(network.socket, "socket", lambda *a, **k: FakeSocket())
    assert primary_ipv4() == "10.1.2.3"


def test_primary_ipv4_ignores_a_loopback_answer(monkeypatch):
    class FakeSocket:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def settimeout(self, value):
            return None

        def connect(self, target):
            return None

        def getsockname(self):
            return ("127.0.0.1", 50000)

    monkeypatch.setattr(network.socket, "socket", lambda *a, **k: FakeSocket())
    assert primary_ipv4() is None


def test_get_local_ip_prefers_the_default_route_over_the_lowest_string(monkeypatch):
    # The old code sorted candidates as strings, so 10.0.2.15 (a VirtualBox NAT
    # address) beat 192.168.1.50 (the real Wi-Fi address).
    monkeypatch.setattr(network, "primary_ipv4", lambda: "192.168.1.50")
    monkeypatch.setattr(
        network,
        "list_ipv4_addresses",
        lambda include_loopback=True: [
            LocalAddress("10.0.2.15", "vboxnet0"),
            LocalAddress("192.168.1.50", "wlan0"),
        ],
    )
    assert get_local_ip() == "192.168.1.50"


def test_get_local_ip_falls_back_to_loopback(monkeypatch):
    monkeypatch.setattr(network, "primary_ipv4", lambda: None)
    monkeypatch.setattr(
        network, "list_ipv4_addresses", lambda include_loopback=False: []
    )
    assert get_local_ip() == "127.0.0.1"


def test_get_local_ip_honours_a_preferred_address(monkeypatch):
    monkeypatch.setattr(network, "primary_ipv4", lambda: "192.168.1.50")
    assert get_local_ip("10.0.0.7") == "10.0.0.7"


def test_list_ipv4_addresses_puts_loopback_last(monkeypatch):
    monkeypatch.setattr(
        network,
        "_interface_addresses",
        lambda: [LocalAddress("127.0.0.1", "lo"), LocalAddress("192.168.0.5", "wlan0")],
    )
    monkeypatch.setattr(network, "_hostname_addresses", list)
    monkeypatch.setattr(network, "primary_ipv4", lambda: "192.168.0.5")
    addresses = [item.address for item in list_ipv4_addresses()]
    assert addresses == ["192.168.0.5", "127.0.0.1"]


def test_is_reachable_from_network(monkeypatch):
    monkeypatch.setattr(
        network, "list_ipv4_addresses", lambda include_loopback=True: []
    )
    assert not is_reachable_from_network()
    monkeypatch.setattr(
        network,
        "list_ipv4_addresses",
        lambda include_loopback=True: [LocalAddress("192.168.0.5")],
    )
    assert is_reachable_from_network()


def held_port():
    """A listening socket on a free port, held the way another program holds it.

    No SO_REUSEADDR here on purpose: on Windows that option is what lets a
    second socket take the same port, so setting it would make the test agree
    with the bug it is meant to catch.
    """
    import socket

    busy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    busy.bind(("127.0.0.1", 0))
    busy.listen(1)
    return busy


def test_a_free_port_is_found_when_the_first_is_taken():
    from network import find_free_port

    with held_port() as busy:
        taken = busy.getsockname()[1]
        found = find_free_port("127.0.0.1", taken)
        assert found is not None
        assert found != taken
        assert taken < found <= taken + 20


def test_find_free_port_gives_up_instead_of_looping():
    from network import find_free_port

    with held_port() as busy:
        assert find_free_port("127.0.0.1", busy.getsockname()[1], tries=1) is None


def test_a_port_held_by_a_listening_program_is_not_free():
    """The bug that made the busy-port warning dead on Windows."""
    from network import probe_bind

    with held_port() as busy:
        error = probe_bind("127.0.0.1", busy.getsockname()[1])
    assert error is not None


def test_the_probe_asks_for_the_option_that_means_what_we_want():
    import socket

    from network import probe_socket_options

    # POSIX: reuse only skips TIME_WAIT, a live listener still blocks the bind.
    assert probe_socket_options("posix") == [(socket.SOL_SOCKET, socket.SO_REUSEADDR)]
    # Windows: reuse means "share the port", exclusive means "nobody else has it".
    options = probe_socket_options("nt")
    assert (socket.SOL_SOCKET, socket.SO_REUSEADDR) not in options
    exclusive = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
    assert options == ([] if exclusive is None else [(socket.SOL_SOCKET, exclusive)])
