from pydantic import BaseModel, Field
from typing import Literal


class OperationRequest(BaseModel):
    a: float
    b: float
    op: Literal["add", "sub", "mul", "div"] = Field(
        ..., description="Operation type"
    )


class OperationResponse(BaseModel):
    a: float
    b: float
    op: str
    result: float


class RetryRequest(BaseModel):
    request_id: str = "demo"
    fail_times: int = 2
