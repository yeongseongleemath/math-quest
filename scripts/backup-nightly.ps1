# C:\projects 자동화 폴더를 외장하드 X:\backup\{폴더명} 으로 증분 복사한다.
# - 복사만 한다: 원본을 옮기거나 지우지 않고, 백업 쪽 파일도 삭제하지 않는다(/MIR, /PURGE, /MOVE 금지).
# - 대상 드라이브는 표식 파일 X:\backup\.backup-target 으로 찾으므로 드라이브 문자가 바뀌어도 된다.
# - 작업 스케줄러 BackupToExternalDrive 가 매일 23:30 에 실행한다.
# 종료 코드: 0 성공, 1 일부 복사 실패, 2 외장하드 없음 또는 여러 개
# 주의: Windows PowerShell 5.1 이 한글을 읽도록 이 파일은 UTF-8 BOM 으로 저장한다.
[CmdletBinding()]
param([switch]$DryRun)

$sourceRoot = 'C:\projects'
$folders = @(
    'math-quest'            # 예약 작업 ObunMathDaily 가 실행되는 폴더
    'mookon-render'         # mookon-factory 저장소
    'naver-cafe-bot'
    'vacation-calculus1'
    'vacation-calculus2'
    'math-pdf-factory'
    'academy-sample-render'
)
# PC 에 없을 수 있는 폴더: 원본이 없으면 실패가 아니라 SKIP 으로 기록한다.
$optionalFolders = 'math-pdf-factory', 'academy-sample-render'
# 재설치/재생성 가능한 폴더. chrome-profile 은 로그인 쿠키가 있어 외장하드에 두지 않는다.
$excludeDirs = 'node_modules', '.venv', 'venv', '__pycache__', '.pytest_cache', '.cache', 'chrome-profile'
$excludeFiles = '.env', '.env.*', '*.pyc'

$targets = @([IO.DriveInfo]::GetDrives() | Where-Object {
    $_.IsReady -and $_.Name -ne "$env:SystemDrive\" -and
    (Test-Path -LiteralPath (Join-Path $_.Name 'backup\.backup-target'))
})
if ($targets.Count -ne 1) {
    Write-Output "ERROR: 백업 외장하드를 하나로 정할 수 없음 (찾은 개수: $($targets.Count))"
    exit 2
}
$backupRoot = Join-Path $targets[0].Name 'backup'
$logDir = Join-Path $backupRoot '_logs'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$summary = Join-Path $logDir 'summary.log'

function Write-Summary([string]$text) {
    $line = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $text"
    Write-Output $line
    Add-Content -LiteralPath $summary -Value $line -Encoding UTF8
}

$failed = 0
Write-Summary "START -> $backupRoot$(if ($DryRun) { ' (dry run)' })"
foreach ($name in $folders) {
    $src = Join-Path $sourceRoot $name
    if (-not (Test-Path -LiteralPath $src)) {
        if ($optionalFolders -contains $name) {
            Write-Summary "SKIP $name : 원본 폴더 없음 (기존 백업본은 그대로 유지)"
            continue
        }
        Write-Summary "FAIL $name : 원본 폴더 없음"
        $failed++
        continue
    }
    $roboArgs = @($src, (Join-Path $backupRoot $name), '/E', '/XO', '/R:1', '/W:1', '/NP', '/XJ', '/MT:8', '/NDL',
        "/UNILOG:$(Join-Path $logDir "$stamp-$name.log")", '/XD') + $excludeDirs + '/XF' + $excludeFiles
    if ($DryRun) { $roboArgs += '/L' }
    & robocopy.exe @roboArgs | Out-Null
    $rc = $LASTEXITCODE
    # robocopy 는 8 이상만 실패다(0~7 은 복사함/변경 없음/추가 파일 있음).
    if ($rc -ge 8) { $failed++; Write-Summary "FAIL $name (robocopy $rc)" }
    else { Write-Summary "OK   $name (robocopy $rc)" }
}
Write-Summary "END 실패 $failed 개"
if ($failed) { exit 1 }
exit 0