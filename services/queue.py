import os
from redis import Redis
from rq import Queue
from config import setting


def get_redis() -> Redis:
    return Redis.from_url(setting.REDIS_URL)


def get_queue(name: str = "image") -> Queue:
    return Queue(name, connection=get_redis(), default_timeout=300)
