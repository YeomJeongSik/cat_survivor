param([string]$Manifest = "$PSScriptRoot/../output/nyangi_art_v10/assets_manifest.json", [ValidateSet(52,64)][int]$FrameSize = 52)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$references = @([Drawing.Bitmap].Assembly.Location,[Drawing.Color].Assembly.Location,[Reflection.Assembly]::Load('System.Collections').Location)
$references += [Drawing.Bitmap].Assembly.GetReferencedAssemblies() | Where-Object Name -Like 'System.Private.Windows.*' | ForEach-Object { [Reflection.Assembly]::Load($_).Location }
Add-Type -ReferencedAssemblies $references -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
public static class WitchArtRebuild {
    public static void Process(string source, string reference, string destination, int frames, int size) {
        using (var original = new Bitmap(source))
        using (var silhouette = new Bitmap(reference))
        using (var result = new Bitmap(frames*64,64,PixelFormat.Format32bppArgb)) {
            if (original.Width!=frames*64 || silhouette.Width!=frames*64 || original.Height!=64 || silhouette.Height!=64)
                throw new ArgumentException("Mismatched animation frames");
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
                var core=new bool[64,64];int minHatY=64;
                for(int i=0;i<hatCoreCount;i++) { core[hatCore[i].X,hatCore[i].Y]=true;minHatY=Math.Min(minHatY,hatCore[i].Y); }
                // Fill each authored hat scanline, then draw a single clean outline around it.
                for(int y=0;y<64;y++) {
                    int left=64,right=-1;
                    for(int x=0;x<64;x++) if(core[x,y]) { left=Math.Min(left,x);right=Math.Max(right,x); }
                    if(right>=left) for(int x=left;x<=right;x++) core[x,y]=true;
                }
                for(int y=minHatY;y<63;y++) for(int x=1;x<63;x++)
                    for(int dy=-1;dy<=1;dy++) for(int dx=-1;dx<=1;dx++)
                        if(y+dy>=0 && y+dy<64 && core[x+dx,y+dy]) hat[x,y]=true;
                for(int y=0;y<64;y++) for(int x=0;x<64;x++) body[x,y]=silhouette.GetPixel(frame*64+x,y).A!=0;
                var clean=new Color[64,64];
                var fur=new Color[] {Color.FromArgb(255,42,48,63),Color.FromArgb(255,64,74,92),Color.FromArgb(255,87,100,120),Color.FromArgb(255,113,128,148),Color.FromArgb(255,146,161,180),Color.FromArgb(255,178,190,205)};
                var purplePalette=new Color[] {Color.FromArgb(255,52,32,70),Color.FromArgb(255,73,43,96),Color.FromArgb(255,100,61,132),Color.FromArgb(255,129,85,157)};
                for(int y=1;y<63;y++) for(int x=1;x<63;x++) {
                    if(body[x,y]) {
                        Color c=silhouette.GetPixel(frame*64+x,y);
                        double light=.299*c.R+.587*c.G+.114*c.B;
                        Color fill=fur[Math.Min(5,(int)(light/43))];
                        if(c.G>c.R*1.15 && c.G>c.B*1.1) fill=c;
                        if(!body[x-1,y] || !body[x+1,y] || !body[x,y-1] || !body[x,y+1]) fill=Color.FromArgb(255,26,30,40);
                        clean[x,y]=fill;
                    }
                    if(hat[x,y]) {
                        Color c=colors[x,y];
                        int light=(c.R+c.G+c.B)/3;
                        Color fill=purplePalette[Math.Min(3,light/45)];
                        if(c.A!=0 && light>155 && Math.Abs(c.R-c.G)<20) fill=Color.FromArgb(255,181,171,193);
                        if(!hat[x-1,y] || !hat[x+1,y] || !hat[x,y-1] || !hat[x,y+1]) fill=Color.FromArgb(255,38,24,55);
                        clean[x,y]=fill;
                    }
                }
                // Use nearest-neighbor at the requested body size; keep the foot pivot.
                int bottom=-1;
                for (int y=0;y<size;y++) for (int x=0;x<size;x++)
                    if (clean[(int)Math.Floor(x*64.0/size),(int)Math.Floor(y*64.0/size)].A!=0) bottom=Math.Max(bottom,y);
                int oy=57-bottom;
                for (int y=0;y<size;y++) for (int x=0;x<size;x++) {
                    Color c=clean[(int)Math.Floor(x*64.0/size),(int)Math.Floor(y*64.0/size)];
                    if (c.A==0) continue;
                    int tx=x+(64-size)/2,ty=y+oy;
                    if (tx<=0 || tx>=63 || ty<=0 || ty>=63) throw new ArgumentException("Clipped witch frame");
                    result.SetPixel(frame*64+tx,ty,c);
                }
            }
            result.Save(destination,ImageFormat.Png);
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
    [WitchArtRebuild]::Process($source,$reference,$destination,$entry.frames,$FrameSize)
    $entry.sha256=(Get-FileHash -LiteralPath $destination).Hash.ToLowerInvariant()
}
$spec | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $Manifest -Encoding utf8
Write-Output "Repainted witch body and hat within separate silhouettes for $($spec.entries.Count) animation sheets."
