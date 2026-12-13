param(
    [string]$Path = "",
    [int]$X = 0,
    [int]$Y = 0,
    [int]$W = 0,
    [int]$H = 0,
    [double]$Scale = 2.0,
    [string]$OutFile = ""
)

# 车机截图 -> 中文 OCR (Windows.Media.Ocr, zh-Hans-CN)
# 输出: 每行 "y<TAB>x<TAB>文字", UTF-8 写入 $OutFile

$ErrorActionPreference = "Stop"
$out = if ($OutFile) { $OutFile } else { Join-Path $env:TEMP "ocr_out.txt" }
$lines = New-Object System.Collections.Generic.List[string]

try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    Add-Type -AssemblyName System.Drawing

    $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    })[0]

    function Await($WinRtTask, $ResultType) {
        $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
        $netTask = $asTask.Invoke($null, @($WinRtTask))
        $netTask.Wait(-1) | Out-Null
        $netTask.Result
    }

    [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
    [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
    [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime] | Out-Null
    [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime] | Out-Null

    $tmp = Join-Path $env:TEMP ("ocr_" + [guid]::NewGuid().ToString("N") + ".png")
    $src = [System.Drawing.Image]::FromFile($Path)
    try {
        $cw = $src.Width; $ch = $src.Height
        if ($W -gt 0 -and $H -gt 0) {
            if ($X + $W -gt $cw) { $W = $cw - $X }
            if ($Y + $H -gt $ch) { $H = $ch - $Y }
        } else { $X = 0; $Y = 0; $W = $cw; $H = $ch }
        $nw = [int]($W * $Scale); $nh = [int]($H * $Scale)
        $dst = New-Object System.Drawing.Bitmap $nw, $nh
        $g = [System.Drawing.Graphics]::FromImage($dst)
        $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $g.DrawImage($src, (New-Object System.Drawing.Rectangle 0, 0, $nw, $nh),
                     (New-Object System.Drawing.Rectangle $X, $Y, $W, $H),
                     [System.Drawing.GraphicsUnit]::Pixel)
        $g.Dispose()
        $dst.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
        $dst.Dispose()
    } finally { $src.Dispose() }

    $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmp)) ([Windows.Storage.StorageFile])
    $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])

    $lang = New-Object Windows.Globalization.Language "zh-Hans-CN"
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
    if ($null -eq $engine) { throw "OCR engine unavailable for zh-Hans-CN" }

    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    foreach ($line in @($result.Lines)) {
        $txt = ($line.Text -replace ' ', '')
        if ($txt.Length -eq 0) { continue }
        $w0 = @($line.Words)[0]
        $yy = [int]([double]$w0.BoundingRect.Y / $Scale) + $Y
        $xx = [int]([double]$w0.BoundingRect.X / $Scale) + $X
        $lines.Add(("{0}`t{1}`t{2}" -f $yy, $xx, $txt))
    }
    Remove-Item $tmp -ErrorAction SilentlyContinue
} catch {
    $lines.Add(("ERR`t0`t{0}" -f ($_.Exception.Message -replace "`r?`n", " ")))
}

[System.IO.File]::WriteAllLines($out, $lines, (New-Object System.Text.UTF8Encoding $false))
