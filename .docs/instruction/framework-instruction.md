# framework-instruction

Python 표준 라이브러리 기반 데스크톱 위젯 프레임워크 기준.

## 데스크톱 앱

| 항목 | 기준 |
| --- | --- |
| 언어 | Python 3.11 이상 (개발 검증: 3.13) |
| GUI | `tkinter` (표준 라이브러리 내장). 외부 GUI 툴킷(PyQt, Kivy 등) 도입 금지 |
| HTTP | `urllib.request` (표준 라이브러리). `requests`, `httpx` 등 외부 패키지 도입 금지 |
| 동시성 | `threading` (표준 라이브러리). `asyncio` 도입 금지 |
| 외부 LLM | 로컬 Ollama HTTP API(`/api/tags`, `/api/chat`)만 사용. 클라우드 LLM·SaaS API 연동 금지 |
| 테스트 | 표준 `unittest`. `pytest` 등 외부 테스트 프레임워크 도입 금지 |
| 패키징 | 아직 없음 (`python run.py` 직접 실행). PyInstaller 등 설치 패키징은 후속 범위 |

`requirements.txt`가 사실상 비어 있는 것은 의도된 상태다. 회사 환경에서 Electron·npm 설치가 막혀 있어 표준 라이브러리만으로 구현하기로 확정했다 (`.docs/impl_plans/2026-08-06_전자결재공문보조위젯내용요약_impl_plan.md` 참고).

## 라이브러리 사용 원칙

- 새 외부 패키지가 필요하다고 판단되면, 먼저 표준 라이브러리로 해결할 수 없는 이유를 설명하고 사용자 확인을 받는다. 확인 없이 `requirements.txt`를 채우지 않는다.
- Ollama 요청·응답 필드는 `ollama-api-instruction.md`에 검증된 형식만 사용한다. 새 파라미터(`options`, `format` 등)를 추측으로 추가하지 않는다.
- `tkinter.ttk` 위젯을 쓸 때는 `src/ui_kit.py`의 `style_buttons()`로 스타일을 통일한다. 위젯마다 개별적으로 `configure()`하지 않는다.
- 둥근 카드·pill 탭·헤더 아이콘처럼 tkinter 기본 위젯에 없는 시각 요소는 외부 패키지를 끌어오지 않고 `Canvas` + `round_rect()`로 직접 그린다 (`src/ui_kit.py` 참고).

## 확장 시 고려 (아직 범위 아님)

- 일정 추출, 초안 생성, 맞춤법 검사 등 후속 기능이 추가되어도 "로컬 Ollama 전용, 원문 비저장" 제약은 그대로 유지한다.
- 시스템 트레이 전용 아이콘, 설치 패키징(PyInstaller 등)은 실제로 필요해지는 시점에 별도 `impl_plan` 문서와 함께 이 표를 갱신한다.
