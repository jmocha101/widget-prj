# file-convention-instruction

파일·산출물 저장 규칙.

## 문서 산출물

| 산출물 | 위치 | 파일명 규칙 |
| --- | --- | --- |
| 요구사항 정리(브레인스토밍) | `.docs/impl_plans/` | `yyyy-mm-dd_기능명_brainstorming.md` |
| 구현 계획 | `.docs/impl_plans/` | `yyyy-mm-dd_기능명_impl_plan.md` |
| 디자인 참고·시안 | `.docs/impl_plans/` | `yyyy-mm-dd_기능명_디자인.md` |
| 반복 적용 기술 기준 | `.docs/instruction/` | `역할-instruction.md` (예: `framework-instruction.md`) |
| 검증 기록 | 해당 `impl_plan` 문서 하단에 추가 | — |

- 날짜는 작성일 기준. 기능명은 한글 그대로 사용한다 (예: `2026-08-09_플로팅펫_impl_plan.md`).
- 계획 문서는 단계별 체크리스트 형식으로 쓰고, 완료된 항목은 체크 표시로 갱신한다.
- 어느 브랜치(요약/검토) 범위인지 계획 문서 상단에 명시한다.

## 코드 산출물

- 소스는 `src/` 아래에만 둔다. 저장소 루트에는 `run.py` 진입점만 둔다.
- 테스트는 `test/` 아래, `test_*.py` 파일명, `unittest.TestCase` 서브클래스로 작성한다.
- 실행 방법이 바뀌면 `README.md`의 실행 안내를 함께 갱신한다.

## 패키징 산출물

- exe 빌드 스크립트·스펙 파일은 `packaging/`에 둔다 (`build_exe.ps1`, `widget.spec`).
- 빌드 결과물(`build/`, `dist/`)은 커밋하지 않는다 (`.gitignore`에 등록됨). 내부망에는 빌드된 exe 파일만 반입하고, 저장소에는 다시 넣지 않는다.
- exe로 패키징해도 원문·결과 비저장, Ollama loopback 전용 등 보안 제약은 코드 레벨에서 그대로 유지된다. 패키징 스크립트에서 별도로 우회하지 않는다.

## 금지 사항

- `settings.json`(로컬 Ollama 주소·모델명 저장 파일)은 커밋하지 않는다 (`.gitignore`에 등록됨). 원문·요약·검토 결과는 어떤 파일에도 저장하지 않으므로, 애초에 저장할 대상을 만들지 않는다.
- 실제 기관명·인물·문서 원문을 예시·테스트·커밋 메시지·문서에 그대로 옮기지 않는다. 예시 공문은 가상의 값으로 새로 작성한다.
- `__pycache__/`, `qa-*.png`, `.worktrees/`는 커밋하지 않는다 (`.gitignore`에 등록됨).
- 화면 검증용 임시 캡처 스크립트(Xvfb + `import -window` 등)는 세션 스크래치패드에만 두고 저장소에 커밋하지 않는다. 필요하면 매번 새로 작성한다.
- 디버깅용 `print`, 임시 로그 파일은 검증 후 제거하고 커밋하지 않는다.
