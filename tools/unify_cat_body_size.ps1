$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath("$PSScriptRoot/..")
$folder=Join-Path $root 'output/nyangi_art_v11'
New-Item -ItemType Directory -Force $folder | Out-Null
$catalog=Get-Content "$root/output/nyangi_art_v8/assets_manifest.json" -Raw -Encoding utf8 | ConvertFrom-Json
$witch=Get-Content "$root/output/nyangi_art_v10/assets_manifest.json" -Raw -Encoding utf8 | ConvertFrom-Json
$catalog.version=11
$catalog | Add-Member -NotePropertyName sizing_basis -NotePropertyValue 'cat_body_excluding_accessories' -Force
foreach($entry in $catalog.entries) {
    $entry.normalization_scale=1.0
    $entry | Add-Member -NotePropertyName body_scale -NotePropertyValue 1.0 -Force
}
$manifest=Join-Path $folder 'assets_manifest.json'
$catalog | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $manifest -Encoding utf8
& "$PSScriptRoot/normalize_character_art.ps1" -Manifest $manifest
$witch.version=11
foreach($entry in $witch.entries) {
    $entry.normalization_scale=1.0
    $entry | Add-Member -NotePropertyName body_scale -NotePropertyValue 1.0 -Force
}
$witchManifest=Join-Path $folder 'witch_rebuild.json'
$witch | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $witchManifest -Encoding utf8
& "$PSScriptRoot/rebuild_witch_art.ps1" -Manifest $witchManifest -FrameSize 64
$witch=Get-Content -LiteralPath $witchManifest -Raw -Encoding utf8 | ConvertFrom-Json
$catalog=Get-Content -LiteralPath $manifest -Raw -Encoding utf8 | ConvertFrom-Json
$catalog.entries=@($catalog.entries | Where-Object { $_.file -notlike 'sprites/cat/witch/*' }) + @($witch.entries)
$catalog | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $manifest -Encoding utf8
Write-Output 'Five cats use native body scale 1.0; accessories do not determine body size.'
