# Monta o Lapidarium: testes, manual em PDF, executável e instalador. Para desenvolvedores.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"
$py = ".venv\Scripts\python.exe"
function Invoke-Passo($nome, [scriptblock]$acao) {
    Write-Host "== $nome"
    & $acao
    if ($LASTEXITCODE) { throw "Falhou: $nome" }
}
Invoke-Passo "Recursos e licenças" { & $py ferramentas\recursos.py }
Invoke-Passo "Testes" { & $py -m pytest -q --ignore tests\test_pacote.py }
Invoke-Passo "Manual em PDF" { & $py ferramentas\manual_pdf.py }
$versao = & $py -c "import lapidarium; print(lapidarium.VERSAO)"
$v = $versao.Replace(".", ", ")
New-Item -ItemType Directory -Force build | Out-Null
@"
VSVersionInfo(ffi=FixedFileInfo(filevers=($v, 0), prodvers=($v, 0)), kids=[
  StringFileInfo([StringTable('041604B0', [StringStruct('CompanyName', 'gcdearaujo'), StringStruct('FileDescription', 'Lapidarium'),
    StringStruct('FileVersion', '$versao'), StringStruct('ProductName', 'Lapidarium'), StringStruct('ProductVersion', '$versao'),
    StringStruct('LegalCopyright', 'Copyright (c) 2026 gcdearaujo. Licença MIT.')])]),
  VarFileInfo([VarStruct('Translation', [1046, 1200])])])
"@ | Set-Content build\versao.txt -Encoding utf8
Invoke-Passo "Executável" { & $py -m PyInstaller --noconfirm --clean --log-level WARN --distpath dist --workpath build\pyinstaller ferramentas\lapidarium.spec }
Invoke-Passo "Conferência do pacote" { & $py -m pytest -q tests\test_pacote.py }
$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 não encontrado." }
Invoke-Passo "Instalador" { & $iscc /Qp "/DVersao=$versao" ferramentas\instalador.iss }
Get-Item "dist\Lapidarium-$versao-instalador.exe" | ForEach-Object { "{0}: {1:N0} MB" -f $_.Name, ($_.Length / 1MB) }
