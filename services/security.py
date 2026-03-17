from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

from redis import Redis


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    remaining: int
    reset_in_seconds: int


def rate_limit_fixed_window(
    *,
    redis: Redis,
    key: str,
    limit: int,
    window_seconds: int,
    now: Optional[int] = None,
) -> RateLimitResult:
    """
    固定窗口限流（简单可靠，适合 demo/线上基础防刷）：
    - window_seconds 内最多 limit 次
    - 通过 Redis INCR + EXPIRE 实现
    """
    ts = int(time.time()) if now is None else int(now)
    window_id = ts // window_seconds
    redis_key = f"rl:{key}:{window_seconds}:{window_id}"

    count = int(redis.incr(redis_key))
    if count == 1:
        redis.expire(redis_key, window_seconds)

    ttl = int(redis.ttl(redis_key))
    ttl = ttl if ttl >= 0 else window_seconds

    remaining = max(0, limit - count)
    allowed = count <= limit
    return RateLimitResult(allowed=allowed, remaining=remaining, reset_in_seconds=ttl)

