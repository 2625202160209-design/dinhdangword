param(
    [Parameter(Mandatory=$true)][string]$DocPath,
    [Parameter(Mandatory=$true)][string]$PdfPath
)

$ErrorActionPreference = "Stop"
$word = $null
$doc = $null
$hadWord = @(Get-Process -Name WINWORD -ErrorAction SilentlyContinue).Count -gt 0

try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0  # wdAlertsNone

    $doc = $word.Documents.Open($DocPath)
    $doc.Repaginate()

    foreach ($toc in $doc.TablesOfContents) {
        $toc.Update()
    }
    $doc.Fields.Update() | Out-Null
    foreach ($sec in $doc.Sections) {
        foreach ($hd in $sec.Headers) {
            $hd.Range.Fields.Update() | Out-Null
        }
        foreach ($ft in $sec.Footers) {
            $ft.Range.Fields.Update() | Out-Null
        }
    }
    $doc.Repaginate()

    $doc.Save()
    $doc.ExportAsFixedFormat($PdfPath, 17)  # 17 = wdExportFormatPDF
    $doc.Close($false)
    $doc = $null
    Write-Output "WORD_COM_OK"
}
finally {
    if ($doc -ne $null) {
        try { $doc.Close($false) } catch {}
    }
    if ($word -ne $null) {
        try {
            if ((-not $hadWord) -and ($word.Documents.Count -eq 0)) {
                $word.Quit($false)
            }
        } catch {}
    }
}
