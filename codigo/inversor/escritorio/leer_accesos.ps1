param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Rutas)
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$sh = New-Object -ComObject WScript.Shell
foreach ($r in $Rutas) {
    if (Test-Path -LiteralPath $r) {
        try {
            $lnk = $sh.CreateShortcut($r)
            if ($lnk.Arguments -like '*Inversor.pyw*' -or $lnk.TargetPath -like '*Inversor.pyw*') {
                Write-Output $r
            }
        } catch {}
    }
}
