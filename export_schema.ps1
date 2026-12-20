# Export only DDL, with interactive MySQL password; no user / grade data in SQL.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$dump = Get-Command mysqldump.exe -ErrorAction SilentlyContinue
if ($dump) { $exe = $dump.Source }
else {
    $exe = 'C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqldump.exe'
    if (-not (Test-Path $exe)) { throw 'mysqldump.exe not found. Add MySQL bin folder to PATH.' }
}
$database = Read-Host 'Database name [student_grade_manager]'
if ([string]::IsNullOrWhiteSpace($database)) { $database = 'student_grade_manager' }
if ($database -notmatch '^[A-Za-z0-9_]+$') { throw 'Use a valid database name.' }
$user = Read-Host 'MySQL username [root]'
if ([string]::IsNullOrWhiteSpace($user)) { $user = 'root' }
New-Item -ItemType Directory -Force -Path '.\release_output' | Out-Null
$path = Join-Path $PSScriptRoot ('release_output\schema_' + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.sql')
& $exe --host=127.0.0.1 --port=3306 "--user=$user" --password --no-data --no-tablespaces --databases $database "--result-file=$path"
if ($LASTEXITCODE -ne 0) { if (Test-Path $path) { Remove-Item -LiteralPath $path }; throw 'MySQL schema export failed.' }
Write-Host "Schema only: $path"
Write-Host 'Review schema before sharing. Import only into a new database, never overwrite the working database.'
