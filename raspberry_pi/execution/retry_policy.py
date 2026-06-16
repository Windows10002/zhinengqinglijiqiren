"""故障重试与异常回退策略。"""

import logging
import time
from collections.abc import Callable
from typing import Any, TypeVar

logger = logging.getLogger("agent.retry")

T = TypeVar("T")


class RetryPolicy:
    """指数退避重试 + 异常回退。"""

    def __init__(self, max_attempts: int = 3, backoff_sec: float = 1.0, backoff_multiplier: float = 2.0):
        self.max_attempts = max_attempts
        self.backoff_sec = backoff_sec
        self.backoff_multiplier = backoff_multiplier

    def execute(
        self,
        func: Callable[..., T],
        *args: Any,
        fallback: Callable[..., T] | None = None,
        **kwargs: Any,
    ) -> T:
        last_exc: Exception | None = None
        delay = self.backoff_sec

        for attempt in range(1, self.max_attempts + 1):
            try:
                return func(*args, **kwargs)
            except Exception as exc:
                last_exc = exc
                logger.warning("执行失败 (尝试 %d/%d): %s", attempt, self.max_attempts, exc)
                if attempt < self.max_attempts:
                    time.sleep(delay)
                    delay *= self.backoff_multiplier

        if fallback is not None:
            logger.warning("所有重试失败，执行回退策略")
            return fallback(*args, **kwargs)

        raise RuntimeError(f"执行失败，已重试 {self.max_attempts} 次") from last_exc
