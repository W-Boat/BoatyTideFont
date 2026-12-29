# Windows PowerShell 5.1: powershell.exe -NoProfile -STA -File tools/compat/wpf.ps1 build
param([Parameter(Mandatory, Position=0)][string]$Build)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore
$version = (Get-Content -LiteralPath "$PSScriptRoot/../../VERSION" -Raw).Trim()

# WPF can expose both Grade and Regular as the same family, face and weight.
# Check the first axis in the sfnt stream returned by the actual GlyphTypeface.
function Get-FirstAxis($Font) {
    $reader = [IO.BinaryReader]::new($Font.GetFontStream())
    try {
        $reader.BaseStream.Position = 4
        $tables = [Net.IPAddress]::NetworkToHostOrder($reader.ReadInt16())
        for ($i = 0; $i -lt $tables; $i++) {
            $reader.BaseStream.Position = 12 + 16 * $i
            if ([Text.Encoding]::ASCII.GetString($reader.ReadBytes(4)) -cne 'fvar') { continue }
            $reader.BaseStream.Position += 4
            $offset = [Net.IPAddress]::NetworkToHostOrder($reader.ReadInt32())
            $reader.BaseStream.Position = $offset + 4
            $axes = [Net.IPAddress]::NetworkToHostOrder($reader.ReadInt16())
            $reader.BaseStream.Position = $offset + $axes
            return [Text.Encoding]::ASCII.GetString($reader.ReadBytes(4))
        }
        return ''
    } finally {
        $reader.Dispose()
    }
}

function Measure-GlyphInk($Font, [uint16]$Glyph, [double]$Advance) {
    # An explicit glyph run has no family resolver or fallback font.
    $run = [Windows.Media.GlyphRun]::new(
        $Font, 0, $false, 64, 1, [uint16[]]@($Glyph), [Windows.Point]::new(16, 74),
        [double[]]@($Advance * 64), $null, $null, $null, $null, $null, $null)
    $visual = [Windows.Media.DrawingVisual]::new()
    $drawing = $visual.RenderOpen()
    try { $drawing.DrawGlyphRun([Windows.Media.Brushes]::Black, $run) }
    finally { $drawing.Close() }
    $bitmap = [Windows.Media.Imaging.RenderTargetBitmap]::new(
        96, 96, 96, 96, [Windows.Media.PixelFormats]::Pbgra32)
    $bitmap.Render($visual)
    $pixels = [int[]]::new(96 * 96)
    $bitmap.CopyPixels($pixels, 96 * 4, 0)
    return @($pixels -ne 0).Count
}

# Han (including Extension B), kana, Latin, digit and math.
$sample = 0x821F, 0x6C50, 0x4F53, 0x98A8, 0x20BB7, 0x3042, 0x30A2, 0x41, 0x37, 0x2211, 0x221E
$weights = [ordered]@{ Light=300; Regular=400; Medium=500; SemiBold=600; Bold=700; Grade=400 }
$regular = $null
foreach ($style in $weights.Keys) {
    $variable = $style -eq 'Grade'
    $dir = if ($variable) { 'Variable' } else { 'TTF' }
    $path = (Get-Item -LiteralPath "$Build/$dir/BoatyTide-$style.ttf").FullName
    $font = [Windows.Media.GlyphTypeface]::new([uri]$path)
    $axis = Get-FirstAxis $font
    if ($font.FontUri.LocalPath -ne $path -or $font.StyleSimulations -ne 'None' -or
        $font.FamilyNames.Values -cnotcontains 'Boaty Tide' -or
        $font.VersionStrings.Values -cnotcontains "Version $version" -or
        $font.Weight.ToOpenTypeWeight() -ne $weights[$style] -or
        ($variable -and $axis -cne 'GRAD') -or (!$variable -and $axis)) {
        throw "$path identity mismatch: $($font.FamilyNames.Values), $($font.Weight), $($font.VersionStrings.Values), axis=$axis"
    }
    if ($font.GlyphCount -lt 35000 -or $font.CharacterToGlyphMap.Count -lt 25000) {
        throw "$path appears to be a subset"
    }
    $widths = $font.AdvanceWidths
    $ink = 0
    foreach ($cp in $sample) {
        $label = '{0} U+{1:X4}' -f $style, $cp
        $gid = $font.CharacterToGlyphMap[$cp]
        if (!$gid -or $gid -ge $font.GlyphCount) { throw "$label missing glyph" }
        $advance = $widths[$gid]
        if ($advance -le 0 -or ($cp -ge 0x3000 -and $advance -ne 1)) {
            throw "$label unexpected advance $advance em"
        }
        $pixels = Measure-GlyphInk $font $gid $advance
        if ($pixels -lt 20) { throw "$label blank rendering ($pixels pixels)" }
        $ink += $pixels
    }
    if ($style -eq 'Regular') { $regular = $font }
    if ($variable) {
        if ($font.GlyphCount -ne $regular.GlyphCount) { throw 'Grade glyph count differs from Regular' }
        $reference = $regular.AdvanceWidths
        for ($i = 0; $i -lt $font.GlyphCount; $i++) {
            if ($widths[[uint16]$i] -ne $reference[[uint16]$i]) { throw "Grade changed advance of glyph $i" }
        }
        Write-Output "WPF matched all $($font.GlyphCount) Grade default advances to Regular"
    }
    Write-Output "WPF BoatyTide-$style $version weight=$($weights[$style]) glyphs=$($font.GlyphCount) drawn=$($sample.Count) pixels=$ink"
}
