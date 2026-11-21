param([string]$Manifest = "$PSScriptRoot/../output/nyangi_art_v9/assets_manifest.json")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$references = @([Drawing.Bitmap].Assembly.Location,[Drawing.Color].Assembly.Location,[Reflection.Assembly]::Load('System.Collections').Location)
$references += [Drawing.Bitmap].Assembly.GetReferencedAssemblies() | Where-Object Name -Like 'System.Private.Windows.*' | ForEach-Object { [Reflection.Assembly]::Load($_).Location }
Add-Type -ReferencedAssemblies $references -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
public static class WitchCutout {
    public static int[] Process(string source, string reference, string destination, int frames) {
        using (var original = new Bitmap(source))
        using (var silhouette = new Bitmap(reference))
        using (var result = new Bitmap(frames*64,64,PixelFormat.Format32bppArgb)) {
            if (original.Width!=frames*64 || silhouette.Width!=frames*64 || original.Height!=64 || silhouette.Height!=64)
                throw new ArgumentException("Mismatched animation frames");
            int removed=0, restored=0;
            for (int frame=0;frame<frames;frame++) {
                var purple=new bool[64,64]; var visited=new bool[64,64];
                var colors=new Color[64,64];
                for (int y=0;y<64;y++) for (int x=0;x<64;x++) {
                    Color c=original.GetPixel(frame*64+x,y); colors[x,y]=c;
                    purple[x,y]=c.A!=0 && c.R>c.G+5 && c.B>c.G+12;
                }
                var hatCore=new Point[4096]; int hatCoreCount=0;
                for (int y=0;y<64;y++) for (int x=0;x<64;x++) {
                    if (!purple[x,y] || visited[x,y]) continue;
                    var component=new Point[4096];int count=1,head=0;
                    component[0]=new Point(x,y);visited[x,y]=true;
                    while (head<count) {
                        Point p=component[head++];
                        // Bridge dark hat seams, but exclude detached color specks around the body.
                        for (int dy=-2;dy<=2;dy++) for (int dx=-2;dx<=2;dx++) {
                            int nx=p.X+dx,ny=p.Y+dy;
                            if (nx<0 || ny<0 || nx>=64 || ny>=64 || visited[nx,ny] || !purple[nx,ny]) continue;
                            visited[nx,ny]=true;component[count++]=new Point(nx,ny);
                        }
                    }
                    if (count>hatCoreCount) { hatCore=component;hatCoreCount=count; }
                }
                if (hatCoreCount<20) throw new ArgumentException("Hat needs manual review: "+source);
                var hat=new bool[64,64];var body=new bool[64,64];
                for (int point=0;point<hatCoreCount;point++) for (int dy=-2;dy<=2;dy++) for (int dx=-2;dx<=2;dx++) {
                    Point p=hatCore[point];
                    int x=p.X+dx,y=p.Y+dy;
                    if (x>=0 && y>=0 && x<64 && y<64 && colors[x,y].A!=0) hat[x,y]=true;
                }
                for (int y=0;y<64;y++) for (int x=0;x<64;x++) body[x,y]=silhouette.GetPixel(frame*64+x,y).A!=0 && colors[x,y].A!=0;
                var clean=new Color[64,64];
                for (int y=0;y<64;y++) for (int x=0;x<64;x++) {
                    if (!body[x,y] && !hat[x,y]) {
                        if (colors[x,y].A!=0) removed++;
                        continue;
                    }
                    clean[x,y]=colors[x,y];
                }
                // Use the same fixed nearest-neighbor normalization as v8; keep the foot pivot.
                const int size=52;int bottom=-1;
                for (int y=0;y<size;y++) for (int x=0;x<size;x++)
                    if (clean[(int)Math.Floor(x*64.0/size),(int)Math.Floor(y*64.0/size)].A!=0) bottom=Math.Max(bottom,y);
                int oy=57-bottom;
                for (int y=0;y<size;y++) for (int x=0;x<size;x++) {
                    Color c=clean[(int)Math.Floor(x*64.0/size),(int)Math.Floor(y*64.0/size)];
                    if (c.A==0) continue;
                    int tx=x+6,ty=y+oy;
                    if (tx<=0 || tx>=63 || ty<=0 || ty>=63) throw new ArgumentException("Clipped witch frame");
                    result.SetPixel(frame*64+tx,ty,c);
                }
            }
            result.Save(destination,ImageFormat.Png);
            return new int[] {removed,restored};
        }
    }
}
'@
$root=[IO.Path]::GetFullPath("$PSScriptRoot/..")
$spec=Get-Content -LiteralPath $Manifest -Raw -Encoding utf8 | ConvertFrom-Json
$folder=Split-Path -Parent $Manifest
foreach ($entry in $spec.entries) {
    $source=Join-Path $root $entry.source_file
    $reference=Join-Path $root $entry.reference_file
    if ((Get-FileHash -LiteralPath $source).Hash.ToLowerInvariant() -ne $entry.source_sha256 -or (Get-FileHash -LiteralPath $reference).Hash.ToLowerInvariant() -ne $entry.reference_sha256) { throw 'Source changed; review before processing.' }
    $destination=Join-Path $folder "png/$($entry.file)"
    New-Item -ItemType Directory -Force (Split-Path -Parent $destination) | Out-Null
    $counts=[WitchCutout]::Process($source,$reference,$destination,$entry.frames)
    $entry.removed_pixels=$counts[0];$entry.restored_pixels=$counts[1]
    $entry.sha256=(Get-FileHash -LiteralPath $destination).Hash.ToLowerInvariant()
}
$spec | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $Manifest -Encoding utf8
Write-Output "Rebuilt witch silhouettes for $($spec.entries.Count) animation sheets."
