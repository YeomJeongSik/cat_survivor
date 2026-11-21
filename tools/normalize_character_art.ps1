param([string]$Manifest = "$PSScriptRoot/../output/nyangi_art_v8/assets_manifest.json")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$drawingReferences = @([System.Drawing.Bitmap].Assembly.Location, [System.Drawing.Color].Assembly.Location)
$drawingReferences += [System.Drawing.Bitmap].Assembly.GetReferencedAssemblies() | Where-Object Name -Like 'System.Private.Windows.*' | ForEach-Object { [Reflection.Assembly]::Load($_).Location }
Add-Type -ReferencedAssemblies $drawingReferences -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
public static class CharacterSheetNormalizer {
    public static int[][] Process(string source, string destination, int frames, double scale) {
        using (var original = new Bitmap(source))
        using (var output = new Bitmap(frames * 64, 64, PixelFormat.Format32bppArgb)) {
            if (original.Width != frames * 64 || original.Height != 64)
                throw new ArgumentException("Unexpected source frame geometry: " + source);
            int size = (int)Math.Round(64 * scale, MidpointRounding.AwayFromZero);
            var boxes = new int[frames][];
            for (int index = 0; index < frames; index++) {
                var pixels = new Color[size, size];
                int bottom = -1;
                for (int y = 0; y < size; y++)
                    for (int x = 0; x < size; x++) {
                        int sx = Math.Min(63, (int)Math.Floor(x * 64.0 / size));
                        int sy = Math.Min(63, (int)Math.Floor(y * 64.0 / size));
                        Color pixel = original.GetPixel(index * 64 + sx, sy);
                        if (pixel.A != 0 && pixel.A != 255)
                            throw new ArgumentException("Partial alpha requires manual review: " + source);
                        pixels[x,y] = pixel;
                        if (pixel.A != 0) bottom = Math.Max(bottom,y);
                    }
                if (bottom < 0) throw new ArgumentException("Empty frame: " + source);
                int ox = 32 - (int)Math.Round(size / 2.0, MidpointRounding.AwayFromZero);
                int oy = 57 - bottom;
                int left = 64, top = 64, right = 0, end = 0;
                for (int y = 0; y < size; y++)
                    for (int x = 0; x < size; x++) {
                        Color pixel = pixels[x,y];
                        if (pixel.A == 0) continue; // Output's transparent pixels retain RGBA=(0,0,0,0).
                        int tx = x + ox, ty = y + oy;
                        if (tx <= 0 || tx >= 63 || ty <= 0 || ty >= 63)
                            throw new ArgumentException("Sprite would be clipped: " + source);
                        output.SetPixel(index * 64 + tx, ty, pixel);
                        left = Math.Min(left,tx); top = Math.Min(top,ty);
                        right = Math.Max(right,tx+1); end = Math.Max(end,ty+1);
                    }
                if (end != 58) throw new ArgumentException("Inconsistent foot baseline");
                boxes[index] = new int[] {left,top,right,end};
            }
            output.Save(destination,ImageFormat.Png);
            return boxes;
        }
    }
}
'@
$records = @()
$specification = Get-Content -LiteralPath $Manifest -Raw -Encoding utf8 | ConvertFrom-Json
$projectRoot = [IO.Path]::GetFullPath("$PSScriptRoot/..")
$outputRoot = Split-Path -Parent $Manifest
foreach ($entry in $specification.entries) {
    $source = Join-Path $projectRoot $entry.source_file
    $destination = Join-Path $outputRoot "png/$($entry.file)"
    if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.source_sha256) {
        throw "Original source changed: $source"
    }
    $directory = Split-Path -Parent $destination
    New-Item -ItemType Directory -Force -Path $directory | Out-Null
    $boxes = [CharacterSheetNormalizer]::Process($source, $destination, $entry.frames, $entry.normalization_scale)
    $entry.sha256 = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant()
    $records += @{file=$entry.file; bounds=$boxes; scale=$entry.normalization_scale}
}
$specification | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $Manifest -Encoding utf8
$audit = Join-Path $outputRoot 'geometry_audit.json'
$records | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $audit -Encoding utf8
Write-Output "Normalized $($records.Count) transparent sheets: 64x64 frames, foot baseline 58."
