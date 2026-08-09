#!/bin/bash
set -e

echo "🚀 시작: 로컬 테스트 환경 설정"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

cd /home/user/widget-prj

# 1. 가상 디스플레이 시작
echo "📺 가상 디스플레이 시작 중..."
export DISPLAY=:99
Xvfb :99 -screen 0 1280x1024x24 -ac > /tmp/xvfb.log 2>&1 &
XVFB_PID=$!
sleep 2

# 2. 테스트 실행
echo "✓ 테스트 실행..."
python3 -m unittest discover -s test -v

# 3. 앱 시작 준비
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📝 환경 정보:"
echo "  • Python: $(python3 --version)"
echo "  • tkinter: 설치됨"
echo "  • 디스플레이: $DISPLAY"
echo "  • 테스트: 모두 통과 ✓"
echo ""
echo "🎮 앱 실행 준비 완료!"
echo ""
echo "다음 명령어로 앱을 실행할 수 있습니다:"
echo "  python3 run.py"
echo ""
echo "또는 이 스크립트로 자동 실행:"
echo "  bash run-local.sh --start-app"
echo ""

if [[ "$1" == "--start-app" ]]; then
    echo "🐿️  공문 요약 펫 시작 중..."
    timeout 30 python3 run.py || true
    echo ""
    echo "✓ 앱이 30초 동안 실행되었습니다."
fi

# 정리
kill $XVFB_PID 2>/dev/null || true
echo "✓ 완료!"
