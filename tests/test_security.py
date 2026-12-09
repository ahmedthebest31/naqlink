import pytest

from security import (
    LoginThrottle,
    csrf_token_is_valid,
    ensure_csrf_token,
    hash_password,
    verify_password,
)


def test_hash_is_verifiable():
    stored = hash_password("correct horse battery staple")
    assert stored.startswith("scrypt$")
    assert verify_password("correct horse battery staple", stored)


def test_wrong_password_is_rejected():
    stored = hash_password("secret")
    assert not verify_password("Secret", stored)
    assert not verify_password("", stored)


def test_same_password_hashes_differently():
    assert hash_password("secret") != hash_password("secret")


def test_missing_or_broken_hash_is_rejected():
    assert not verify_password("secret", None)
    assert not verify_password("secret", "")
    assert not verify_password("secret", "bcrypt$whatever")
    assert not verify_password("secret", "scrypt$notanumber$8$1$c2FsdA==$aGFzaA==")


def test_plaintext_is_never_compared():
    # The stored value must not be the password itself.
    stored = hash_password("hunter2")
    assert "hunter2" not in stored


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_throttle_locks_after_max_failures():
    clock = FakeClock()
    throttle = LoginThrottle(max_failures=3, lockout_seconds=30, clock=clock)
    assert throttle.locked_for("1.2.3.4") == 0
    assert throttle.record_failure("1.2.3.4") == 0
    assert throttle.record_failure("1.2.3.4") == 0
    assert throttle.record_failure("1.2.3.4") == 30
    assert throttle.locked_for("1.2.3.4") == pytest.approx(30)


def test_throttle_lockout_expires():
    clock = FakeClock()
    throttle = LoginThrottle(max_failures=2, lockout_seconds=10, clock=clock)
    throttle.record_failure("ip")
    throttle.record_failure("ip")
    clock.now += 11
    assert throttle.locked_for("ip") == 0


def test_throttle_escalates_and_caps():
    clock = FakeClock()
    throttle = LoginThrottle(
        max_failures=1, lockout_seconds=10, max_lockout_seconds=25, clock=clock
    )
    assert throttle.record_failure("ip") == 10
    clock.now += 11
    assert throttle.record_failure("ip") == 20
    clock.now += 21
    assert throttle.record_failure("ip") == 25


def test_throttle_is_per_client():
    throttle = LoginThrottle(max_failures=1, lockout_seconds=10, clock=FakeClock())
    throttle.record_failure("a")
    assert throttle.locked_for("a") > 0
    assert throttle.locked_for("b") == 0


def test_success_clears_failures():
    throttle = LoginThrottle(max_failures=2, lockout_seconds=10, clock=FakeClock())
    throttle.record_failure("ip")
    throttle.record_success("ip")
    assert throttle.record_failure("ip") == 0


def test_prune_drops_stale_clients():
    clock = FakeClock()
    throttle = LoginThrottle(max_failures=1, lockout_seconds=5, clock=clock)
    throttle.record_failure("ip")
    clock.now += 5000
    throttle.prune()
    assert throttle.locked_for("ip") == 0


def test_csrf_token_round_trip():
    session = {}
    token = ensure_csrf_token(session)
    assert token
    assert ensure_csrf_token(session) == token
    assert csrf_token_is_valid(session, token)
    assert not csrf_token_is_valid(session, "other")
    assert not csrf_token_is_valid(session, None)
    assert not csrf_token_is_valid({}, token)
