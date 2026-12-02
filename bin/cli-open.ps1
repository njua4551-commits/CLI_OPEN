$root = Split-Path -Parent $PSScriptRoot
$supervisor = Join-Path $root 'implementacion/supervisor'
if ($args.Count -eq 0) {
    & py -3 -I -B $supervisor tui
} else {
    & py -3 -I -B $supervisor @args
}
exit $LASTEXITCODE
