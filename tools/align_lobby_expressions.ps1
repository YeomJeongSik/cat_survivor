param([string]$Folder='lobby_cats_happy_v1')
$ErrorActionPreference='Stop'
$projectRoot=[IO.Path]::GetFullPath("$PSScriptRoot/..")
Add-Type -AssemblyName System.Drawing
$drawingReferences=@([System.Drawing.Bitmap].Assembly.Location,[System.Drawing.Color].Assembly.Location)
$drawingReferences += [System.Drawing.Bitmap].Assembly.GetReferencedAssemblies() | Where-Object Name -Like 'System.Private.Windows.*' | ForEach-Object { [Reflection.Assembly]::Load($_).Location }
Add-Type -ReferencedAssemblies $drawingReferences -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
public static class LobbyExpressionAlignment {
    public static Rectangle Bounds(Bitmap image) {
        int left=image.Width,top=image.Height,right=0,bottom=0;
        for(int y=0;y<image.Height;y++) for(int x=0;x<image.Width;x++) {
            if(image.GetPixel(x,y).A<32) continue;
            left=Math.Min(left,x);top=Math.Min(top,y);
            right=Math.Max(right,x);bottom=Math.Max(bottom,y);
        }
        if(left>right || top>bottom) throw new Exception("Empty cat image");
        return Rectangle.FromLTRB(left,top,right+1,bottom+1);
    }
    public static string Align(string originalPath,string generatedPath,string outputPath) {
        using(var original=new Bitmap(originalPath))
        using(var generated=new Bitmap(generatedPath))
        using(var result=new Bitmap(original.Width,original.Height,PixelFormat.Format32bppArgb)) {
            Rectangle target=Bounds(original),source=Bounds(generated);
            float sx=(float)target.Width/source.Width,sy=(float)target.Height/source.Height;
            using(var graphics=Graphics.FromImage(result)) {
                graphics.CompositingMode=CompositingMode.SourceCopy;
                graphics.InterpolationMode=InterpolationMode.HighQualityBicubic;
                graphics.PixelOffsetMode=PixelOffsetMode.HighQuality;
                graphics.DrawImage(generated,new RectangleF(target.X-source.X*sx,target.Y-source.Y*sy,
                    generated.Width*sx,generated.Height*sy));
            }
            result.Save(outputPath,ImageFormat.Png);
            return String.Format("{0}x{1} -> {2}x{3}; alpha bounds {4} -> {5}",
                generated.Width,generated.Height,original.Width,original.Height,source,target);
        }
    }
}
'@
$portraits=(Get-Content "$projectRoot/assets/menu/lobby_cats_brush_v1.json" -Raw -Encoding utf8 | ConvertFrom-Json).portraits
foreach($cat in $portraits.PSObject.Properties) {
    $name=$cat.Name
    $original=Join-Path $projectRoot "assets/menu/$($cat.Value.image)"
    $generated=Join-Path $projectRoot "assets/menu/$Folder/generated/$name.png"
    $destination=Join-Path $projectRoot "assets/menu/$Folder/$name.png"
    $result=[LobbyExpressionAlignment]::Align($original,$generated,$destination)
    Write-Output "${name}: $result"
}
