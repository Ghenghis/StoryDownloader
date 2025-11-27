# ============================================================
# MULTI-AI POWERED INDIAN/NATIVE AMERICAN CONTENT COLLECTOR
# Uses: OpenAI GPT-4, Anthropic Claude, LM Studio (local)
# Focus: English content - stories, audiobooks, all formats
# ============================================================

$ErrorActionPreference = "Continue"

# Load API keys from .env.local
$EnvFile = "G:\Github\complete_story_project\StoryDownloader\.env.local"
$Config = @{}
Get-Content $EnvFile | ForEach-Object {
    if ($_ -match '^([^#=]+)=(.*)$') {
        $Config[$Matches[1].Trim()] = $Matches[2].Trim()
    }
}

# API Keys
$OpenAIKey = $Config["OPENAI_API_KEY"]
$AnthropicKey = $Config["ANTHROPIC_API_KEY"]
$LMStudioUrl = if ($Config["LMSTUDIO_API_BASE_URL"]) { $Config["LMSTUDIO_API_BASE_URL"] } else { "http://192.168.0.3:1234" }

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "MULTI-AI INDIAN CONTENT COLLECTOR" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "OpenAI Key: $(if($OpenAIKey){'LOADED'}else{'NOT FOUND'})" -ForegroundColor $(if($OpenAIKey){'Green'}else{'Red'})
Write-Host "Anthropic Key: $(if($AnthropicKey){'LOADED'}else{'NOT FOUND'})" -ForegroundColor $(if($AnthropicKey){'Green'}else{'Red'})
Write-Host "LM Studio: $LMStudioUrl" -ForegroundColor Yellow
Write-Host ""

# Collection settings
$BaseDir = "G:\StoryDownloads\Indian_NativeAmerican_Collection"
$MaxSizeGB = 10
$MaxSizeBytes = $MaxSizeGB * 1GB
$script:CurrentSize = 0
$script:Downloads = @()

# Create directories
$Folders = @("_AudioBooks", "_Audio_MP3", "_Audio_OGG", "_Books_EPUB", "_Books_PDF", "_Books_TXT", "_Video", "_Metadata", "_AI_Analysis")
foreach ($f in $Folders) {
    $path = Join-Path $BaseDir $f
    if (-not (Test-Path $path)) { New-Item -ItemType Directory -Path $path -Force | Out-Null }
}

$LogFile = Join-Path $BaseDir "collection_log.txt"
function Log {
    param($Msg, $Color = "White")
    $ts = Get-Date -Format "HH:mm:ss"
    Write-Host "[$ts] $Msg" -ForegroundColor $Color
    Add-Content $LogFile "[$ts] $Msg"
}

# ============================================================
# AI PROVIDER FUNCTIONS
# ============================================================

function Call-OpenAI {
    param($Prompt, $System = "You are a helpful assistant.")
    
    if (-not $OpenAIKey) { return $null }
    
    try {
        $headers = @{
            "Authorization" = "Bearer $OpenAIKey"
            "Content-Type" = "application/json"
        }
        $body = @{
            model = "gpt-4-turbo"
            messages = @(
                @{ role = "system"; content = $System }
                @{ role = "user"; content = $Prompt }
            )
            temperature = 0.3
            max_tokens = 3000
        } | ConvertTo-Json -Depth 5
        
        $response = Invoke-RestMethod -Uri "https://api.openai.com/v1/chat/completions" `
            -Method POST -Headers $headers -Body $body -TimeoutSec 120
        
        return $response.choices[0].message.content
    }
    catch {
        Log "OpenAI error: $($_.Exception.Message)" "Red"
        return $null
    }
}

function Call-Anthropic {
    param($Prompt, $System = "You are a helpful assistant.")
    
    if (-not $AnthropicKey) { return $null }
    
    try {
        $headers = @{
            "x-api-key" = $AnthropicKey
            "anthropic-version" = "2023-06-01"
            "Content-Type" = "application/json"
        }
        $body = @{
            model = "claude-3-5-sonnet-20241022"
            max_tokens = 3000
            system = $System
            messages = @(
                @{ role = "user"; content = $Prompt }
            )
        } | ConvertTo-Json -Depth 5
        
        $response = Invoke-RestMethod -Uri "https://api.anthropic.com/v1/messages" `
            -Method POST -Headers $headers -Body $body -TimeoutSec 120
        
        return $response.content[0].text
    }
    catch {
        Log "Anthropic error: $($_.Exception.Message)" "Red"
        return $null
    }
}

function Call-LMStudio {
    param($Prompt, $System = "You are a helpful assistant.")
    
    try {
        $body = @{
            model = "local-model"
            messages = @(
                @{ role = "system"; content = $System }
                @{ role = "user"; content = $Prompt }
            )
            temperature = 0.3
            max_tokens = 2000
        } | ConvertTo-Json -Depth 5
        
        $response = Invoke-RestMethod -Uri "$LMStudioUrl/v1/chat/completions" `
            -Method POST -Body $body -ContentType "application/json" -TimeoutSec 120
        
        return $response.choices[0].message.content
    }
    catch {
        return $null
    }
}

# Use best available AI
function Call-BestAI {
    param($Prompt, $System = "You are a helpful assistant.", $PreferredProvider = "anthropic")
    
    Log "Calling AI ($PreferredProvider)..." "Cyan"
    
    $result = $null
    
    switch ($PreferredProvider) {
        "anthropic" {
            $result = Call-Anthropic -Prompt $Prompt -System $System
            if (-not $result) { $result = Call-OpenAI -Prompt $Prompt -System $System }
            if (-not $result) { $result = Call-LMStudio -Prompt $Prompt -System $System }
        }
        "openai" {
            $result = Call-OpenAI -Prompt $Prompt -System $System
            if (-not $result) { $result = Call-Anthropic -Prompt $Prompt -System $System }
            if (-not $result) { $result = Call-LMStudio -Prompt $Prompt -System $System }
        }
        default {
            $result = Call-LMStudio -Prompt $Prompt -System $System
            if (-not $result) { $result = Call-Anthropic -Prompt $Prompt -System $System }
            if (-not $result) { $result = Call-OpenAI -Prompt $Prompt -System $System }
        }
    }
    
    return $result
}

# ============================================================
# STEP 1: AI GENERATES COMPREHENSIVE SEARCH STRATEGY
# ============================================================
Log "========== STEP 1: AI SEARCH STRATEGY ==========" "Green"

$strategyPrompt = @"
I need to find FREE, PUBLIC DOMAIN, ENGLISH-LANGUAGE content about:
- Native American stories, legends, folklore
- American Indian tribes (Cherokee, Navajo, Sioux, Apache, Iroquois, Lakota, Ojibwe, Cheyenne, Comanche, etc.)
- Wild West, cowboys, frontier stories
- Indian wars, treaties, history
- Traditional tales, oral histories, mythology

Generate 25 highly specific search queries that will find the most content on:
- Internet Archive (archive.org)
- LibriVox (free audiobooks)
- Project Gutenberg (free ebooks)

Include:
1. Specific tribe names with "stories" or "legends"
2. Famous authors who wrote about Native Americans (e.g., Zitkala-Sa, Charles Eastman)
3. Historical documents and speeches
4. Audiobook-specific searches
5. Folklore and mythology terms

IMPORTANT: Only English content. Format as a simple list, one query per line.
"@

$searchStrategy = Call-BestAI -Prompt $strategyPrompt -System "You are an expert librarian specializing in Native American literature and history." -PreferredProvider "anthropic"

if ($searchStrategy) {
    $SearchTerms = $searchStrategy -split "`n" | Where-Object { $_.Trim() -ne "" -and $_ -notmatch "^\d+\." } | ForEach-Object { $_.Trim().TrimStart("- ") } | Select-Object -First 25
    Log "AI generated $($SearchTerms.Count) search queries" "Green"
    $SearchTerms | ForEach-Object { Log "  - $_" "Gray" }
}
else {
    Log "Using fallback search terms" "Yellow"
    $SearchTerms = @(
        "Native American legends folklore",
        "Cherokee stories legends",
        "Navajo tales folklore",
        "Sioux Lakota legends",
        "Apache stories",
        "Iroquois tales mythology",
        "American Indian fairy tales",
        "Wild West frontier stories",
        "Zitkala-Sa American Indian Stories",
        "Charles Eastman Indian",
        "Indian Why Stories",
        "Myths Native American",
        "cowboy western audiobook"
    )
}

# Save AI analysis
$searchStrategy | Set-Content (Join-Path $BaseDir "_AI_Analysis\search_strategy.txt")

# ============================================================
# STEP 2: SEARCH ALL SOURCES
# ============================================================
Log "`n========== STEP 2: SEARCHING SOURCES ==========" "Green"

$AllResults = @{
    LibriVox = @()
    InternetArchiveAudio = @()
    InternetArchiveTexts = @()
    Gutenberg = @()
}

foreach ($term in $SearchTerms) {
    Log "Searching: $term" "White"
    
    # LibriVox
    try {
        $encoded = [Uri]::EscapeDataString($term)
        $url = "https://librivox.org/api/feed/audiobooks?title=$encoded&format=json&extended=1"
        $resp = Invoke-RestMethod -Uri $url -TimeoutSec 30 -ErrorAction SilentlyContinue
        if ($resp.books) {
            foreach ($b in $resp.books) {
                if ($b.language -eq "English") {
                    $AllResults.LibriVox += [PSCustomObject]@{
                        Title = $b.title
                        Author = ($b.authors | ForEach-Object { "$($_.first_name) $($_.last_name)" }) -join ", "
                        Url = $b.url_zip_file
                        Runtime = $b.totaltime
                        Source = "LibriVox"
                    }
                }
            }
            Log "  LibriVox: $($resp.books.Count) found" "Green"
        }
    } catch {}
    
    # Internet Archive Audio
    try {
        $encoded = [Uri]::EscapeDataString("$term AND language:eng")
        $url = "https://archive.org/advancedsearch.php?q=$encoded AND mediatype:audio&fl=identifier,title,creator,description&rows=100&output=json"
        $resp = Invoke-RestMethod -Uri $url -TimeoutSec 60 -ErrorAction SilentlyContinue
        if ($resp.response.docs) {
            foreach ($d in $resp.response.docs) {
                $AllResults.InternetArchiveAudio += [PSCustomObject]@{
                    Title = $d.title
                    Author = $d.creator
                    Identifier = $d.identifier
                    Source = "IA_Audio"
                }
            }
            Log "  IA Audio: $($resp.response.docs.Count) found" "Green"
        }
    } catch {}
    
    # Internet Archive Texts
    try {
        $encoded = [Uri]::EscapeDataString("$term AND language:eng")
        $url = "https://archive.org/advancedsearch.php?q=$encoded AND mediatype:texts&fl=identifier,title,creator&rows=100&output=json"
        $resp = Invoke-RestMethod -Uri $url -TimeoutSec 60 -ErrorAction SilentlyContinue
        if ($resp.response.docs) {
            foreach ($d in $resp.response.docs) {
                $AllResults.InternetArchiveTexts += [PSCustomObject]@{
                    Title = $d.title
                    Author = $d.creator
                    Identifier = $d.identifier
                    Source = "IA_Text"
                }
            }
            Log "  IA Texts: $($resp.response.docs.Count) found" "Green"
        }
    } catch {}
    
    # Gutenberg
    try {
        $encoded = [Uri]::EscapeDataString($term)
        $url = "https://gutendex.com/books/?search=$encoded&languages=en"
        $resp = Invoke-RestMethod -Uri $url -TimeoutSec 30 -ErrorAction SilentlyContinue
        if ($resp.results) {
            foreach ($b in $resp.results) {
                $AllResults.Gutenberg += [PSCustomObject]@{
                    Title = $b.title
                    Author = ($b.authors | ForEach-Object { $_.name }) -join ", "
                    EpubUrl = $b.formats.'application/epub+zip'
                    TxtUrl = $b.formats.'text/plain; charset=utf-8'
                    Source = "Gutenberg"
                }
            }
            Log "  Gutenberg: $($resp.results.Count) found" "Green"
        }
    } catch {}
    
    Start-Sleep -Milliseconds 300
}

# Deduplicate
$AllResults.LibriVox = $AllResults.LibriVox | Sort-Object Title -Unique
$AllResults.InternetArchiveAudio = $AllResults.InternetArchiveAudio | Sort-Object Identifier -Unique
$AllResults.InternetArchiveTexts = $AllResults.InternetArchiveTexts | Sort-Object Identifier -Unique
$AllResults.Gutenberg = $AllResults.Gutenberg | Sort-Object Title -Unique

$TotalFound = $AllResults.LibriVox.Count + $AllResults.InternetArchiveAudio.Count + $AllResults.InternetArchiveTexts.Count + $AllResults.Gutenberg.Count

Log "`n========== SEARCH COMPLETE ==========" "Cyan"
Log "LibriVox Audiobooks: $($AllResults.LibriVox.Count)" "White"
Log "Internet Archive Audio: $($AllResults.InternetArchiveAudio.Count)" "White"
Log "Internet Archive Texts: $($AllResults.InternetArchiveTexts.Count)" "White"
Log "Project Gutenberg: $($AllResults.Gutenberg.Count)" "White"
Log "TOTAL UNIQUE ITEMS: $TotalFound" "Green"

# Save results
$AllResults | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $BaseDir "_Metadata\all_search_results.json")

# ============================================================
# STEP 3: AI REVIEWS AND PRIORITIZES
# ============================================================
Log "`n========== STEP 3: AI CONTENT REVIEW ==========" "Green"

$reviewPrompt = @"
Review these search results and identify the BEST items for a Native American/Indian content collection.
Focus on: authentic stories, legends, folklore, historical accounts, spoken word, audiobooks.
ENGLISH ONLY.

LibriVox Audiobooks:
$($AllResults.LibriVox | Select-Object -First 30 | ForEach-Object { "- $($_.Title) by $($_.Author)" } | Out-String)

Project Gutenberg Books:
$($AllResults.Gutenberg | Select-Object -First 30 | ForEach-Object { "- $($_.Title) by $($_.Author)" } | Out-String)

List the TOP 20 most valuable items to download. Just list the exact titles.
"@

$aiReview = Call-BestAI -Prompt $reviewPrompt -System "You are a Native American literature expert curator." -PreferredProvider "openai"
if ($aiReview) {
    Log "AI reviewed and prioritized content" "Green"
    $aiReview | Set-Content (Join-Path $BaseDir "_AI_Analysis\ai_recommendations.txt")
}

# ============================================================
# STEP 4: DOWNLOAD (AUDIO PRIORITY)
# ============================================================
Log "`n========== STEP 4: DOWNLOADING ==========" "Green"

function Get-SafeName {
    param($Name)
    $invalid = [IO.Path]::GetInvalidFileNameChars()
    $safe = $Name
    foreach ($c in $invalid) { $safe = $safe.Replace($c, '_') }
    return $safe.Substring(0, [Math]::Min($safe.Length, 100))
}

function Download-File {
    param($Url, $Dest, $Name)
    if ($script:CurrentSize -ge $MaxSizeBytes) { return $false }
    if (Test-Path $Dest) { 
        $script:CurrentSize += (Get-Item $Dest).Length
        return $true 
    }
    try {
        Log "  Downloading: $Name" "White"
        (New-Object System.Net.WebClient).DownloadFile($Url, $Dest)
        if (Test-Path $Dest) {
            $size = (Get-Item $Dest).Length
            $script:CurrentSize += $size
            $script:Downloads += [PSCustomObject]@{ Name=$Name; Path=$Dest; SizeMB=[math]::Round($size/1MB,2) }
            Log "    OK: $([math]::Round($size/1MB,2)) MB (Total: $([math]::Round($script:CurrentSize/1MB,2)) MB)" "Green"
            return $true
        }
    } catch {
        Log "    Failed: $($_.Exception.Message)" "Red"
    }
    return $false
}

# Download LibriVox (Highest Priority - Audio)
Log "--- LibriVox Audiobooks ---" "Yellow"
foreach ($item in $AllResults.LibriVox | Where-Object { $_.Url }) {
    if ($script:CurrentSize -ge $MaxSizeBytes) { break }
    $name = Get-SafeName "$($item.Title)"
    $dest = Join-Path "$BaseDir\_AudioBooks" "$name.zip"
    Download-File -Url $item.Url -Dest $dest -Name $item.Title
    Start-Sleep -Milliseconds 200
}

# Download IA Audio
Log "--- Internet Archive Audio ---" "Yellow"
foreach ($item in $AllResults.InternetArchiveAudio | Select-Object -First 200) {
    if ($script:CurrentSize -ge $MaxSizeBytes) { break }
    if ($item.Identifier) {
        try {
            $files = (Invoke-RestMethod "https://archive.org/metadata/$($item.Identifier)/files" -TimeoutSec 30).result
            $mp3s = $files | Where-Object { $_.name -match '\.(mp3|ogg|m4a|flac|wav)$' } | Select-Object -First 5
            foreach ($f in $mp3s) {
                if ($script:CurrentSize -ge $MaxSizeBytes) { break }
                $ext = [IO.Path]::GetExtension($f.name)
                $name = Get-SafeName "$($item.Title)_$($f.name)"
                $folder = if ($ext -eq ".mp3") { "_Audio_MP3" } else { "_Audio_OGG" }
                $dest = Join-Path "$BaseDir\$folder" $name
                $url = "https://archive.org/download/$($item.Identifier)/$($f.name)"
                Download-File -Url $url -Dest $dest -Name "$($item.Title) - $($f.name)"
            }
        } catch {}
    }
    Start-Sleep -Milliseconds 200
}

# Download Gutenberg EPUB
Log "--- Gutenberg Books ---" "Yellow"
foreach ($item in $AllResults.Gutenberg | Where-Object { $_.EpubUrl }) {
    if ($script:CurrentSize -ge $MaxSizeBytes) { break }
    $name = Get-SafeName "$($item.Title)"
    $dest = Join-Path "$BaseDir\_Books_EPUB" "$name.epub"
    Download-File -Url $item.EpubUrl -Dest $dest -Name $item.Title
    Start-Sleep -Milliseconds 150
}

# ============================================================
# FINAL SUMMARY
# ============================================================
Log "`n========== COLLECTION COMPLETE ==========" "Green"
Log "Total Downloaded: $([math]::Round($script:CurrentSize/1MB,2)) MB / $($MaxSizeGB * 1024) MB" "Cyan"
Log "Files: $($script:Downloads.Count)" "Cyan"
Log "Location: $BaseDir" "White"

$summary = @{
    CollectionDate = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Topic = "Native American / Indian Stories, Legends, Wild West (English)"
    AIProviders = @("OpenAI GPT-4", "Anthropic Claude", "LM Studio")
    TotalSizeMB = [math]::Round($script:CurrentSize/1MB,2)
    TotalFiles = $script:Downloads.Count
    SearchTermsCount = $SearchTerms.Count
    ItemsFound = $TotalFound
    Downloads = $script:Downloads
}
$summary | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $BaseDir "_Metadata\final_summary.json")

Log "`nDownloaded Files:" "Yellow"
$script:Downloads | ForEach-Object { Log "  $($_.Name) - $($_.SizeMB) MB" "Gray" }

Write-Host "`n========== DONE ==========" -ForegroundColor Green
