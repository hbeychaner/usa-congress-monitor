from __future__ import annotations

import time

import pytest
from redis import Redis
from redis.exceptions import RedisError

from cdm.config.request_rate import RequestRate
from cdm.utils.rate_limiter import SharedTokenBucket


@pytest.fixture
def redis_client() -> Redis:
    client = Redis.from_url("redis://localhost:6390/15")
    try:
        client.ping()
    except RedisError:
        pytest.skip("Redis is not available")
    client.delete("test:rate")
    return client


def test_two_buckets_share_one_budget(redis_client: Redis) -> None:
    rate = RequestRate(fixed_per_hour=3600 * 5)
    first = SharedTokenBucket(redis_client, "test:rate", rate)
    second = SharedTokenBucket(redis_client, "test:rate", rate)
    start = time.monotonic()
    for _ in range(10):
        first.acquire()
        second.acquire()
    # 20 acquires at 5/s with a 5-token burst take about 3s only if the pool is shared.
    assert time.monotonic() - start > 2
    redis_client.delete("test:rate")


def _seconds_for(bucket: SharedTokenBucket, requests: int) -> float:
    start = time.monotonic()
    for _ in range(requests):
        bucket.acquire()
    return time.monotonic() - start


def test_the_stated_allowance_applies_to_every_process(redis_client: Redis) -> None:
    slow = RequestRate(initial_per_hour=3600, share=0.5)
    informed = SharedTokenBucket(redis_client, "test:rate", slow)
    other = SharedTokenBucket(redis_client, "test:rate", slow)
    informed.acquire()
    informed.observe_allowance(3600 * 100)
    assert other.rate_per_hour == 3600 * 50
    # 20 requests take about 19s at the initial rate and 0.4s at 50 per second.
    assert _seconds_for(other, 20) < 3
    redis_client.delete("test:rate")


def test_a_fixed_rate_ignores_the_stated_allowance(redis_client: Redis) -> None:
    bucket = SharedTokenBucket(
        redis_client, "test:rate", RequestRate(fixed_per_hour=3600 * 5)
    )
    bucket.observe_allowance(3600 * 100)
    assert _seconds_for(bucket, 11) > 0.8
    redis_client.delete("test:rate")
