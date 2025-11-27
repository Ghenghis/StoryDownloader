# ============================================================
# NATIVE AMERICAN CONTENT COLLECTION SCRIPT
# Target: 2GB of stories, audiobooks, books about Native Americans,
# Indian tribes, cowboys, wild west
# Focus: AUDIO content (MP3, audiobooks, spoken word)
# ============================================================

$ErrorActionPreference = "Continue"

# Configuration
$BaseDir = "G:\StoryDownloads\NativeAmerican_Collection"
$MaxSizeGB = 2
$MaxSizeBytes = $MaxSizeGB * 1024 * 1024 * 1024
$CurrentSize = 0

# Search terms for comprehensive coverage
$SearchTerms = @(
    "native american stories",
    "native american folklore",
    "native american legends",
    "indian tales",
    "american indian stories",
    "cherokee legends",
    "navajo stories",
    "sioux legends",
    "apache stories",
    "iroquois tales",
    "lakota legends",
    "ojibwe stories",
    "wild west stories",
    "cowboy stories",
    "frontier tales",
    "western stories audiobook"
)

# Create directory structure
$Directories = @(
    "$BaseDir\_AudioBooks",
    "$BaseDir\_Audio_MP3",
    "$BaseDir\_Books_EPUB",
    "$BaseDir\_Books_PDF",
    "$BaseDir\_Books_TXT",
    "$BaseDir\_Metadata",
    "$BaseDir\_Raw_Archives"
)

foreach ($dir in $Directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
}

# Logging
$LogFile = "$BaseDir\collection_log.txt"
function Write-Log {
    param($Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logMessage = "[$timestamp] $Message"
    Write-Host $logMessage
    Add-Content -Path $LogFile -Value $logMessage
}

Write-Log "Starting Native American Content Collection"
Write-Log "Target Size: $MaxSizeGB GB"
Write-Log "Output Directory: $BaseDir"

# ============================================================
# LIBRIVOX - FREE AUDIOBOOKS (PRIMARY AUDIO SOURCE)
# ============================================================
function Search-LibriVox {
    param($Query)
    
    Write-Log "Searching LibriVox for: $Query"
    $results = @()
    
    try {
        $encoded = [System.Web.HttpUtility]::UrlEncode($Query)
        $url = "https://librivox.org/api/feed/audiobooks?title=$encoded&format=json&extended=1"
        
        $response = Invoke-RestMethod -Uri $url -TimeoutSec 30
        
        if ($response.books) {
            foreach ($book in $response.books) {
                $results += @{
                    Title = $book.title
                    Author = $book.authors | ForEach-Object { "$($_.first_name) $($_.last_name)" } | Select-Object -First 1
                    Description = $book.description
                    DownloadUrl = $book.url_zip_file
                    Format = "mp3_zip"
                    Source = "LibriVox"
                    TotalTime = $book.totaltime
                    Language = $book.language
                }
            }
        }
        
        Write-Log "LibriVox found $($results.Count) audiobooks"
    }
    catch {
        Write-Log "LibriVox search failed: $_"
    }
    
    return $results
}

# ============================================================
# INTERNET ARCHIVE - MASSIVE ARCHIVE (AUDIO + TEXT)
# ============================================================
function Search-InternetArchive {
    param($Query, $MediaType = "audio")
    
    Write-Log "Searching Internet Archive ($MediaType) for: $Query"
    $results = @()
    
    try {
        $encoded = [System.Web.HttpUtility]::UrlEncode($Query)
        $url = "https://archive.org/advancedsearch.php?q=$encoded+AND+mediatype:$MediaType&fl=identifier,title,creator,description,format,downloads&rows=100&output=json"
        
        $response = Invoke-RestMethod -Uri $url -TimeoutSec 60
        
        if ($response.response.docs) {
            foreach ($doc in $response.response.docs) {
                $results += @{
                    Title = $doc.title
                    Author = $doc.creator
                    Description = $doc.description
                    Identifier = $doc.identifier
                    DownloadUrl = "https://archive.org/download/$($doc.identifier)"
                    Format = $MediaType
                    Source = "Internet Archive"
                    Downloads = $doc.downloads
                }
            }
        }
        
        Write-Log "Internet Archive found $($results.Count) items ($MediaType)"
    }
    catch {
        Write-Log "Internet Archive search failed: $_"
    }
    
    return $results
}

# ============================================================
# PROJECT GUTENBERG - PUBLIC DOMAIN BOOKS
# ============================================================
function Search-Gutenberg {
    param($Query)
    
    Write-Log "Searching Project Gutenberg for: $Query"
    $results = @()
    
    try {
        $encoded = [System.Web.HttpUtility]::UrlEncode($Query)
        $url = "https://gutendex.com/books/?search=$encoded"
        
        $response = Invoke-RestMethod -Uri $url -TimeoutSec 30
        
        if ($response.results) {
            foreach ($book in $response.results) {
                $epubUrl = $book.formats.'application/epub+zip'
                $txtUrl = $book.formats.'text/plain; charset=utf-8'
                $pdfUrl = $book.formats.'application/pdf'
                
                $results += @{
                    Title = $book.title
                    Author = ($book.authors | ForEach-Object { $_.name }) -join ", "
                    Subjects = $book.subjects -join "; "
                    EpubUrl = $epubUrl
                    TxtUrl = $txtUrl
                    PdfUrl = $pdfUrl
                    Format = "multiple"
                    Source = "Project Gutenberg"
                    DownloadCount = $book.download_count
                }
            }
        }
        
        Write-Log "Gutenberg found $($results.Count) books"
    }
    catch {
        Write-Log "Gutenberg search failed: $_"
    }
    
    return $results
}

# ============================================================
# DOWNLOAD FUNCTIONS
# ============================================================
function Get-SafeFileName {
    param($Name)
    $invalid = [System.IO.Path]::GetInvalidFileNameChars()
    $safe = $Name
    foreach ($char in $invalid) {
        $safe = $safe.Replace($char, '_')
    }
    return $safe.Substring(0, [Math]::Min($safe.Length, 150))
}

function Download-File {
    param($Url, $DestPath, $Description)
    
    if ($script:CurrentSize -ge $MaxSizeBytes) {
        Write-Log "Size limit reached, skipping: $Description"
        return $false
    }
    
    if (Test-Path $DestPath) {
        Write-Log "Already exists: $Description"
        $script:CurrentSize += (Get-Item $DestPath).Length
        return $true
    }
    
    try {
        Write-Log "Downloading: $Description"
        $webClient = New-Object System.Net.WebClient
        $webClient.Headers.Add("User-Agent", "StoryExtractionSystem/1.0 (Research; Educational)")
        $webClient.DownloadFile($Url, $DestPath)
        
        if (Test-Path $DestPath) {
            $size = (Get-Item $DestPath).Length
            $script:CurrentSize += $size
            $sizeMB = [math]::Round($size / 1MB, 2)
            $totalMB = [math]::Round($script:CurrentSize / 1MB, 2)
            Write-Log "Downloaded: $sizeMB MB (Total: $totalMB MB / $($MaxSizeGB * 1024) MB)"
            return $true
        }
    }
    catch {
        Write-Log "Download failed: $_ - $Url"
    }
    
    return $false
}

function Save-Metadata {
    param($Item, $FilePath)
    
    $metaPath = [System.IO.Path]::ChangeExtension($FilePath, ".meta.json")
    $Item | ConvertTo-Json -Depth 5 | Set-Content -Path $metaPath -Encoding UTF8
}

# ============================================================
# MAIN COLLECTION PROCESS
# ============================================================
$AllResults = @{
    LibriVox = @()
    InternetArchiveAudio = @()
    InternetArchiveTexts = @()
    Gutenberg = @()
}

$Stats = @{
    TotalSearches = 0
    TotalItemsFound = 0
    TotalDownloaded = 0
    AudioDownloaded = 0
    BooksDownloaded = 0
}

# Phase 1: Search all sources
Write-Log "========== PHASE 1: SEARCHING ALL SOURCES =========="

foreach ($term in $SearchTerms) {
    Write-Log "--- Searching for: $term ---"
    
    # LibriVox (Audiobooks - HIGH PRIORITY)
    $librivox = Search-LibriVox -Query $term
    $AllResults.LibriVox += $librivox
    
    # Internet Archive Audio
    $iaAudio = Search-InternetArchive -Query $term -MediaType "audio"
    $AllResults.InternetArchiveAudio += $iaAudio
    
    # Internet Archive Texts
    $iaTexts = Search-InternetArchive -Query $term -MediaType "texts"
    $AllResults.InternetArchiveTexts += $iaTexts
    
    # Project Gutenberg
    $gutenberg = Search-Gutenberg -Query $term
    $AllResults.Gutenberg += $gutenberg
    
    $Stats.TotalSearches++
    Start-Sleep -Seconds 1  # Rate limiting
}

# Remove duplicates
$AllResults.LibriVox = $AllResults.LibriVox | Sort-Object -Property Title -Unique
$AllResults.InternetArchiveAudio = $AllResults.InternetArchiveAudio | Sort-Object -Property Identifier -Unique
$AllResults.InternetArchiveTexts = $AllResults.InternetArchiveTexts | Sort-Object -Property Identifier -Unique
$AllResults.Gutenberg = $AllResults.Gutenberg | Sort-Object -Property Title -Unique

$Stats.TotalItemsFound = $AllResults.LibriVox.Count + $AllResults.InternetArchiveAudio.Count + 
                         $AllResults.InternetArchiveTexts.Count + $AllResults.Gutenberg.Count

Write-Log "========== SEARCH COMPLETE =========="
Write-Log "LibriVox Audiobooks: $($AllResults.LibriVox.Count)"
Write-Log "Internet Archive Audio: $($AllResults.InternetArchiveAudio.Count)"
Write-Log "Internet Archive Texts: $($AllResults.InternetArchiveTexts.Count)"
Write-Log "Project Gutenberg: $($AllResults.Gutenberg.Count)"
Write-Log "TOTAL ITEMS FOUND: $($Stats.TotalItemsFound)"

# Save search results
$AllResults | ConvertTo-Json -Depth 10 | Set-Content "$BaseDir\_Metadata\search_results.json" -Encoding UTF8

# Phase 2: Download (Priority: Audio First)
Write-Log "========== PHASE 2: DOWNLOADING (AUDIO PRIORITY) =========="

# Download LibriVox audiobooks first (highest priority for audio)
Write-Log "--- Downloading LibriVox Audiobooks ---"
foreach ($item in $AllResults.LibriVox) {
    if ($CurrentSize -ge $MaxSizeBytes) { break }
    if ($item.DownloadUrl) {
        $safeName = Get-SafeFileName -Name "$($item.Title) - $($item.Author)"
        $destPath = "$BaseDir\_AudioBooks\$safeName.zip"
        if (Download-File -Url $item.DownloadUrl -DestPath $destPath -Description $item.Title) {
            Save-Metadata -Item $item -FilePath $destPath
            $Stats.AudioDownloaded++
            $Stats.TotalDownloaded++
        }
    }
}

# Download Internet Archive Audio
Write-Log "--- Downloading Internet Archive Audio ---"
foreach ($item in $AllResults.InternetArchiveAudio) {
    if ($CurrentSize -ge $MaxSizeBytes) { break }
    if ($item.Identifier) {
        # Get file list for this item
        try {
            $filesUrl = "https://archive.org/metadata/$($item.Identifier)/files"
            $filesResponse = Invoke-RestMethod -Uri $filesUrl -TimeoutSec 30
            
            # Find MP3 files
            $mp3Files = $filesResponse.result | Where-Object { $_.name -match '\.mp3$' }
            
            foreach ($mp3 in $mp3Files | Select-Object -First 5) {
                if ($CurrentSize -ge $MaxSizeBytes) { break }
                
                $safeName = Get-SafeFileName -Name "$($item.Title) - $($mp3.name)"
                $destPath = "$BaseDir\_Audio_MP3\$safeName"
                $downloadUrl = "https://archive.org/download/$($item.Identifier)/$($mp3.name)"
                
                if (Download-File -Url $downloadUrl -DestPath $destPath -Description "$($item.Title) - $($mp3.name)") {
                    $Stats.AudioDownloaded++
                    $Stats.TotalDownloaded++
                }
            }
        }
        catch {
            Write-Log "Failed to get files for $($item.Identifier): $_"
        }
    }
    Start-Sleep -Milliseconds 500
}

# Download Gutenberg books (EPUB preferred)
Write-Log "--- Downloading Project Gutenberg Books ---"
foreach ($item in $AllResults.Gutenberg) {
    if ($CurrentSize -ge $MaxSizeBytes) { break }
    
    $safeName = Get-SafeFileName -Name "$($item.Title) - $($item.Author)"
    
    # Try EPUB first
    if ($item.EpubUrl) {
        $destPath = "$BaseDir\_Books_EPUB\$safeName.epub"
        if (Download-File -Url $item.EpubUrl -DestPath $destPath -Description "$($item.Title) (EPUB)") {
            Save-Metadata -Item $item -FilePath $destPath
            $Stats.BooksDownloaded++
            $Stats.TotalDownloaded++
        }
    }
    
    Start-Sleep -Milliseconds 300
}

# Download Internet Archive Texts (if space remains)
Write-Log "--- Downloading Internet Archive Texts ---"
foreach ($item in $AllResults.InternetArchiveTexts | Select-Object -First 50) {
    if ($CurrentSize -ge $MaxSizeBytes) { break }
    if ($item.Identifier) {
        try {
            $filesUrl = "https://archive.org/metadata/$($item.Identifier)/files"
            $filesResponse = Invoke-RestMethod -Uri $filesUrl -TimeoutSec 30
            
            # Find PDF or EPUB
            $bookFile = $filesResponse.result | Where-Object { $_.name -match '\.(pdf|epub)$' } | Select-Object -First 1
            
            if ($bookFile) {
                $ext = [System.IO.Path]::GetExtension($bookFile.name)
                $safeName = Get-SafeFileName -Name "$($item.Title)"
                $destPath = "$BaseDir\_Books_PDF\$safeName$ext"
                $downloadUrl = "https://archive.org/download/$($item.Identifier)/$($bookFile.name)"
                
                if (Download-File -Url $downloadUrl -DestPath $destPath -Description $item.Title) {
                    Save-Metadata -Item $item -FilePath $destPath
                    $Stats.BooksDownloaded++
                    $Stats.TotalDownloaded++
                }
            }
        }
        catch {
            Write-Log "Failed to get files for $($item.Identifier): $_"
        }
    }
    Start-Sleep -Milliseconds 500
}

# ============================================================
# FINAL REPORT
# ============================================================
Write-Log "========== COLLECTION COMPLETE =========="
Write-Log "Total Size Downloaded: $([math]::Round($CurrentSize / 1MB, 2)) MB"
Write-Log "Total Items Downloaded: $($Stats.TotalDownloaded)"
Write-Log "Audio Files Downloaded: $($Stats.AudioDownloaded)"
Write-Log "Books Downloaded: $($Stats.BooksDownloaded)"

# Generate summary
$Summary = @{
    CollectionDate = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Topic = "Native American Stories, Indian Tribes, Cowboys, Wild West"
    TargetSizeGB = $MaxSizeGB
    ActualSizeMB = [math]::Round($CurrentSize / 1MB, 2)
    Statistics = $Stats
    SearchTermsUsed = $SearchTerms
    Sources = @("LibriVox", "Internet Archive", "Project Gutenberg")
    Directory = $BaseDir
}

$Summary | ConvertTo-Json -Depth 5 | Set-Content "$BaseDir\_Metadata\collection_summary.json" -Encoding UTF8

Write-Log "Summary saved to: $BaseDir\_Metadata\collection_summary.json"
Write-Log "Collection saved to: $BaseDir"

# List what was downloaded
Write-Host "`n========== DOWNLOADED FILES ==========`n" -ForegroundColor Cyan

Get-ChildItem -Path $BaseDir -Recurse -File | Where-Object { $_.Extension -notmatch '\.(json|txt|log)$' } | ForEach-Object {
    $sizeMB = [math]::Round($_.Length / 1MB, 2)
    Write-Host "$($_.Directory.Name)\$($_.Name) - $sizeMB MB" -ForegroundColor Green
}
