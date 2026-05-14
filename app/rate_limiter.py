import time
from dataclasses import dataclass
from fastapi import HTTPException, Request


@dataclass
class TokenBucket:
    capacity: int
    refill_rate: float
    tokens: float
    last_refill: float

    def allow(self) -> bool:
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        self.last_refill = now

        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False


BUCKETS: dict[str, TokenBucket] = {}


async def rate_limit(request: Request):
    # Demo setting: 5 requests per 10 seconds per client.
    client = request.client.host if request.client else "unknown"
    bucket = BUCKETS.get(client)

    if bucket is None:
        bucket = TokenBucket(
            capacity=5,
            refill_rate=0.5,
            tokens=5,
            last_refill=time.monotonic(),
        )
        BUCKETS[client] = bucket

    if not bucket.allow():
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
