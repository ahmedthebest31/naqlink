import types

import mdns
from mdns import MdnsAdvertiser, machine_label, service_hostname, zeroconf_available


def test_label_is_stable_and_short(tmp_path):
    first = machine_label(tmp_path)
    second = machine_label(tmp_path)
    assert first == second
    assert first.isalnum()
    assert 6 <= len(first) <= 16


def test_hostname_uses_the_label(tmp_path):
    label = machine_label(tmp_path)
    assert service_hostname(tmp_path) == f"localshare-{label}.local"


def test_unavailable_when_the_package_is_missing(monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "zeroconf", None)
    assert zeroconf_available() is False


def test_advertiser_returns_none_without_zeroconf(monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "zeroconf", None)
    advertiser = MdnsAdvertiser("localshare-test.local", 8000, "192.168.1.5")
    assert advertiser.start() is None
    assert advertiser.url == "http://localshare-test.local:8000"


def test_advertiser_registers_and_stops(monkeypatch):
    calls = {}

    class FakeZeroconf:
        def __init__(self, ip_version=None):
            calls["created"] = True

        def register_service(self, info, allow_name_change=False):
            calls["registered"] = info

        def unregister_service(self, info):
            calls["unregistered"] = info

        def close(self):
            calls["closed"] = True

    class FakeServiceInfo:
        def __init__(
            self, type_, name, addresses=None, port=None, properties=None, server=None
        ):
            self.type = type_
            self.name = name
            self.addresses = addresses
            self.port = port
            self.server = server

    fake = types.SimpleNamespace(
        Zeroconf=FakeZeroconf,
        ServiceInfo=FakeServiceInfo,
        IPVersion=types.SimpleNamespace(V4Only="v4"),
    )
    monkeypatch.setitem(__import__("sys").modules, "zeroconf", fake)

    advertiser = MdnsAdvertiser("localshare-test.local", 8000, "192.168.1.5")
    assert advertiser.start() == "http://localshare-test.local:8000"
    assert calls["registered"].port == 8000
    assert calls["registered"].server == "localshare-test.local."
    advertiser.stop()
    assert calls["closed"] is True
    assert mdns.SERVICE_TYPE in calls["registered"].type
