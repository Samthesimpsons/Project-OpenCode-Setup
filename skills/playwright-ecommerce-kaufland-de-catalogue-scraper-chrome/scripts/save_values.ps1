# Opens a workbook in the user's Excel, calculates it and saves it, so that the file also holds the formula results.
# Without this, Protected View, previews and phone apps show the Summary formulas as 0 or empty.
# It prints the Summary sheet and the number of error cells per sheet. finish.py runs it after each build.
# Run from WSL: powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w <skill>/scripts/save_values.ps1)" "$(wslpath -w '<workbook>')"
param([Parameter(Mandatory)][string]$Path)
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$x = New-Object -ComObject Excel.Application; $x.Visible = $false; $x.DisplayAlerts = $false
try {
  $b = $x.Workbooks.Open($Path, 0, $false)
  if ($b.ReadOnly) { $b.Close($false); throw 'The file is open in another window. Close it and run this again.' }
  $x.CalculateFull(); $s = $b.Worksheets.Item('Summary')
  for ($r = 1; $r -le $s.UsedRange.Rows.Count; $r++) { (1..9 | ForEach-Object { $s.Cells.Item($r, $_).Text }) -join ' | ' }
  foreach ($w in $b.Worksheets) { $e = 0; foreach ($c in $w.UsedRange.Value2) { if ($c -is [int] -and $c -lt -2146826200) { $e++ } }; "$($w.Name): $e error cells" }   # Excel gives an error value as this kind of integer
  $b.Save(); $b.Close($false); 'saved with values'
} finally { $x.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($x) }
