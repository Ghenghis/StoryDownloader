# ULTIMATE CONTENT DISCOVERY ENGINE - IMPROVEMENTS ROADMAP

## 🎯 DEFAULT THEME: NATIVE AMERICAN / WESTERN

**All demos, tests, and defaults use Native American / Wild West content:**

- Cherokee, Apache, Sioux, Navajo tribal stories
- Wild West cowboy tales & frontier history
- Indigenous legends and folklore
- Trail of Tears narratives
- Documentary-style educational videos

**Default Demo Topic:** `The Legend of the Cherokee Rose: A Story of the Trail of Tears`

---

## 📁 FILE STRUCTURE

| File | Purpose | Status |
|------|---------|--------|
| `youtube_story_creator.py` | **AI YouTube Video Production** | ✅ Complete |
| `engine.py` | Core discovery & download engine | ✅ Complete |
| `advanced_features.py` | 7 game-changing features | ✅ Complete |
| `ai_search_engine.py` | Multi-API intelligent search | ✅ Complete |
| `master_orchestrator.py` | Unified pipeline coordinator | ✅ Complete |
| `requirements.txt` | All Python dependencies | ✅ Complete |
| `run_engine.bat` | Menu-driven launcher | ✅ Complete |

---

## 🔑 API KEYS USED

Your `.env.local` provides these APIs:

| API | Key Prefix | Usage |
|-----|------------|-------|
| **OpenAI** | `sk-proj-...` | Query expansion, content classification |
| **Anthropic Claude** | `sk-ant-...` | Deep analysis, archive discovery |
| **Google Gemini** | `AIza...` | Multi-modal search, video analysis |
| **xAI Grok** | `xai-...` | Real-time web trends |
| **HuggingFace** | `hf_...` | Embeddings, semantic similarity |
| **Brave Search** | `BSA5...` | Privacy-focused web discovery |
| **LM Studio** | `http://192.168.0.3:1234` | LOCAL - Unlimited, free queries |
| **Ollama** | `http://localhost:11434` | LOCAL - Backup inference |

---

## 📊 CONTENT PRIORITY ORDER

```
┌─────────────────────────────────────────────────────────┐
│  PRIORITY 1: AUDIO                                       │
│  mp3, flac, ogg, m4a, m4b, wav, opus, aac               │
│  Audiobooks, Podcasts, Speeches, Music                   │
├─────────────────────────────────────────────────────────┤
│  PRIORITY 2: VIDEO                                       │
│  mp4, mkv, webm, avi, mov, wmv                          │
│  Documentaries, Lectures, Films                          │
├─────────────────────────────────────────────────────────┤
│  PRIORITY 3: EBOOKS                                      │
│  epub, mobi, azw3, pdf, azw, kf8                        │
│  Books, Manuals, Comics (cbz/cbr)                        │
├─────────────────────────────────────────────────────────┤
│  PRIORITY 4: TEXT                                        │
│  txt, html, htm, md, rtf, doc, docx                     │
│  Articles, Documents, Transcripts                        │
└─────────────────────────────────────────────────────────┘
```

---

## 🚀 CURRENT FEATURES

### engine.py (Core Engine)
- ✅ 7 content sources (LibriVox, IA Audio, IA Texts, IA Movies, Gutenberg, OpenLibrary)
- ✅ Async parallel downloads (12 simultaneous)
- ✅ Token bucket rate limiting
- ✅ SQLite catalog with full-text search
- ✅ Semantic term expansion (200+ terms, tribes, authors)
- ✅ ML-based relevance scoring
- ✅ Fuzzy deduplication (title similarity)
- ✅ Resume capability (HTTP Range)
- ✅ SHA-256 verification

### advanced_features.py (7 Game-Changers)
1. ✅ **Torrent Support** - aria2c integration for 10x faster downloads
2. ✅ **Content Fingerprinting** - Detect duplicates with different names
3. ✅ **Auto-Discovery** - Find new archives automatically
4. ✅ **Smart Queue (ML)** - Learn user preferences
5. ✅ **Audio Preview** - Stream 30s previews
6. ✅ **Integrity Scanner** - Find corrupted/incomplete files
7. ✅ **Format Converter** - ffmpeg/calibre integration

### ai_search_engine.py (Multi-API Search)
- ✅ Parallel API calls (5+ simultaneous)
- ✅ OpenAI GPT-4 query expansion
- ✅ Claude archive analysis
- ✅ Brave web search
- ✅ LM Studio local (unlimited)
- ✅ HuggingFace embeddings
- ✅ Honey hole detection
- ✅ Cross-source deduplication

### master_orchestrator.py (Unified Pipeline)
- ✅ Combines all engines
- ✅ Video sources (IA Video, Podcasts, YouTube Archive)
- ✅ Unified collection database
- ✅ Priority-based downloads
- ✅ Organized directory structure

---

## 🔮 NEXT IMPROVEMENTS

### Tier 1: Missing Content Sources
| Source | Type | API/Method | Priority |
|--------|------|------------|----------|
| **Spotify Podcasts** | Audio | Spotify API | HIGH |
| **SoundCloud** | Audio | SC API | HIGH |
| **Bandcamp** | Audio | Web scraping | MEDIUM |
| **HathiTrust** | Ebooks | HT API | HIGH |
| **Standard Ebooks** | Ebooks | Direct | HIGH |
| **Feedbooks** | Ebooks | OPDS | MEDIUM |
| **Biodiversity Heritage** | Text | BHL API | LOW |
| **DPLA** | Mixed | DPLA API | MEDIUM |

### Tier 2: Enhanced AI Features
| Feature | Description | Requires |
|---------|-------------|----------|
| **Auto-Tagging** | AI generates tags/categories | LM Studio |
| **Content Summarization** | Auto-generate descriptions | Claude/GPT-4 |
| **Quality Prediction** | Predict file quality before download | ML model |
| **Related Content Graph** | Build knowledge graph of related works | Neo4j |
| **Smart Scheduling** | Optimal times for different sources | ML |

### Tier 3: Infrastructure
| Feature | Description | Priority |
|---------|-------------|----------|
| **Web Dashboard** | Real-time React dashboard | HIGH |
| **API Server** | REST API for remote control | MEDIUM |
| **Discord Bot** | Notifications and control | LOW |
| **Mobile App** | React Native companion | LOW |
| **Distributed Mode** | Multi-machine parallelism | MEDIUM |

### Tier 4: Advanced Processing
| Feature | Description | Requires |
|---------|-------------|----------|
| **Auto-Transcription** | Speech-to-text for audio | Whisper |
| **OCR Processing** | Text extraction from scanned PDFs | Tesseract |
| **Audio Enhancement** | Clean up old recordings | AI model |
| **Video Subtitling** | Auto-generate subtitles | Whisper |
| **Metadata Enrichment** | Pull from Wikidata, MusicBrainz | APIs |

---

## 📈 PERFORMANCE TARGETS

Your hardware: **RTX 3090 Ti + RTX 3060 + 128GB RAM**

| Metric | Current | Target |
|--------|---------|--------|
| Parallel downloads | 12 | 50 |
| API calls/minute | 30 | 100 |
| Content/hour | ~500 items | ~5000 items |
| AI classification | 100/min | 1000/min |
| Torrent speed | N/A | 100 MB/s |

---

## 🏃 HOW TO RUN

### Quick Start
```batch
cd G:\Github\complete_story_project\StoryDownloader\Engine
run_engine.bat
```

### Menu Options
1. **FULL AI SEARCH** - Uses all your API keys
2. **STANDARD ENGINE** - No API keys needed
3. **ADVANCED FEATURES** - Test integrity, fingerprinting
4. **INSTALL DEPENDENCIES** - First-time setup

### Direct Python
```bash
# AI-powered search
python ai_search_engine.py

# Standard engine
python engine.py

# Master orchestrator (combines all)
python master_orchestrator.py
```

---

## 📝 CONFIGURATION

Edit `..\.env.local` to customize:

```ini
# Primary output directory
DATA_DIR=G:\StoryDownloads

# AI Model priority
PRIMARY_LLM_PROVIDER=lmstudio
LM_STUDIO_DEFAULT_MODEL=qwen2.5-14b-instruct

# Download limits
MAX_PARALLEL_DOWNLOADS=20
TARGET_SIZE_GB=10
```

---

## 🐛 KNOWN ISSUES

1. **SQLite concurrent access** - Fixed with connection pooling
2. **Rate limiting** - Some sources may temp-ban (use proxies)
3. **Large files** - May timeout (increase timeout settings)
4. **API costs** - Use LM Studio first (free)

---

## 📚 HONEY HOLES (Best Archives)

Pre-configured high-value archives:

| Archive | Content Type | Est. Items |
|---------|--------------|------------|
| archive.org/details/americana | Mixed | 50,000+ |
| librivox.org | Audiobooks | 15,000+ |
| gutenberg.org | Ebooks | 70,000+ |
| loc.gov/collections/american-indian | Mixed | 20,000+ |
| si.edu (Smithsonian) | Audio/Video | 10,000+ |
| hathitrust.org | Ebooks | 17M+ |

---

## 🔧 DEPENDENCIES

### Required
- Python 3.10+
- pip packages (see requirements.txt)

### Optional (for full features)
- **ffmpeg** - Audio/video conversion
- **calibre** - Ebook conversion
- **aria2c** - Torrent/magnet downloads
- **chromaprint** - Audio fingerprinting

### Install all:
```bash
pip install -r requirements.txt

# Windows extras
choco install ffmpeg aria2 calibre
```

---

## 📊 OUTPUT STRUCTURE

```
G:\StoryDownloads\Ultimate_Collection\
├── _Audio/
│   ├── Audiobooks/
│   ├── Podcasts/
│   ├── Music/
│   └── Speeches/
├── _Video/
│   ├── Documentaries/
│   ├── Films/
│   └── Lectures/
├── _Books/
│   ├── EPUB/
│   ├── PDF/
│   └── MOBI/
├── _Text/
│   ├── TXT/
│   └── HTML/
├── _Metadata/
│   └── collection_summary.json
├── _Logs/
│   └── master_YYYYMMDD_HHMMSS.log
└── master_collection.db
```

---

## 🎯 IMMEDIATE NEXT STEPS

1. [ ] Run `run_engine.bat` → Option 4 (Install dependencies)
2. [ ] Run `run_engine.bat` → Option 1 (Full AI Search)
3. [ ] Review `_Metadata/pipeline_summary_*.json`
4. [ ] Check `_Logs/` for any errors
5. [ ] Verify downloads in `_Audio/`, `_Video/`, `_Books/`

---

*Last updated: November 2025*
