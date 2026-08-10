# 공문 요약 위젯 exe 빌드 스크립트.
# 인터넷이 되는 Windows PC에서, 저장소 루트 기준으로 실행한다.
#   powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
# 결과물: dist\DocSummaryWidget.exe (이 파일 하나만 내부망으로 반입하면 된다)

$ErrorActionPreference = 'Stop'

Write-Host '[1/3] Python 확인...'
python --version

Write-Host '[2/3] PyInstaller 설치 확인...'
python -m pip show pyinstaller *> $null
if ($LASTEXITCODE -ne 0) {
    python -m pip install --upgrade pyinstaller
}

Write-Host '[3/3] 빌드 시작...'
python -m PyInstaller packaging\widget.spec --distpath dist --workpath build --noconfirm

Write-Host ''
Write-Host '완료: dist\DocSummaryWidget.exe'
Write-Host '이 exe 파일 하나만 내부망으로 옮기면 된다. build\, dist\ 폴더는 커밋하지 않는다.'
