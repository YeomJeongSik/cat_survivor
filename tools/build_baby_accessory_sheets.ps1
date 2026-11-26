$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$refs = @([System.Drawing.Bitmap].Assembly.Location, [System.Drawing.Color].Assembly.Location)
$refs += [System.Drawing.Bitmap].Assembly.GetReferencedAssemblies() | Where-Object Name -Like 'System.Private.Windows.*' | ForEach-Object { [Reflection.Assembly]::Load($_).Location }
Add-Type -ReferencedAssemblies $refs -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
public static class BabyAccessorySheets {
    static Bitmap Component(bool pacifier) {
        string[] rows=pacifier?new[]{
            ".OO...OO.","OBBO.OBBO","OBCBOBCBO",".OBBABBO.",
            "..OAAAO..","..OA.AO..","..OAAAO..","...OOO..."
        }:new[]{
            "OO....OO.","OPPO.OPPO","OPPPOPPPO",".OPOOPOO.",
            "..OPPO...","..OPOPO..","..OO.OO.."
        };
        var result=new Bitmap(9,rows.Length,PixelFormat.Format32bppArgb);
        for(int y=0;y<rows.Length;y++) for(int x=0;x<9;x++) {
            Color c=Color.Transparent;
            switch(rows[y][x]) {
                case 'O':c=Color.FromArgb(20,21,29);break;
                case 'P':c=Color.FromArgb(232,142,150);break;
                case 'B':c=Color.FromArgb(94,134,160);break;
                case 'A':c=Color.FromArgb(242,181,105);break;
                case 'C':c=Color.FromArgb(255,245,229);break;
            }
            result.SetPixel(x,y,c);
        }
        return result;
    }
    static void Stamp(Bitmap output,Bitmap component,int frame,int cx,int cy,double angle) {
        double a=angle*Math.PI/180, co=Math.Cos(a), si=Math.Sin(a);
        for(int y=-8;y<=8;y++) for(int x=-8;x<=8;x++) {
            int sx=(int)Math.Floor(co*x+si*y+component.Width/2.0);
            int sy=(int)Math.Floor(-si*x+co*y+component.Height/2.0);
            if(sx<0||sy<0||sx>=component.Width||sy>=component.Height) continue;
            var c=component.GetPixel(sx,sy);if(c.A==0) continue;
            int tx=cx+x,ty=cy+y;
            if(tx<=0||tx>=63||ty<=0||ty>57) throw new Exception("Accessory clipped at frame "+frame);
            output.SetPixel(frame*64+tx,ty,c);
        }
    }
    public static void Build(string source,string dest,int[][] noses,bool dying) {
        using(var src=new Bitmap(source)) using(var output=new Bitmap(src.Width,64,PixelFormat.Format32bppArgb))
        using(var bow=Component(false)) using(var pacifier=Component(true)) {
            if(src.Width!=noses.Length*64) throw new Exception("Frame count mismatch");
            for(int y=0;y<64;y++) for(int x=0;x<src.Width;x++) {
                var c=src.GetPixel(x,y);if(c.A==0) continue;
                output.SetPixel(x,y,c);
            }
            for(int i=0;i<noses.Length;i++) {
                int nx=noses[i][0],ny=noses[i][1];bool lying=dying&&i>=2;
                Stamp(output,bow,i,nx-(lying?6:2),ny-(lying?7:10),lying?40:0);
                Stamp(output,pacifier,i,Math.Min(58,nx+1),Math.Min(54,ny+4),lying?-55:0);
            }
            output.Save(dest,ImageFormat.Png);
        }
    }
}
'@
$root = [IO.Path]::GetFullPath("$PSScriptRoot/..")
$target = Join-Path $root 'assets/characters/baby_accessories_pixel_v2'
New-Item -ItemType Directory -Force -Path $target | Out-Null
$anchors = @{
 idle=@(@(43,38),@(44,38),@(45,38),@(43,38),@(43,38),@(44,38),@(45,38),@(45,38))
 walk=@(@(49,40),@(49,40),@(49,40),@(50,40),@(50,40),@(50,40),@(48,40),@(50,41))
 jump=@(@(49,45),@(49,46),@(50,38),@(54,38),@(47,44),@(50,44),@(48,45),@(47,44))
 fall=@(@(47,46),@(49,45),@(47,43),@(46,43),@(47,43),@(46,40),@(44,45),@(47,47))
 dash=@(@(53,45),@(52,46),@(51,46),@(50,46),@(50,45),@(50,46),@(45,46),@(47,46))
 attack=@(@(47,36),@(48,35),@(44,35),@(46,36),@(48,35),@(45,37),@(46,37),@(44,37))
 hit=@(@(48,38),@(46,47),@(45,42),@(47,43))
 dead=@(@(45,38),@(48,41),@(53,49),@(54,50),@(55,51),@(54,52),@(56,53))
 groom=@(@(44,34),@(45,35),@(42,36),@(46,36),@(43,39),@(44,39),@(44,36),@(45,35))
}
$sourceManifest = Get-Content -LiteralPath (Join-Path $root 'output/nyangi_art_v11/assets_manifest.json') -Raw | ConvertFrom-Json
$entries = @()
foreach($entry in $sourceManifest.entries | Where-Object file -Like 'sprites/cat/baby/*') {
    $state = [IO.Path]::GetFileNameWithoutExtension($entry.file)
    $source = Join-Path $root ('output/nyangi_art_v11/png/'+$entry.file)
    $dest = Join-Path $target ($state+'.png')
    [BabyAccessorySheets]::Build($source,$dest,[int[][]]$anchors[$state],($state -eq 'dead'))
    $entries += @{file=$entry.file;image="characters/baby_accessories_pixel_v2/$state.png";frames=$entry.frames;fps=$entry.fps;loop=$entry.loop;frame_width=64;frame_height=64;pivot=@(32,58);anchors=$anchors[$state];sha256=(Get-FileHash -LiteralPath $dest).Hash.ToLowerInvariant()}
}
@{entries=$entries;source='output/nyangi_art_v11';style='Original pixel body unchanged; native 1px outline and five-color accessory patterns, no resampling';accessory_palette=@(@(20,21,29),@(232,142,150),@(94,134,160),@(242,181,105),@(255,245,229));design_reference='assets/menu/lobby_cats_brush_v1/baby_ribbon_v5.png'} | ConvertTo-Json -Depth 9 | Set-Content -LiteralPath (Join-Path $target 'manifest.json') -Encoding utf8
Write-Output "Built $($entries.Count) baby sheets; original frames, timing and pivot preserved."
