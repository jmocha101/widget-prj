# architecture-instruction

프로젝트 폴더·레이어 구조 기준.

## 구조

```text
widget-prj/
  run.py                   # 진입점. src.app.run() 호출만 한다
  src/
    app.py                    # tkinter UI와 이벤트 바인딩 (FloatingPetApp)
    ui_kit.py                 # 요약·검토 패널이 공유하는 색상·폰트·둥근 카드·헤더 아이콘 도우미
    ollama_client.py         # Ollama HTTP 클라이언트. 저장소에서 유일한 네트워크 경계
    core/
      input.py                  # 클립보드 텍스트 정규화·검증 (순수 함수)
      state.py                   # 상태 전이 규칙 (순수 함수)
      summary.py                 # 요약 프롬프트 생성·응답 파싱 — feature/summary-text 전용
      review.py                  # 검토 프롬프트 생성·응답 파싱 — feature/document-review 전용
  test/
    test_core.py              # core/*.py 단위 테스트. tkinter·네트워크 불필요
  .docs/
    instruction/                # 반복 적용 기술 기준 (본 폴더)
    impl_plans/                  # 요구사항 정리·구현 계획·검증 기록
```

## 구조 원칙

- **tkinter와 도메인 로직을 분리한다.** `src/core/*.py`는 `tkinter`를 import하지 않고, 문자열·딕셔너리만 다루는 순수 함수로 유지한다. GUI나 실제 Ollama 서버 없이도 `unittest`로 검증할 수 있어야 한다.
- **네트워크 호출은 `ollama_client.py` 안에만 둔다.** `app.py`나 `core/*.py`에서 `urllib`을 직접 쓰지 않는다. 새 엔드포인트가 필요하면 `OllamaClient`에 메서드를 추가한다.
- **시각 스타일은 `ui_kit.py`에서만 정의한다.** 색상 hex 값, 폰트 후보, `round_rect()`, `HeaderIconBar`는 여기서 가져와 쓴다. `app.py`에 개별 색상 상수를 다시 선언하지 않는다.
- **요약(summary)과 검토(review)는 core 레벨에서 완전히 분리한다.** `summary.py`와 `review.py`는 서로를 import하지 않는다. 공유는 `ui_kit.py`의 시각 요소로 제한한다.

## 비동기·상태 경계

- Ollama 요청은 `threading.Thread`에서 실행하고, 완료 시 `self.root.after(0, callback)`으로 Tk 메인 스레드로 복귀한다. 워커 스레드에서 tkinter 위젯을 직접 조작하지 않는다.
- 취소는 `threading.Event`로 표시한다. 요청 시작마다 `self.request_id`를 증가시키고, 콜백에서 `request_id`가 최신인지 확인해 오래된 응답이 최신 화면 상태를 덮어쓰지 않게 한다 (`_finish_summary`/`_finish_review` 참고).
- 상태(`self.state`)는 일반 문자열이다. 상태별 배너 색상·라벨은 흩어진 `if/else` 대신 한 곳의 매핑 딕셔너리로 관리한다 (요약의 `STATUS_TONES`, 검토의 `VERDICT_TONES`).
- 둥근 카드·판정 배너·pill 탭처럼 `Canvas`에 그리는 요소는 `<Configure>` 이벤트에서 다시 그린다. 창 크기가 대체로 고정이어도 이 패턴을 유지해 리사이즈에도 깨지지 않게 한다.

## 브랜치와 구조의 관계

- `feature/summary-text`, `feature/document-review`는 같은 `src/app.py`·`src/ui_kit.py` 뼈대를 각자 목적에 맞게 변형한 상태다. 한쪽에서 구조를 바꾸면 다른 쪽에도 같은 변경이 필요한지 확인한다 (예: 비동기 패턴, 헤더 아이콘 구성).
- 두 브랜치에 공통으로 적용해야 하는 구조 변경은 이 문서와 `CLAUDE.md`를 함께 갱신하고, 반영 여부를 사용자에게 확인한다.
