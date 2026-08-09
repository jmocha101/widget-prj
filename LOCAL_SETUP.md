# 🐿️ 로컬 테스트 환경 설정 가이드

## ✅ 설정 상태

현재 로컬 환경에서 앱을 실행할 수 있도록 완벽하게 설정되었습니다.

### 설치된 항목
- ✓ Python 3.11.15
- ✓ tkinter (GUI 라이브러리)
- ✓ xclip & xsel (클립보드)
- ✓ Xvfb (가상 디스플레이)
- ✓ ImageMagick (스크린샷)
- ✓ Fluxbox (윈도우 매니저)

### 테스트 상태
```
Ran 6 tests in 0.001s
OK ✓
```

모든 테스트 통과:
- HTML 정규화 및 문서 텍스트 수용
- 로컬호스트 Ollama URL만 허용
- 완전/부분 응답 파싱
- 프롬프트 팩트 보존 및 확인 마커
- 빈/짧은 텍스트 거부
- 상태 전환

---

## 🚀 실행 방법

### 옵션 1: 테스트 + 환경 설정 (권장)
```bash
bash run-local.sh
```

### 옵션 2: 앱 직접 실행
```bash
python3 run.py
```

### 옵션 3: 테스트만 실행
```bash
python3 -m unittest discover -s test -v
```

---

## 📋 프로젝트 구조

```
widget-prj/
├── run.py              # 앱 진입점
├── run-local.sh        # 로컬 실행 스크립트
├── requirements.txt    # 의존성 (없음 - 표준 라이브러리만 사용)
│
├── src/
│   ├── app.py         # tkinter GUI 애플리케이션
│   ├── ollama_client.py # Ollama API 클라이언트
│   └── core/
│       ├── input.py    # 입력 검증
│       ├── state.py    # 상태 관리
│       └── summary.py  # 요약 로직
│
└── test/
    ├── test_core.py    # 단위 테스트
    └── __init__.py
```

---

## 🔧 앱 기능

공문 본문 요약 보조 펫 (데스크톱 앱)

### 주요 기능
1. **펫 위젯** - 화면에 떠 있는 작은 펫 (🐿️)
2. **클립보드 통합** - 공문 본문 자동 읽기
3. **Ollama 연동** - 로컬 LLM으로 요약
4. **설정 패널** - Ollama URL 및 모델 설정
5. **결과 복사** - 요약 결과 클립보드에 저장

### 필수 조건 (Windows MVP)
- Windows OS
- Python 3.11+
- Ollama 설치 및 모델 다운로드
  ```powershell
  ollama pull qwen3:8b
  ```

---

## 📝 개발 팁

### 테스트 실행
```bash
# 모든 테스트
python3 -m unittest discover -s test -v

# 특정 테스트
python3 -m unittest test_core.CoreTests.test_normalizes_html_and_accepts_document_text
```

### 코드 수정 후
1. 테스트 실행해서 회귀 없음 확인
2. 변경사항 커밋

### 클립보드 테스트 (Linux 환경)
```bash
# 클립보드에 테스트 데이터 설정
echo "테스트 텍스트" | xclip -selection clipboard

# 또는
echo "테스트 텍스트" | xsel --clipboard
```

---

## 🐛 트러블슈팅

### tkinter 오류
```
ModuleNotFoundError: No module named 'tkinter'
```
**해결:** `apt-get install python3.11-tk` 실행

### 디스플레이 오류
```
_tkinter.TclError: no display name and no $DISPLAY environment variable
```
**해결:** `run-local.sh` 사용하면 자동으로 해결됨

### Ollama 연결 실패
현재 Linux 환경에서는 실제 Ollama가 없어도 됨. 
- 테스트는 모두 통과
- Windows에서 실제 Ollama 필요

---

## 📦 배포 (Windows)

```powershell
cd C:\workspace\widget-llm-project
& 'C:\Users\KESCO\AppData\Local\Programs\Python\Python313\python.exe' run.py
```

---

**마지막 업데이트:** 2026-08-09
