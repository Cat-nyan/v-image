from __future__ import annotations

import os
import time
from typing import Optional

from redis import Redis


def cleanup_user_images(
    *,
    base_dir: str,
    ttl_seconds: int,
    redis: Optional[Redis] = None,
    lock_key: str = "lock:cleanup:user_images",
    lock_ttl_seconds: int = 60,
) -> int:
    """
    清理 static/user_images 下超过 ttl_seconds 的文件。
    - 使用 Redis 锁避免多进程/多请求重复清理（若提供 redis）
    - 返回删除的文件数
    """
    if ttl_seconds <= 0:
        return 0

    if redis is not None:
        # SET NX EX
        acquired = redis.set(lock_key, "1", nx=True, ex=lock_ttl_seconds)
        if not acquired:
            return 0

    deleted = 0
    now = time.time()
    dir_path = os.path.join(base_dir, "static", "user_images")
    if not os.path.isdir(dir_path):
        return 0

    for name in os.listdir(dir_path):
        path = os.path.join(dir_path, name)
        try:
            if not os.path.isfile(path):
                continue
            st = os.stat(path)
            age = now - st.st_mtime
            if age >= ttl_seconds:
                os.remove(path)
                deleted += 1
        except Exception:
            # 清理失败不影响主流程
            continue

    return deleted

