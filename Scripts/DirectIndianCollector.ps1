# ============================================================
# DIRECT INDIAN/NATIVE AMERICAN CONTENT COLLECTOR
# NO AI DEPENDENCY - DIRECT API CALLS TO SOURCES
# Target: 10GB English content - Stories, Audiobooks, Books
# ============================================================

$ErrorActionPreference = "Continue"

# Configuration
$BaseDir = "G:\StoryDownloads\Indian_NativeAmerican_Collection"
$MaxSizeGB = 10
$MaxSizeBytes = $MaxSizeGB * 1GB
$script:CurrentSize = 0
$script:Downloads = @()
$script:Stats = @{ Searches=0; Found=0; Downloaded=0; AudioCount=0; BookCount=0 }

# Proven search terms for Native American content
$SearchTerms = @(
    "native american stories",
    "native american legends",
    "native american folklore",
    "indian fairy tales",
    "indian legends",
    "indian stories",
    "cherokee legends",
    "navajo stories",
    "sioux legends",
    "apache tales",
    "iroquois mythology",
    "lakota stories",
    "ojibwe legends",
    "cheyenne stories",
    "comanche tales",
    "pueblo mythology",
    "hopi legends",
    "creek indian",
    "blackfoot legends",
    "pawnee stories",
    "wild west stories",
    "cowboy tales",
    "frontier stories",
    "western audiobook",
    "Zitkala-Sa",
    "Charles Eastman indian",
    "Indian Why Stories",
    "American Indian Stories",
    "Old Indian Legends",
    "Indian Boyhood"
)

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "NATIVE AMERICAN CONTENT COLLECTOR" -ForegroundColor Cyan
Write-Host "Target: $MaxSizeGB GB | English Only | Audio Priority" -ForegroundColor Yellow
Write-Host "============================================" -ForegroundColor Cyan

# Create directories
$Folders = @("_AudioBooks", "_Audio_MP3", "_Books_EPUB", "_Books_PDF", "_Metadata")
foreach ($f in $Folders) {
    $path = Join-Path $BaseDir $f
    if (-not (Test-Path $path)) { New-Item -ItemType Directory -Path $path -Force | Out-Null }
}

$LogFile = Join-Path $BaseDir "download_log.txt"
function Log {
    param($Msg, $Color = "White")
    $ts = Get-Date -Format "HH:mm:ss"
    Write-Host "[$ts] $Msg" -ForegroundColor $Color
    Add-Content $LogFile "[$ts] $Msg"
}

function Get-SafeName {
    param($Name)
    if (-not $Name) { return "Unknown" }
    $invalid = [IO.Path]::GetInvalidFileNameChars()
    $safe = $Name.ToString()
    foreach ($c in $invalid) { $safe = $safe.Replace($c, '_') }
    $safe = $safe -replace '\s+', ' '
    return $safe.Substring(0, [Math]::Min($safe.Length, 100)).Trim()
}

function Download-File {
    param($Url, $Dest, $Name, $Type)
    
    if ($script:CurrentSize -ge $MaxSizeBytes) { 
        Log "SIZE LIMIT REACHED ($MaxSizeGB GB)" "Yellow"
        return $false 
    }
    if (Test-Path $Dest) { 
        $existSize = (Get-Item $Dest).Length
        $script:CurrentSize += $existSize
        return $true 
    }
    
    try {
        $wc = New-Object System.Net.WebClient
        $wc.Headers.Add("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StoryCollector/1.0")
        $wc.DownloadFile($Url, $Dest)
        
        if (Test-Path $Dest) {
            $size = (Get-Item $Dest).Length
            $script:CurrentSize += $size
            $sizeMB = [math]::Round($size/1MB, 2)
            $totalMB = [math]::Round($script:CurrentSize/1MB, 2)
            $totalGB = [math]::Round($script:CurrentSize/1GB, 2)
            
            $script:Downloads += [PSCustomObject]@{ Name=$Name; Path=$Dest; SizeMB=$sizeMB; Type=$Type }
            $script:Stats.Downloaded++
            if ($Type -match "Audio") { $script:Stats.AudioCount++ } else { $script:Stats.BookCount++ }
            
            Log "  OK: $sizeMB MB | Total: $totalGB GB / $MaxSizeGB GB" "Green"
            return $true
        }
    } catch {
        Log "  FAILED: $($_.Exception.Message)" "Red"
    }
    return $false
}

# ============================================================
# PHASE 1: SEARCH LIBRIVOX (AUDIOBOOKS - HIGHEST PRIORITY)
# ============================================================
Log "========== SEARCHING LIBRIVOX AUDIOBOOKS ==========" "Cyan"
$LibriVoxResults = @()

foreach ($term in $SearchTerms) {
    Log "LibriVox: $term" "White"
    $script:Stats.Searches++
    
    try {
        $encoded = [Uri]::EscapeDataString($term)
        $url = "https://librivox.org/api/feed/audiobooks?title=$encoded&format=json&extended=1"
        $resp = Invoke-RestMethod -Uri $url -TimeoutSec 30 -ErrorAction Stop
        
        if ($resp.books) {
            foreach ($book in $resp.books) {
                if ($book.language -eq "English" -and $book.url_zip_file) {
                    $LibriVoxResults += [PSCustomObject]@{
                        Title = $book.title
                        Author = ($book.authors | ForEach-Object { "$($_.first_name) $($_.last_name)" }) -join ", "
                        Url = $book.url_zip_file
                        Runtime = $book.totaltime
                    }
                    $script:Stats.Found++
                }
            }
            Log "  Found: $($resp.books.Count) audiobooks" "Green"
        }
    } catch {
        Log "  Error: $($_.Exception.Message)" "Yellow"
    }
    Start-Sleep -Milliseconds 300
}

$LibriVoxResults = $LibriVoxResults | Sort-Object Title -Unique
Log "LibriVox Total: $($LibriVoxResults.Count) unique audiobooks" "Cyan"

# ============================================================
# PHASE 2: SEARCH INTERNET ARCHIVE (AUDIO)
# ============================================================
Log "`n========== SEARCHING INTERNET ARCHIVE AUDIO ==========" "Cyan"
$IAAudioResults = @()

foreach ($term in $SearchTerms | Select-Object -First 20) {
    Log "IA Audio: $term" "White"
    $script:Stats.Searches++
    
    try {
        $encoded = [Uri]::EscapeDataString($term)
        $url = "https://archive.org/advancedsearch.php?q=$encoded AND mediatype:audio AND language:eng&fl=identifier,title,creator&rows=50&output=json"
        $resp = Invoke-RestMethod -Uri $url -TimeoutSec 60 -ErrorAction Stop
        
        if ($resp.response.docs) {
            foreach ($doc in $resp.response.docs) {
                $IAAudioResults += [PSCustomObject]@{
                    Title = $doc.title
                    Author = $doc.creator
                    Identifier = $doc.identifier
                }
                $script:Stats.Found++
            }
            Log "  Found: $($resp.response.docs.Count) items" "Green"
        }
    } catch {
        Log "  Error: $($_.Exception.Message)" "Yellow"
    }
    Start-Sleep -Milliseconds 500
}

$IAAudioResults = $IAAudioResults | Sort-Object Identifier -Unique
Log "IA Audio Total: $($IAAudioResults.Count) unique items" "Cyan"

# ============================================================
# PHASE 3: SEARCH PROJECT GUTENBERG (BOOKS)
# ============================================================
Log "`n========== SEARCHING PROJECT GUTENBERG ==========" "Cyan"
$GutenbergResults = @()

foreach ($term in $SearchTerms | Select-Object -First 20) {
    Log "Gutenberg: $term" "White"
    $script:Stats.Searches++
    
    try {
        $encoded = [Uri]::EscapeDataString($term)
        $url = "https://gutendex.com/books/?search=$encoded&languages=en"
        $resp = Invoke-RestMethod -Uri $url -TimeoutSec 30 -ErrorAction Stop
        
        if ($resp.results) {
            foreach ($book in $resp.results) {
                $GutenbergResults += [PSCustomObject]@{
                    Title = $book.title
                    Author = ($book.authors | ForEach-Object { $_.name }) -join ", "
                    EpubUrl = $book.formats.'application/epub+zip'
                    Downloads = $book.download_count
                }
                $script:Stats.Found++
            }
            Log "  Found: $($resp.results.Count) books" "Green"
        }
    } catch {
        Log "  Error: $($_.Exception.Message)" "Yellow"
    }
    Start-Sleep -Milliseconds 300
}

$GutenbergResults = $GutenbergResults | Sort-Object Title -Unique
Log "Gutenberg Total: $($GutenbergResults.Count) unique books" "Cyan"

# ============================================================
# PHASE 4: SEARCH INTERNET ARCHIVE (TEXTS/BOOKS)
# ============================================================
Log "`n========== SEARCHING INTERNET ARCHIVE TEXTS ==========" "Cyan"
$IATextResults = @()

foreach ($term in $SearchTerms | Select-Object -First 15) {
    Log "IA Texts: $term" "White"
    $script:Stats.Searches++
    
    try {
        $encoded = [Uri]::EscapeDataString($term)
        $url = "https://archive.org/advancedsearch.php?q=$encoded AND mediatype:texts AND language:eng&fl=identifier,title,creator&rows=50&output=json"
        $resp = Invoke-RestMethod -Uri $url -TimeoutSec 60 -ErrorAction Stop
        
        if ($resp.response.docs) {
            foreach ($doc in $resp.response.docs) {
                $IATextResults += [PSCustomObject]@{
                    Title = $doc.title
                    Author = $doc.creator
                    Identifier = $doc.identifier
                }
                $script:Stats.Found++
            }
            Log "  Found: $($resp.response.docs.Count) texts" "Green"
        }
    } catch {
        Log "  Error: $($_.Exception.Message)" "Yellow"
    }
    Start-Sleep -Milliseconds 500
}

$IATextResults = $IATextResults | Sort-Object Identifier -Unique
Log "IA Texts Total: $($IATextResults.Count) unique texts" "Cyan"

# Save search results
$SearchResults = @{
    LibriVox = $LibriVoxResults
    IAAudio = $IAAudioResults
    Gutenberg = $GutenbergResults
    IATexts = $IATextResults
    TotalFound = $LibriVoxResults.Count + $IAAudioResults.Count + $GutenbergResults.Count + $IATextResults.Count
}
$SearchResults | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $BaseDir "_Metadata\search_results.json")

Log "`n========== TOTAL FOUND: $($SearchResults.TotalFound) items ==========" "Green"

# ============================================================
# PHASE 5: DOWNLOAD (AUDIO PRIORITY)
# ============================================================
Log "`n========== DOWNLOADING - AUDIO PRIORITY ==========" "Cyan"

# Download LibriVox audiobooks first
Log "--- LibriVox Audiobooks ($($LibriVoxResults.Count)) ---" "Yellow"
foreach ($item in $LibriVoxResults) {
    if ($script:CurrentSize -ge $MaxSizeBytes) { break }
    
    $safeName = Get-SafeName $item.Title
    $dest = Join-Path "$BaseDir\_AudioBooks" "$safeName.zip"
    
    Log "Downloading: $($item.Title)" "White"
    Download-File -Url $item.Url -Dest $dest -Name $item.Title -Type "AudioBook"
    Start-Sleep -Milliseconds 200
}

# Download Internet Archive Audio
Log "`n--- Internet Archive Audio ($($IAAudioResults.Count)) ---" "Yellow"
foreach ($item in $IAAudioResults) {
    if ($script:CurrentSize -ge $MaxSizeBytes) { break }
    
    try {
        $filesUrl = "https://archive.org/metadata/$($item.Identifier)/files"
        $filesResp = Invoke-RestMethod -Uri $filesUrl -TimeoutSec 30 -ErrorAction Stop
        
        $audioFiles = $filesResp.result | Where-Object { $_.name -match '\.(mp3|ogg|m4a|flac)$' } | Select-Object -First 3
        
        foreach ($f in $audioFiles) {
            if ($script:CurrentSize -ge $MaxSizeBytes) { break }
            
            $safeName = Get-SafeName "$($item.Title)_$($f.name)"
            $dest = Join-Path "$BaseDir\_Audio_MP3" $safeName
            $url = "https://archive.org/download/$($item.Identifier)/$($f.name)"
            
            Log "Downloading: $($item.Title) - $($f.name)" "White"
            Download-File -Url $url -Dest $dest -Name "$($item.Title) - $($f.name)" -Type "Audio"
        }
    } catch {
        Log "  Skip: $($item.Identifier) - $($_.Exception.Message)" "Yellow"
    }
    Start-Sleep -Milliseconds 300
}

# Download Gutenberg books
Log "`n--- Project Gutenberg Books ($($GutenbergResults.Count)) ---" "Yellow"
foreach ($item in $GutenbergResults | Where-Object { $_.EpubUrl }) {
    if ($script:CurrentSize -ge $MaxSizeBytes) { break }
    
    $safeName = Get-SafeName $item.Title
    $dest = Join-Path "$BaseDir\_Books_EPUB" "$safeName.epub"
    
    Log "Downloading: $($item.Title)" "White"
    Download-File -Url $item.EpubUrl -Dest $dest -Name $item.Title -Type "Book"
    Start-Sleep -Milliseconds 150
}

# Download IA Texts if space remains
if ($script:CurrentSize -lt $MaxSizeBytes) {
    Log "`n--- Internet Archive Texts ($($IATextResults.Count)) ---" "Yellow"
    foreach ($item in $IATextResults | Select-Object -First 100) {
        if ($script:CurrentSize -ge $MaxSizeBytes) { break }
        
        try {
            $filesUrl = "https://archive.org/metadata/$($item.Identifier)/files"
            $filesResp = Invoke-RestMethod -Uri $filesUrl -TimeoutSec 30 -ErrorAction Stop
            
            $bookFile = $filesResp.result | Where-Object { $_.name -match '\.(pdf|epub)$' } | Select-Object -First 1
            
            if ($bookFile) {
                $ext = [IO.Path]::GetExtension($bookFile.name)
                $safeName = Get-SafeName $item.Title
                $folder = if ($ext -eq ".epub") { "_Books_EPUB" } else { "_Books_PDF" }
                $dest = Join-Path "$BaseDir\$folder" "$safeName$ext"
                $url = "https://archive.org/download/$($item.Identifier)/$($bookFile.name)"
                
                Log "Downloading: $($item.Title)" "White"
                Download-File -Url $url -Dest $dest -Name $item.Title -Type "Book"
            }
        } catch {}
        Start-Sleep -Milliseconds 300
    }
}

# ============================================================
# FINAL SUMMARY
# ============================================================
$totalGB = [math]::Round($script:CurrentSize/1GB, 2)
$totalMB = [math]::Round($script:CurrentSize/1MB, 2)

Log "`n============================================" "Green"
Log "COLLECTION COMPLETE" "Green"
Log "============================================" "Green"
Log "Total Downloaded: $totalGB GB ($totalMB MB)" "Cyan"
Log "Files Downloaded: $($script:Stats.Downloaded)" "Cyan"
Log "  - Audio Files: $($script:Stats.AudioCount)" "Yellow"
Log "  - Book Files: $($script:Stats.BookCount)" "Yellow"
Log "Location: $BaseDir" "White"

# Save final summary
$Summary = @{
    Date = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Topic = "Native American / Indian Stories, Legends, Wild West (English Only)"
    TargetSizeGB = $MaxSizeGB
    ActualSizeGB = $totalGB
    ActualSizeMB = $totalMB
    Statistics = $script:Stats
    Downloads = $script:Downloads
}
$Summary | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $BaseDir "_Metadata\final_summary.json")

Log "`nDownloaded Files:" "Yellow"
$script:Downloads | ForEach-Object { 
    Log "  [$($_.Type)] $($_.Name) - $($_.SizeMB) MB" "Gray" 
}

Write-Host "`n========== DONE ==========" -ForegroundColor Green
