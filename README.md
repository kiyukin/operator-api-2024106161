cd ~/operator-api-template

cat > README.md <<'EOF'
# FastAPI Rate Limiter Assignment

Python과 FastAPI를 사용하여 만든 간단한 연산 API입니다.  
이 프로젝트는 Rate Limiter를 직접 구현하고, 실행 결과와 테스트 방법을 포함합니다.

---

## 1. 코드

### 프로젝트 구조

```text
operator-api-template/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── rate_limiter.py
│   └── schemas.py
├── tests/
│   └── test_api.py
├── requirements.txt
└── README.md
```
### 주요 코드 설명
```text
app/rate_limiter.py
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

위 코드는 Token Bucket 방식의 Rate Limiter입니다.
요청이 들어올 때마다 토큰이 있는지 확인하고, 토큰이 있으면 요청을 허용합니다.
토큰이 없으면 요청을 거부하고 429 Rate limit exceeded를 반환합니다.

app/main.py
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

/operate 엔드포인트는 두 숫자와 연산자를 받아 계산 결과를 반환합니다.
또한 X-Idempotency-Key 헤더를 사용하여 같은 요청이 중복 처리되지 않도록 했습니다.
```
## 2. 실행 방법
### 가상환경 생성 및 실행
```text
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```
### 서버 실행
```text
python -m uvicorn app.main:app --reload

서버가 실행되면 다음 주소에서 API 문서를 확인할 수 있습니다.

http://127.0.0.1:8000/docs
```
## 3. 실행 결과 - Rate Limit

### Rate Limit 설정은 다음과 같습니다.
```text
5 requests / 10 seconds / client

즉, 같은 클라이언트가 짧은 시간 안에 5번까지는 요청할 수 있고,
6번째 요청부터는 429 에러가 발생합니다.
```
### 테스트 명령어
```text
for i in {1..6}; do
  curl -i -X POST "http://127.0.0.1:8000/operate" \
    -H "Content-Type: application/json" \
    -d '{"a":1,"b":1,"op":"add"}'
  echo ""
done
실행 결과 예시
HTTP/1.1 200 OK
{"a":1.0,"b":1.0,"op":"add","result":2.0}

HTTP/1.1 200 OK
{"a":1.0,"b":1.0,"op":"add","result":2.0}

HTTP/1.1 200 OK
{"a":1.0,"b":1.0,"op":"add","result":2.0}

HTTP/1.1 200 OK
{"a":1.0,"b":1.0,"op":"add","result":2.0}

HTTP/1.1 200 OK
{"a":1.0,"b":1.0,"op":"add","result":2.0}

HTTP/1.1 429 Too Many Requests
{"detail":"Rate limit exceeded"}
```
## 4. 선택한 알고리즘

```text
선택한 알고리즘은 Token Bucket Algorithm입니다.
```
### Token Bucket을 선택한 이유
```text
Token Bucket은 API Rate Limiting에서 자주 사용하는 알고리즘입니다.
일정 시간마다 버킷에 토큰이 채워지고, 요청 하나가 들어올 때마다 토큰 하나를 사용합니다.

이 방식의 장점은 다음과 같습니다.

구현이 비교적 단순합니다.
일정량의 짧은 burst traffic을 허용할 수 있습니다.
요청 제한을 직관적으로 관리할 수 있습니다.
API 서버의 과부하를 방지할 수 있습니다.
```
### 동작 방식
```text
1. 클라이언트별로 Token Bucket을 생성한다.
2. 처음에는 5개의 토큰을 가진다.
3. 요청이 들어오면 토큰이 1개 차감된다.
4. 시간이 지나면 refill_rate에 따라 토큰이 다시 채워진다.
5. 토큰이 없으면 요청을 거부하고 429 에러를 반환한다.

이 프로젝트에서는 다음과 같이 설정했습니다.

capacity = 5
refill_rate = 0.5 tokens / second

즉, 최대 5개의 요청을 즉시 처리할 수 있고,
초당 0.5개씩 토큰이 다시 채워집니다.
```
## 5. 아키텍처
### 전체 구조
```text
Client
  |
  | HTTP Request
  v
FastAPI Application
  |
  | Middleware
  | - Structured JSON Logging
  |
  v
Rate Limiter Dependency
  |
  | Token Bucket Check
  |
  |-- allowed --> API Endpoint
  |                |
  |                v
  |              Operation Logic
  |                |
  |                v
  |              JSON Response
  |
  |-- rejected --> 429 Too Many Requests
```
### 주요 구성 요소
```text
| 구성 요소              | 설명                       |
| ------------------ | ------------------------ |
| Client             | API를 호출하는 사용자 또는 프로그램    |
| FastAPI            | API 서버 프레임워크             |
| Rate Limiter       | 클라이언트별 요청 횟수를 제한         |
| Token Bucket       | Rate Limit을 구현한 알고리즘     |
| Operation Endpoint | add, sub, mul, div 연산 처리 |
| Batch Endpoint     | 여러 연산을 한 번에 처리           |
| Idempotency Store  | 같은 요청이 중복 처리되지 않도록 저장    |
| Structured Logging | 요청 결과를 JSON 형태로 기록       |
```
## 6. 테스트 방법
###pytest 실행
```text
PYTHONPATH=. pytest
```
### 테스트 결과
```text
=========================== test session starts ============================
platform linux -- Python 3.12.3, pytest-8.3.4
collected 5 items

tests/test_api.py .....                                              [100%]

============================ 5 passed in 0.61s =============================
```
### 테스트 항목
```text
| 테스트 이름                    | 설명                                         |
| ------------------------- | ------------------------------------------ |
| `test_operate_add`        | `/operate` 엔드포인트가 정상적으로 덧셈을 처리하는지 확인       |
| `test_batch_endpoint`     | 여러 연산을 한 번에 처리하는지 확인                       |
| `test_rate_limit`         | 6번째 요청에서 429 에러가 발생하는지 확인                  |
| `test_idempotency_key`    | 같은 Idempotency Key 사용 시 첫 번째 응답을 재사용하는지 확인 |
| `test_retry_demo_success` | Retry 후 성공 응답이 반환되는지 확인                    |
```
## 7. 추가 기능
### Batching
```text
/operate/batch 엔드포인트는 여러 개의 연산 요청을 배열로 받아 한 번에 처리합니다.

[
  {"a": 10, "b": 5, "op": "add"},
  {"a": 10, "b": 5, "op": "sub"},
  {"a": 10, "b": 5, "op": "mul"}
]
```
### Idempotency Key
```text
X-Idempotency-Key 헤더를 사용하면 같은 요청이 중복 처리되지 않습니다.

curl -X POST "http://127.0.0.1:8000/operate" \
  -H "Content-Type: application/json" \
  -H "X-Idempotency-Key: request-1" \
  -d '{"a":2,"b":3,"op":"add"}'
```
### Retry + Exponential Backoff
```text
/retry-demo 엔드포인트는 일시적인 실패가 발생했을 때 재시도하는 동작을 보여줍니다.

curl -X POST "http://127.0.0.1:8000/retry-demo" \
  -H "Content-Type: application/json" \
  -d '{"request_id":"demo-1","fail_times":2}'
```
### Structured Logging
```text
서버는 요청 결과를 JSON 형식으로 출력합니다.

{
  "level": "INFO",
  "message": "request_completed",
  "method": "POST",
  "path": "/operate",
  "status_code": 200,
  "process_time_ms": 1.23
}
```
## 8. Definition of Done
 #### Rate Limiter 구현
 #### Token Bucket 알고리즘 사용
 #### POST API 엔드포인트 구현
 #### Rate Limit 실행 결과 문서화
 #### 선택한 알고리즘 설명
 #### 아키텍처 설명
 #### 테스트 방법 작성
 #### pytest 테스트 코드 작성
 #### GitHub Repository에 배포
