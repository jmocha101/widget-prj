# 전자결재 공문 보조 플로팅 펫

공문 본문을 클립보드에 복사한 뒤 화면 위에 떠 있는 펫 위젯에서 로컬 Ollama로 내용요약을 실행하는 Windows MVP입니다.

## 요구사항

- Windows
- Python 3.11 이상 (개발 검증: Python 3.13)
- 로컬 Ollama 실행 환경
- 요약 모델 1개 설치

외부 Python 패키지는 필요하지 않습니다. Electron, npm, 외부 API도 사용하지 않습니다.

## Ollama 준비

Ollama를 설치하고 모델을 내려받습니다.

```powershell
ollama pull qwen3:8b
ollama list
```

Ollama 기본 주소는 `http://127.0.0.1:11434`입니다. 앱을 실행한 뒤 펫을 클릭하고 `설정`에서 주소와 모델명을 확인합니다.

연결 확인이 실패하면 다음을 확인합니다.

```powershell
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

연결 확인에 성공하면 주소와 모델명만 `settings.json`에 저장합니다. 공문 원문과 요약 결과는 저장하지 않습니다.

## 실행

```powershell
cd C:\workspace\widget-llm-project
& 'C:\Users\KESCO\AppData\Local\Programs\Python\Python313\python.exe' run.py
```

앱이 실행되면 화면 위에 작은 펫이 표시됩니다.

1. 전자결재 공문 화면에서 `본문복사`를 누릅니다.
2. 펫을 클릭해 패널을 엽니다.
3. 본문 미리보기를 확인합니다.
4. `설정`에서 Ollama 연결을 확인합니다.
5. 요약 길이를 선택하고 `내용요약 실행`을 누릅니다.
6. 결과를 확인한 뒤 `결과 복사`를 사용합니다.

펫은 드래그할 수 있으며, 우클릭 메뉴에서 숨기기·종료를 사용할 수 있습니다. 결과는 자동으로 전자결재에 입력되지 않습니다.

## 테스트

```powershell
& 'C:\Users\KESCO\AppData\Local\Programs\Python\Python313\python.exe' -m unittest discover -s test -v
```

## 개인정보·전송 범위

- 공문 원문은 사용자가 요약을 실행할 때 설정된 Ollama 주소로만 전송됩니다.
- 외부 클라우드 API를 호출하지 않습니다.
- 원문·결과·프롬프트를 파일이나 로그에 저장하지 않습니다.
- AI 결과는 참고용이므로 원문과 대조해야 합니다.

## 현재 MVP 제한

- 내용요약만 구현되어 있습니다.
- 일정 추출, 초안 생성, 맞춤법 검사는 후속 범위입니다.
- 시스템 트레이 아이콘 대신 펫 우클릭 메뉴로 숨김·종료를 제공합니다.
- 운영체제별 전용 트레이 아이콘과 설치 패키징은 후속 작업입니다.
