# ============================================================
# AI-POWERED NATIVE AMERICAN CONTENT COLLECTOR
# Uses LM Studio (local) or OpenAI to intelligently search
# ============================================================

$ErrorActionPreference = "Continue"

# Load API keys from .env.local
$EnvFile = "G:\Github\complete_story_project\StoryDownloader\.env.local"
$Config = @{}
if (Test-Path $EnvFile) {
    Get-Content $EnvFile | ForEach-Object {
        if ($_ -match '^([^#=]+)=(.*)$') {
            $Config[$Matches[1].Trim()] = $Matches[2].Trim()
        }
    }
}

# AI Configuration
$LMStudioUrl = if ($Config["LMSTUDIO_API_BASE_URL"]) { $Config["LMSTUDIO_API_BASE_URL"] } else { "http://192.168.0.3:1234" }
$OpenAIKey = $Config["OPENAI_API_KEY"]
$AnthropicKey = $Config["ANTHROPIC_API_KEY"]

# Collection Configuration
$BaseDir = "G:\StoryDownloads\NativeAmerican_Collection"
$MaxSizeGB = 2
$MaxSizeBytes = $MaxSizeGB * 1GB
$script:CurrentSize = 0
$script:DownloadedFiles = @()

# Create directories
@("_AudioBooks", "_Audio_MP3", "_Books_EPUB", "_Books_PDF", "_Metadata") | ForEach-Object {
    $path = Join-Path $BaseDir $_
    if (-not (Test-Path $path)) { New-Item -ItemType Directory -Path $path -Force | Out-Null }
}

$LogFile = Join-Path $BaseDir "ai_collection_log.txt"
function Log { 
    param($Msg, $Color = "White")
    $ts = Get-Date -Format "HH:mm:ss"
    Write-Host "[$ts] $Msg" -ForegroundColor $Color
    Add-Content $LogFile "[$ts] $Msg"
}

# ============================================================
# AI HELPER FUNCTIONS
# ============================================================
function Invoke-AI {
    param($Prompt, $SystemPrompt = "You are a helpful research assistant.")
    
    # Try LM Studio first (local, fast)
    try {
        Log "Calling LM Studio AI..." "Cyan"
        $body = @{
            model = "local-model"
            messages = @(
                @{ role = "system"; content = $SystemPrompt }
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
        Log "LM Studio failed: $($_.Exception.Message)" "Yellow"
    }
    
    # Fallback to OpenAI
    if ($OpenAIKey) {
        try {
            Log "Calling OpenAI..." "Cyan"
            $headers = @{ "Authorization" = "Bearer $OpenAIKey" }
            $body = @{
                model = "gpt-4-turbo"
                messages = @(
                    @{ role = "system"; content = $SystemPrompt }
                    @{ role = "user"; content = $Prompt }
                )
                temperature = 0.3
                max_tokens = 2000
            } | ConvertTo-Json -Depth 5
            
            $response = Invoke-RestMethod -Uri "https://api.openai.com/v1/chat/completions" `
                -Method POST -Headers $headers -Body $body -ContentType "application/json" -TimeoutSec 60
            
            return $response.choices[0].message.content
        }
        catch {
            Log "OpenAI failed: $($_.Exception.Message)" "Yellow"
        }
    }
    
    return $null
}

# ============================================================
# AI-GENERATED SEARCH STRATEGY
# ============================================================
Log "========== AI-POWERED NATIVE AMERICAN COLLECTION ==========" "Green"
Log "Using AI to generate optimal search strategy..." "Cyan"

$searchPrompt = @"
I need to find FREE, PUBLIC DOMAIN content about Native Americans, Indian tribes, cowboys, and the Wild West.

Generate a comprehensive search strategy with:
1. 20 specific search queries that will find the most content
2. Include variations for: stories, legends, folklore, history, audiobooks, spoken word
3. Include specific tribe names that have rich documented histories
4. Include famous authors who wrote about Native Americans

Format your response as a simple list, one search term per line, no numbering or bullets.
Focus on terms that will work well with Internet Archive, LibriVox, and Project Gutenberg.
"@

$aiSearchTerms = Invoke-AI -Prompt $searchPrompt -SystemPrompt "You are an expert librarian and archivist specializing in Native American literature and history."

if ($aiSearchTerms) {
    $SearchTerms = $aiSearchTerms -split "`n" | Where-Object { $_.Trim() -ne "" } | ForEach-Object { $_.Trim() }
    Log "AI generated $($SearchTerms.Count) search terms" "Green"
}
else {
    # Fallback search terms
    $SearchTerms = @(
        "native american stories",
        "native american folklore", 
        "native american legends",
        "indian tales folklore",
        "cherokee legends",
        "navajo stories",
        "sioux lakota legends",
        "apache stories",
        "iroquois tales",
        "wild west stories",
        "cowboy frontier tales"
    )
    Log "Using fallback search terms" "Yellow"
}

Log "Search terms: $($SearchTerms -join ', ')" "Gray"

# ============================================================
# SEARCH FUNCTIONS (Fixed URL encoding)
# ============================================================
function Search-LibriVox {
    param($Query)
    $results = @()
    try {
        $encoded = [Uri]::EscapeDataString($Query)
        $url = "https://librivox.org/api/feed/audiobooks?title=$encoded&format=json&extended=1"
        $response = Invoke-RestMethod -Uri $url -TimeoutSec 30
        if ($response.books) {
            foreach ($book in $response.books) {
                $results += [PSCustomObject]@{
                    Title = $book.title
                    Author = ($book.authors | ForEach-Object { "$($_.first_name) $($_.last_name)" }) -join ", "
                    Url = $book.url_zip_file
                    Source = "LibriVox"
                    Type = "AudioBook"
                    Runtime = $book.totaltime
                }
            }
        }
    }
    catch { }
    return $results
}

function Search-InternetArchive {
    param($Query, $MediaType = "audio")
    $results = @()
    try {
        $encoded = [Uri]::EscapeDataString($Query)
        $url = "https://archive.org/advancedsearch.php?q=$encoded AND mediatype:$MediaType&fl=identifier,title,creator,description&rows=50&output=json"
        $response = Invoke-RestMethod -Uri $url -TimeoutSec 60
        if ($response.response.docs) {
            foreach ($doc in $response.response.docs) {
                $results += [PSCustomObject]@{
                    Title = $doc.title
                    Author = $doc.creator
                    Identifier = $doc.identifier
                    Source = "InternetArchive"
                    Type = $MediaType
                    Url = "https://archive.org/download/$($doc.identifier)"
                }
            }
        }
    }
    catch { }
    return $results
}

function Search-Gutenberg {
    param($Query)
    $results = @()
    try {
        $encoded = [Uri]::EscapeDataString($Query)
        $url = "https://gutendex.com/books/?search=$encoded"
        $response = Invoke-RestMethod -Uri $url -TimeoutSec 30
        if ($response.results) {
            foreach ($book in $response.results) {
                $results += [PSCustomObject]@{
                    Title = $book.title
                    Author = ($book.authors | ForEach-Object { $_.name }) -join ", "
                    EpubUrl = $book.formats.'application/epub+zip'
                    TxtUrl = $book.formats.'text/plain; charset=utf-8'
                    Source = "Gutenberg"
                    Type = "Book"
                    Downloads = $book.download_count
                }
            }
        }
    }
    catch { }
    return $results
}

# ============================================================
# DOWNLOAD FUNCTION
# ============================================================
function Get-SafeName {
    param($Name)
    $invalid = [IO.Path]::GetInvalidFileNameChars()
    $safe = $Name
    foreach ($c in $invalid) { $safe = $safe.Replace($c, '_') }
    return $safe.Substring(0, [Math]::Min($safe.Length, 120))
}

function Download-Item {
    param($Url, $DestPath, $Name)
    
    if ($script:CurrentSize -ge $MaxSizeBytes) { return $false }
    if (Test-Path $DestPath) {
        $script:CurrentSize += (Get-Item $DestPath).Length
        return $true
    }
    
    try {
        Log "Downloading: $Name" "White"
        $wc = New-Object System.Net.WebClient
        $wc.Headers.Add("User-Agent", "StoryCollector/1.0")
        $wc.DownloadFile($Url, $DestPath)
        
        if (Test-Path $DestPath) {
            $size = (Get-Item $DestPath).Length
            $script:CurrentSize += $size
            $script:DownloadedFiles += [PSCustomObject]@{
                Name = $Name
                Path = $DestPath
                SizeMB = [math]::Round($size/1MB, 2)
            }
            Log "  Downloaded: $([math]::Round($size/1MB,2)) MB (Total: $([math]::Round($script:CurrentSize/1MB,2)) MB)" "Green"
            return $true
        }
    }
    catch {
        Log "  Failed: $($_.Exception.Message)" "Red"
    }
    return $false
}

# ============================================================
# MAIN COLLECTION
# ============================================================
$AllAudio = @()
$AllBooks = @()

Log "========== PHASE 1: SEARCHING (AI-OPTIMIZED) ==========" "Cyan"

foreach ($term in $SearchTerms | Select-Object -First 15) {
    Log "Searching: $term" "White"
    
    # LibriVox (Audio priority)
    $libri = Search-LibriVox -Query $term
    if ($libri) { 
        $AllAudio += $libri
        Log "  LibriVox: $($libri.Count) audiobooks" "Green"
    }
    
    # Internet Archive Audio
    $iaAudio = Search-InternetArchive -Query $term -MediaType "audio"
    if ($iaAudio) {
        $AllAudio += $iaAudio
        Log "  IA Audio: $($iaAudio.Count) items" "Green"
    }
    
    # Gutenberg Books
    $gutenberg = Search-Gutenberg -Query $term
    if ($gutenberg) {
        $AllBooks += $gutenberg
        Log "  Gutenberg: $($gutenberg.Count) books" "Green"
    }
    
    Start-Sleep -Milliseconds 500
}

# Remove duplicates
$AllAudio = $AllAudio | Sort-Object Title -Unique
$AllBooks = $AllBooks | Sort-Object Title -Unique

Log "`n========== SEARCH RESULTS ==========" "Green"
Log "Total Audio Found: $($AllAudio.Count)" "Cyan"
Log "Total Books Found: $($AllBooks.Count)" "Cyan"

# Ask AI to prioritize downloads
if ($AllAudio.Count -gt 0) {
    $priorityPrompt = @"
Here are audiobook titles found about Native Americans. Pick the TOP 20 most valuable/interesting ones for a collection focused on authentic Native American stories and legends.

Titles:
$($AllAudio | Select-Object -First 50 | ForEach-Object { "- $($_.Title) by $($_.Author)" } | Out-String)

Just list the exact titles you recommend, one per line.
"@

    $aiPriority = Invoke-AI -Prompt $priorityPrompt
    if ($aiPriority) {
        Log "AI prioritized downloads" "Cyan"
    }
}

# ============================================================
# PHASE 2: DOWNLOAD (AUDIO FIRST)
# ============================================================
Log "`n========== PHASE 2: DOWNLOADING (AUDIO PRIORITY) ==========" "Cyan"

# Download LibriVox audiobooks
foreach ($item in $AllAudio | Where-Object { $_.Source -eq "LibriVox" -and $_.Url }) {
    if ($script:CurrentSize -ge $MaxSizeBytes) { break }
    $safeName = Get-SafeName "$($item.Title) - $($item.Author)"
    $dest = Join-Path "$BaseDir\_AudioBooks" "$safeName.zip"
    Download-Item -Url $item.Url -DestPath $dest -Name $item.Title
    Start-Sleep -Milliseconds 300
}

# Download Internet Archive audio
foreach ($item in $AllAudio | Where-Object { $_.Source -eq "InternetArchive" -and $_.Identifier }) {
    if ($script:CurrentSize -ge $MaxSizeBytes) { break }
    try {
        $filesUrl = "https://archive.org/metadata/$($item.Identifier)/files"
        $files = (Invoke-RestMethod -Uri $filesUrl -TimeoutSec 30).result
        $mp3 = $files | Where-Object { $_.name -match '\.mp3$' } | Select-Object -First 3
        
        foreach ($f in $mp3) {
            if ($script:CurrentSize -ge $MaxSizeBytes) { break }
            $safeName = Get-SafeName "$($item.Title) - $($f.name)"
            $dest = Join-Path "$BaseDir\_Audio_MP3" $safeName
            $url = "https://archive.org/download/$($item.Identifier)/$($f.name)"
            Download-Item -Url $url -DestPath $dest -Name "$($item.Title) - $($f.name)"
        }
    }
    catch { }
    Start-Sleep -Milliseconds 300
}

# Download Gutenberg books (EPUB)
foreach ($item in $AllBooks | Where-Object { $_.EpubUrl }) {
    if ($script:CurrentSize -ge $MaxSizeBytes) { break }
    $safeName = Get-SafeName "$($item.Title) - $($item.Author)"
    $dest = Join-Path "$BaseDir\_Books_EPUB" "$safeName.epub"
    Download-Item -Url $item.EpubUrl -DestPath $dest -Name $item.Title
    Start-Sleep -Milliseconds 200
}

# ============================================================
# FINAL REPORT
# ============================================================
Log "`n========== COLLECTION COMPLETE ==========" "Green"
Log "Total Downloaded: $([math]::Round($script:CurrentSize/1MB, 2)) MB" "Cyan"
Log "Files: $($script:DownloadedFiles.Count)" "Cyan"
Log "Location: $BaseDir" "White"

# Save summary
$summary = @{
    Date = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Topic = "Native American Stories, Indian Tribes, Wild West"
    TotalSizeMB = [math]::Round($script:CurrentSize/1MB, 2)
    FilesDownloaded = $script:DownloadedFiles.Count
    AudioFiles = ($script:DownloadedFiles | Where-Object { $_.Path -match "Audio" }).Count
    BookFiles = ($script:DownloadedFiles | Where-Object { $_.Path -match "Books" }).Count
    SearchTermsUsed = $SearchTerms
    AIAssisted = $true
    Files = $script:DownloadedFiles
}
$summary | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $BaseDir "_Metadata\collection_summary.json")

Log "`nDownloaded Files:" "Yellow"
$script:DownloadedFiles | ForEach-Object { Log "  $($_.Name) ($($_.SizeMB) MB)" "Gray" }
