$ErrorActionPreference = 'Stop'
$assets = Join-Path (Split-Path $PSScriptRoot) 'docs/assets'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    foreach ($file in Get-ChildItem -LiteralPath $assets -Filter 'report-*.docx' -File) {
        $report = $word.Documents.Open($file.FullName, $false, $false, $false)
        try {
            $report.Repaginate()
            $null = $report.Fields.Update()
            $report.Repaginate()
            $report.Save()
            $report.ExportAsFixedFormat([IO.Path]::ChangeExtension($file.FullName, 'pdf'), 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
            Write-Output "$($file.Name) ($($report.ComputeStatistics(2)) pages)"
        } finally {
            $report.Close(0)
        }
    }
} finally {
    $word.Quit()
}
