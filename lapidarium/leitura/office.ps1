# Aciona Word, PowerPoint ou Excel, em instancia propria e invisivel, sobre uma copia temporaria.
# Nunca fecha nem altera o que o usuario tem aberto. (Sem acentos: o PowerShell do Windows le este arquivo em ANSI.)
param([string]$Modo, [string]$Entrada, [string]$Saida, [string]$Controle, [string]$Compartilhar = "nao")
$ErrorActionPreference = "Stop"
$programa = @{ texto = "WINWORD"; slides = "POWERPNT"; planilha = "EXCEL" }[$Modo]
$classe = @{ texto = "Word"; slides = "PowerPoint"; planilha = "Excel" }[$Modo] + ".Application"
$antes = @(Get-Process $programa -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
# O PowerPoint so admite uma instancia: com ele aberto pelo usuario, prefere-se outro aplicativo.
if ($Modo -eq "slides" -and $antes.Count -and $Compartilhar -ne "sim") { exit 3 }
$app = $null; $doc = $null; $itens = $null; $nosso = $false; $seguranca = $null
try {
    $app = New-Object -ComObject $classe
    $novos = @(Get-Process $programa -ErrorAction SilentlyContinue | Where-Object { $antes -notcontains $_.Id } | ForEach-Object { $_.Id })
    $nosso = $novos.Count -eq 1
    [IO.File]::WriteAllText("$Controle\pid", [string]$(if ($nosso) { $novos[0] } else { 0 }))
    $seguranca = $app.AutomationSecurity
    $app.AutomationSecurity = 3          # macros desativadas
    if ($Modo -eq "texto") {
        $app.Visible = $false; $app.DisplayAlerts = 0
        $itens = $app.Documents
        $doc = $itens.Open($Entrada, $false, $true, $false, "x")   # senha de mentira: evita a janela que a pede
        try {
            $doc.TrackRevisions = $false
            $doc.AcceptAllRevisions()
            if ($doc.Comments.Count) { $doc.DeleteAllComments() }
        } catch { }                      # documento protegido: a exportacao abaixo ja sai sem marcas
        $doc.ExportAsFixedFormat($Saida, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
    } elseif ($Modo -eq "slides") {
        $itens = $app.Presentations
        $doc = $itens.Open($Entrada, -1, 0, 0)
        $titulos = foreach ($s in $doc.Slides) {
            $s.SlideShowTransition.Hidden = 0          # na copia: slide oculto tambem entra no PDF
            $t = ""
            if ($s.Shapes.HasTitle) { $t = $s.Shapes.Title.TextFrame.TextRange.Text -replace "\s+", " " }
            "=" + $t
        }
        [IO.File]::WriteAllLines("$Controle\titulos", [string[]]@($titulos))
        $doc.SaveCopyAs($Saida, 32)
    } else {
        $app.Visible = $false; $app.DisplayAlerts = $false; $app.EnableEvents = $false
        $itens = $app.Workbooks
        $doc = $itens.Open($Entrada, 0, $true, [Type]::Missing, "x")
        $doc.SaveAs($Saida, 51)
    }
} catch {
    [IO.File]::WriteAllText("$Controle\erro", [string]$_)
} finally {
    try {
        if ($doc) { if ($Modo -eq "slides") { $doc.Saved = -1; $doc.Close() } else { $doc.Close($false) } }
    } catch { }
    try {
        if ($app -and $nosso -and $itens.Count -eq 0) {
            if ($Modo -eq "texto") { $app.NormalTemplate.Saved = $true }
            $app.Quit()
        } elseif ($app) {                # o usuario abriu algo nesta mesma instancia: fica com ele
            $app.AutomationSecurity = $seguranca
            if ($nosso) {
                if ($Modo -eq "planilha") { $app.EnableEvents = $true; $app.DisplayAlerts = $true }
                if ($Modo -eq "texto") { $app.DisplayAlerts = -1 }
                $app.Visible = -1
            }
        }
    } catch { }
    foreach ($o in $doc, $itens, $app) { if ($o) { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($o) } }
}
if (Test-Path "$Controle\erro") { exit 1 }
