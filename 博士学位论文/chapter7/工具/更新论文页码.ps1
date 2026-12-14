# Run on Windows with Microsoft Word installed. Produces a separate copy.
param([Parameter(Mandatory=$true)][string]$InputDocx,
      [Parameter(Mandatory=$true)][string]$OutputDocx)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $InputDocx).Path
$target = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDocx)
if ($source -eq $target -or (Test-Path -LiteralPath $target)) {
    throw 'Choose a new output path; the source and existing files are not overwritten.'
}
if ([IO.Path]::GetExtension($target) -ne '.docx') { throw 'Output must end in .docx.' }
$word = New-Object -ComObject Word.Application
$doc = $null
try {
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $doc = $word.Documents.Open($source, $false, $true)
    if ($doc.TablesOfContents.Count + $doc.TablesOfFigures.Count -lt 3) {
        throw 'Expected the main, figure, and table directories.'
    }
    $doc.Repaginate()
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    foreach ($tof in $doc.TablesOfFigures) { $tof.Update() }
    # Updating the directories can change their length and move later entries.
    for ($pass = 0; $pass -lt 3; $pass++) {
        $doc.Repaginate()
        foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() }
        foreach ($tof in $doc.TablesOfFigures) { $tof.UpdatePageNumbers() }
    }
    $doc.SaveAs2($target, 16)
} finally {
    try { if ($null -ne $doc) { $doc.Close(0) } }
    finally { $word.Quit(0) }
}
