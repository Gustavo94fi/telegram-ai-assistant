"""Per-chat sliding-window rate limiter."""

from bot import RateLimiter


def make_clock(start: float = 0.0):
    state = {"now": start}

    def clock() -> float:
        return state["now"]

    return clock, state


def test_allows_up_to_max_calls():
    clock, _ = make_clock()
    limiter = RateLimiter(max_calls=3, window_s=60, clock=clock)

    assert all(limiter.allow(1) for _ in range(3))
    assert limiter.allow(1) is False


def test_window_expires():
    clock, state = make_clock()
    limiter = RateLimiter(max_calls=2, window_s=60, clock=clock)

    assert limiter.allow(1)
    assert limiter.allow(1)
    assert limiter.allow(1) is False

    state["now"] = 61.0
    assert limiter.allow(1) is True


def test_limits_are_per_chat():
    clock, _ = make_clock()
    limiter = RateLimiter(max_calls=1, window_s=60, clock=clock)

    assert limiter.allow(1)
    assert limiter.allow(1) is False
    assert limiter.allow(2) is True
