param($f)
$x = New-Object -ComObject Excel.Application; $x.Visible = $false; $x.DisplayAlerts = $false
try { $b = $x.Workbooks.Open($f); $x.CalculateFull(); $b.Save(); "saved, sheets: " + (($b.Sheets | % { $_.Name }) -join ', '); $b.Close($false) } catch { "ERROR " + $_ } finally { $x.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($x) }
