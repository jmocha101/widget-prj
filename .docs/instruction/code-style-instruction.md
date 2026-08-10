# code-style-instruction

코드 스타일·네이밍 규칙.

## 네이밍

| 대상 | 규칙 | 예시 |
| --- | --- | --- |
| 클래스 | PascalCase | `FloatingPetApp`, `OllamaClient`, `HeaderIconBar` |
| 함수·변수 | snake_case | `build_summary_prompt`, `validate_source_text` |
| 내부 전용 헬퍼 메서드 | 앞에 `_` | `_build_expanded`, `_draw_status`, `_layout_source_card` |
| 모듈 상수(색상·폰트·필드 라벨 등) | UPPER_SNAKE_CASE | `BG`, `ACCENT`, `FIELD_LABELS`, `SUMMARY_GROUPS` |
| 상태 문자열 | snake_case 문자열 리터럴 | `'ready'`, `'processing'`, `'model_error'` |
| 테스트 함수 | `test_` + 행동을 설명하는 snake_case | `test_rejects_blank_and_short_text` |

## 스타일

- 주석은 한글로, "왜"를 설명할 때만 쓴다. 코드를 그대로 다시 읽어주는 주석은 쓰지 않는다.
- 값 객체는 `@dataclass(frozen=True)`로 불변으로 만든다 (`ValidationResult` 참고).
- 에러 처리: Ollama 호출 실패는 `OllamaError`로 감싸서 던진다. UI 레이어(`app.py`)에서만 `str(exc)`를 사용자에게 보이는 상태 문구로 바꾼다. 조용히 삼키지 않는다.
- 색상·폰트를 하드코딩하지 않는다. `src/ui_kit.py`의 상수, `build_fonts()`, `pick_family()`를 사용한다.
- 원문·요약·검토 결과·프롬프트를 `print`, 로그, 예외 메시지에 그대로 남기지 않는다.

## tkinter 패턴

- 둥근 카드·배지가 필요하면 `tk.Canvas` + `round_rect()`를 쓴다. 위젯을 그 위에 얹어야 하면 `canvas.create_window()`로 배치하고 `<Configure>`에서 위치·크기를 다시 계산한다 (`_layout_source_card`, `_layout_keypoint_card` 참고).
- 탭·pill 형태는 `Canvas`에 직접 그리고 클릭 히트박스를 리스트로 관리한다 (`tab_hits`, `length_hits` 패턴). ttk 기본 위젯으로 대체하지 않는다 — 라이트 팔레트와 시각적으로 충돌한다.
- 결과 영역처럼 내용이 늘어날 수 있는 위젯을 배치할 때는 하단에 고정해야 하는 요소(면책 문구 등)를 먼저 `pack(side='bottom', ...)`으로 배치한다. `expand=True` 위젯을 먼저 배치하면 하단 요소가 화면 밖으로 밀려난다 (과거 실제로 겪은 버그).
- 재시도 버튼 같은 활성화 조건은 특정 상태 값 나열(`state in (...)`)보다, "유효한 입력이 있고 처리 중이 아니다" 같은 조건으로 판단한다. 상태값을 나열하는 방식은 새 상태(예: `model_error`)가 추가될 때 재시도가 막히는 버그로 이어진 적이 있다.

## 검증

- 새 함수·분기를 추가하면 `test/test_core.py`에 대응하는 테스트를 함께 추가한다.
- 화면 요소(색상, 레이아웃)를 바꾼 뒤에는 가능하면 Xvfb 캡처로 실제 렌더링을 눈으로 확인한다. 코드가 "논리적으로 맞다"는 것과 "화면에 그렇게 보인다"는 것은 다르다.
