# ollama-api-instruction

사용 API 스펙과 제약 (실검증 완료). Ollama 관련 문제가 생기면 추측으로 요청 형식·타임아웃을 바꾸기 전에 이 문서와 실제 상태를 먼저 확인한다.

## 기본 정보

| 항목 | 값 |
| --- | --- |
| Base URL | `http://127.0.0.1:11434` (loopback만 허용, `validate_ollama_url()`에서 강제) |
| 기본 모델 | `qwen3:4b` |
| 인증 | 없음 (로컬 전용이므로 API 키 개념이 없다) |
| 클라이언트 | `src/ollama_client.py`의 `OllamaClient` |

## 검증된 엔드포인트

### `GET /api/tags` — 모델 목록·연결 확인

- 요청: 파라미터 없음.
- 응답: `{ "models": [ { "name": "qwen3:4b", ... }, ... ] }`
- 사용처: `OllamaClient.list_models()`가 이름만 추출하고, `check(model)`이 해당 모델명이 목록에 있는지 확인해 `(bool, message)`를 반환한다.
- 설정에서 모델명을 바꾼 뒤에는 앱의 "연결 확인"을 다시 눌러야 새 이름으로 이 요청이 다시 나간다. 자동으로 재확인되지 않는다.

### `POST /api/chat` — 요약·검토 생성

검증된 요청 바디 (이 필드들만 사용한다):

```json
{
  "model": "qwen3:4b",
  "messages": [{"role": "user", "content": "<프롬프트>"}],
  "stream": false,
  "format": "json",
  "think": false,
  "options": {"num_predict": 512, "temperature": 0.1}
}
```

- 응답의 `message.content`에 JSON 문자열이 들어온다. `parse_summary_response()`(요약) / `parse_review_response()`(검토)가 이 문자열을 파싱한다.
- `think: false`를 보내도 일부 reasoning 계열 모델(Qwen3 등)은 내부적으로 사고 과정을 생성해 응답이 느려질 수 있다 — 이는 모델 자체의 특성이며 요청 형식 문제가 아니다.
- 새 필드(예: `top_p`, `stop`)가 필요하다고 판단되면, 먼저 실제로 도움이 되는지 확인한 뒤 이 표에 추가한다. 검증 없이 추측으로 넣지 않는다.

## 타임아웃·에러

- 클라이언트 기본 timeout은 **300초** (`OllamaClient.__init__`). 처음에는 120초였으나, CPU 전용 추론 환경에서 정상적으로 처리 중인 요청이 시간 초과로 실패 처리되는 문제가 실제로 발생해 상향했다.
- `urllib.error.URLError`, `TimeoutError`, `json.JSONDecodeError`는 모두 `OllamaError`로 감싸 올린다. 앱 로직에서 원본 예외 타입별로 분기하지 않는다.
- 응답이 늦거나 타임아웃될 때는 코드(타임아웃 값, 프롬프트)를 먼저 의심하지 않는다. 다음 순서로 원인을 구분한다.
  1. `Invoke-RestMethod http://127.0.0.1:11434/api/tags` — Ollama 서버 자체가 응답하는지 확인.
  2. `ollama ps` — 요청 처리 중 `PROCESSOR`가 CPU 전용인지 GPU를 쓰는지 확인.
  3. 모델 크기 확인 — 같은 PC에서 더 작은 모델(예: `qwen3:4b`)로 바꿔도 느리면 하드웨어 문제, 큰 모델(예: 태그 없는 `qwen2.5`, 보통 7B)에서만 느리면 모델 크기 문제.

## 검증 이력

- `qwen3:4b` 기준 `/api/tags`·`/api/chat`이 `success` 상태로 정상 응답함을 확인했다 (`.docs/impl_plans/2026-08-06_전자결재공문보조위젯내용요약_impl_plan.md`의 검증 기록 참고).
- 2026-08-10: 사용자 PC에서 `qwen2.5`(태그 없음, 대형 모델)로 교체 후 120초 타임아웃이 재현됨. `ollama ps` 확인 결과 GPU 가속 없이 100% CPU로 추론 중이었다 — 코드 결함이 아니라 하드웨어·모델 크기 조합 문제로 판정하고, 타임아웃을 300초로 상향했다. 같은 조사 중 실패 후 재시도 버튼이 영구히 비활성화되는 별도의 실제 코드 버그도 함께 발견해 수정했다(`code-style-instruction.md`의 재시도 조건 항목 참고).
