# Operator API

FastAPI로 만든 간단한 연산 API입니다.  
과제 요구사항인 Rate Limit, Batching, Retry + Exponential Backoff, Idempotency Key, Structured Logging, Definition of Done을 포함합니다.

## 1. 실행 방법

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

서버 실행 후:

```bash
http://127.0.0.1:8000/docs
```

## 2. API 엔드포인트

### POST `/operate`

단일 연산을 처리합니다.

Request:

```json
{
  "a": 10,
  "b": 5,
  "op": "add"
}
```

Response:

```json
{
  "a": 10,
  "b": 5,
  "op": "add",
  "result": 15
}
```

지원 연산:

- `add`
- `sub`
- `mul`
- `div`

### POST `/operate/batch`

여러 연산을 한 번에 처리합니다.

Request:

```json
[
  {"a": 10, "b": 5, "op": "add"},
  {"a": 10, "b": 5, "op": "sub"},
  {"a": 10, "b": 5, "op": "mul"}
]
```

Response:

```json
[
  {"a": 10, "b": 5, "op": "add", "result": 15},
  {"a": 10, "b": 5, "op": "sub", "result": 5},
  {"a": 10, "b": 5, "op": "mul", "result": 50}
]
```

### POST `/retry-demo`

일시적 오류가 발생한다고 가정하고 Retry + Exponential Backoff를 테스트합니다.

Request:

```json
{
  "request_id": "demo-1",
  "fail_times": 2
}
```

Response:

```json
{
  "request_id": "demo-1",
  "status": "success",
  "attempts": 3
}
```

## 3. 핵심 개념 구현 위치

| 요구사항 | 구현 위치 | 설명 |
|---|---|---|
| Rate Limit | `app/rate_limiter.py` | Token Bucket 방식으로 클라이언트별 요청 수 제한 |
| Batching | `POST /operate/batch` | 여러 연산을 배열로 받아 한 번에 처리 |
| Retry + Exponential Backoff | `POST /retry-demo` | `tenacity`를 사용하여 최대 3회 재시도 |
| Idempotency Key | `POST /operate` | `X-Idempotency-Key`가 같으면 이전 응답 재사용 |
| Structured Logging | `app/main.py` middleware | 요청 결과를 JSON 로그로 출력 |
| Definition of Done | README | 완료 기준과 테스트 시나리오 문서화 |

## 4. 테스트 방법

```bash
pytest
```

예상 결과:

```bash
5 passed
```

## 5. 테스트 시나리오

### Rate Limit 테스트

- 5번까지는 정상 응답
- 6번째 요청부터는 `429 Rate limit exceeded`

### Dedup / Idempotency 테스트

- 같은 `X-Idempotency-Key`로 요청하면 요청 내용이 달라도 첫 번째 응답을 재사용함
- 중복 결제, 중복 주문, 중복 API 호출 방지에 사용할 수 있음

## 6. 한국어 vs 영어 토큰 비용 비교

한국어는 같은 의미를 표현해도 영어보다 토큰 수가 더 많이 나오는 경우가 있습니다.  
예를 들어 API 문서를 작성할 때 한국어 설명은 조사, 어미, 띄어쓰기 단위 때문에 토큰이 늘어날 수 있습니다.

간단 비교:

| 문장 | 의미 | 대략적 경향 |
|---|---|---|
| `Rate limit exceeded` | 요청 제한 초과 | 짧음 |
| `요청 제한을 초과했습니다` | 요청 제한 초과 | 상대적으로 김 |

따라서 대규모 로그, 프롬프트, API 문서를 작성할 때는 영어가 비용 측면에서 더 효율적일 수 있습니다.  
하지만 사용자 친화성과 가독성을 고려하면 한국어 문서도 필요합니다.

## 7. Definition of Done

- [x] GitHub 저장소 생성
- [x] 최소 1개 이상의 POST 엔드포인트 구현
- [x] Rate Limit 구현
- [x] Batching 엔드포인트 구현
- [x] Retry + Exponential Backoff 구현
- [x] Idempotency Key 구현
- [x] Structured JSON Logging 구현
- [x] README에 개념 설명과 위치 작성
- [x] Rate Limit 테스트 시나리오 작성
- [x] Dedup / Idempotency 테스트 시나리오 작성
- [x] 한국어 vs 영어 토큰 비용 비교 작성
