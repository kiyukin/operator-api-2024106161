import json
import logging
import sys
import time
from typing import List

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.rate_limiter import BUCKETS, rate_limit
from app.schemas import OperationRequest, OperationResponse, RetryRequest


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log = {
            "level": record.levelname,
            "message": record.getMessage(),
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
        }
        if hasattr(record, "extra_data"):
            log.update(record.extra_data)
        return json.dumps(log, ensure_ascii=False)


logger = logging.getLogger("operator_api")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
logger.handlers.clear()
logger.addHandler(handler)

app = FastAPI(title="Operator API", version="1.0.0")

IDEMPOTENCY_STORE: dict[str, dict] = {}
RETRY_ATTEMPTS: dict[str, int] = {}


@app.middleware("http")
async def structured_logging(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    process_time_ms = round((time.perf_counter() - start) * 1000, 2)

    logger.info(
        "request_completed",
        extra={
            "extra_data": {
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "process_time_ms": process_time_ms,
            }
        },
    )
    return response


def calculate(req: OperationRequest) -> OperationResponse:
    if req.op == "add":
        result = req.a + req.b
    elif req.op == "sub":
        result = req.a - req.b
    elif req.op == "mul":
        result = req.a * req.b
    elif req.op == "div":
        if req.b == 0:
            raise HTTPException(status_code=400, detail="Division by zero")
        result = req.a / req.b
    else:
        raise HTTPException(status_code=400, detail="Unsupported operation")

    return OperationResponse(a=req.a, b=req.b, op=req.op, result=result)


@app.post("/operate", response_model=OperationResponse, dependencies=[Depends(rate_limit)])
async def operate(
    req: OperationRequest,
    x_idempotency_key: str | None = Header(default=None),
):
    if x_idempotency_key and x_idempotency_key in IDEMPOTENCY_STORE:
        return IDEMPOTENCY_STORE[x_idempotency_key]

    response = calculate(req).model_dump()

    if x_idempotency_key:
        IDEMPOTENCY_STORE[x_idempotency_key] = response

    return response


@app.post("/operate/batch", response_model=List[OperationResponse], dependencies=[Depends(rate_limit)])
async def operate_batch(items: List[OperationRequest]):
    # One batch request handles many operations at once.
    return [calculate(item) for item in items]


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.1, min=0.1, max=1),
    retry=retry_if_exception_type(RuntimeError),
    reraise=True,
)
def unstable_operation(request_id: str, fail_times: int):
    current_attempt = RETRY_ATTEMPTS.get(request_id, 0) + 1
    RETRY_ATTEMPTS[request_id] = current_attempt

    if current_attempt <= fail_times:
        logger.info(
            "retry_needed",
            extra={
                "extra_data": {
                    "request_id": request_id,
                    "attempt": current_attempt,
                    "reason": "temporary_error",
                }
            },
        )
        raise RuntimeError("Temporary error")

    return {"request_id": request_id, "status": "success", "attempts": current_attempt}


@app.post("/retry-demo", dependencies=[Depends(rate_limit)])
async def retry_demo(req: RetryRequest):
    try:
        return unstable_operation(req.request_id, req.fail_times)
    except RuntimeError:
        raise HTTPException(status_code=503, detail="Retry failed after 3 attempts")


@app.post("/__test__/reset")
async def reset_state():
    BUCKETS.clear()
    IDEMPOTENCY_STORE.clear()
    RETRY_ATTEMPTS.clear()
    return {"status": "reset"}
