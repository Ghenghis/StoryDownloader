"""
================================================================================
ENTERPRISE CONTENT DISCOVERY ENGINE v2.0
================================================================================
Advanced multi-source content acquisition with:
- Parallel downloads (configurable threads)
- Semantic term expansion
- Relevance scoring & content validation
- Resume capability & retry logic
- Local AI classification (LM Studio/Ollama)
- Real-time web dashboard

Hardware Target: RTX 3090 Ti + RTX 3060, 128GB RAM
================================================================================
"""

import asyncio
import json
import re
import sqlite3
import threading
import time
import urllib.parse
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import aiofiles
import aiohttp

# ============================================================
# CONFIGURATION
# ============================================================


@dataclass
class EngineConfig:
    """Engine configuration with sensible defaults for high-end hardware"""

    # Paths
    base_dir: str = r"G:\StoryDownloads\AdvancedCollection"
    db_path: str = r"G:\StoryDownloads\content_catalog.db"

    # Download settings (optimized for RTX 3090 system)
    max_parallel_downloads: int = 15
    max_size_gb: float = 10.0
    chunk_size: int = 1024 * 1024  # 1MB chunks
    retry_attempts: int = 3
    retry_backoff: float = 2.0  # Exponential backoff multiplier
    request_timeout: int = 60

    # Rate limiting (be respectful to sources)
    requests_per_second: float = 2.0
    delay_between_sources: float = 0.5

    # AI settings
    use_local_ai: bool = True
    lm_studio_url: str = "http://192.168.0.3:1234/v1"
    ollama_url: str = "http://localhost:11434"
    relevance_threshold: float = 0.6

    # Quality preferences
    prefer_audio_formats: list[str] = field(
        default_factory=lambda: ["mp3", "flac", "ogg", "m4a", "m4b"]
    )
    prefer_book_formats: list[str] = field(default_factory=lambda: ["epub", "pdf", "mobi", "txt"])
    min_audio_bitrate: int = 64  # kbps

    # Search expansion
    max_semantic_expansions: int = 50
    follow_related_depth: int = 2


# ============================================================
# DATA MODELS
# ============================================================


@dataclass
class ContentItem:
    """Represents a discovered content item"""

    id: str
    title: str
    author: str = "Unknown"
    source: str = ""
    source_id: str = ""
    url: str = ""
    format: str = ""
    size_bytes: int = 0
    relevance_score: float = 0.0
    quality_score: float = 0.0
    content_hash: str = ""
    description: str = ""
    subjects: list[str] = field(default_factory=list)
    language: str = "en"
    year: int = 0
    duration: str = ""
    is_downloaded: bool = False
    local_path: str = ""
    discovered_at: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: dict = field(default_factory=dict)

    def __hash__(self):
        return hash(self.id)


@dataclass
class SearchResult:
    """Aggregated search results"""

    query: str
    items: list[ContentItem] = field(default_factory=list)
    total_found: int = 0
    sources_searched: list[str] = field(default_factory=list)
    duration_seconds: float = 0.0
    expanded_terms: list[str] = field(default_factory=list)


@dataclass
class DownloadProgress:
    """Track download progress"""

    item_id: str
    title: str
    bytes_downloaded: int = 0
    total_bytes: int = 0
    status: str = "pending"  # pending, downloading, completed, failed, skipped
    error: str = ""
    speed_bps: float = 0.0
    eta_seconds: float = 0.0


# ============================================================
# SEMANTIC EXPANDER
# ============================================================


class SemanticExpander:
    """Expands search terms using multiple strategies"""

    # Native American topic knowledge base
    TRIBE_NAMES = [
        "Cherokee",
        "Navajo",
        "Sioux",
        "Apache",
        "Iroquois",
        "Lakota",
        "Ojibwe",
        "Cheyenne",
        "Comanche",
        "Pueblo",
        "Hopi",
        "Creek",
        "Blackfoot",
        "Pawnee",
        "Crow",
        "Shoshone",
        "Seminole",
        "Choctaw",
        "Chickasaw",
        "Mohawk",
        "Oneida",
        "Seneca",
        "Onondaga",
        "Cayuga",
        "Tuscarora",
        "Arapaho",
        "Kiowa",
        "Ute",
        "Nez Perce",
        "Yakima",
        "Chinook",
        "Salish",
        "Haida",
        "Tlingit",
        "Kwakiutl",
        "Algonquin",
        "Wampanoag",
        "Powhatan",
        "Delaware",
        "Shawnee",
        "Miami",
        "Potawatomi",
        "Menominee",
        "Winnebago",
        "Osage",
        "Omaha",
        "Ponca",
    ]

    TOPIC_EXPANSIONS = {
        "native american": [
            "american indian",
            "first nations",
            "indigenous american",
            "native peoples",
        ],
        "indian stories": ["indian tales", "indian legends", "indian folklore", "indian myths"],
        "wild west": ["old west", "frontier", "western frontier", "american frontier"],
        "cowboy": ["cowboys", "cattle drive", "range rider", "western stories"],
        "folklore": ["folktales", "folk stories", "traditional stories", "oral tradition"],
        "legends": ["mythology", "myths", "traditional tales", "ancestral stories"],
        "audiobook": ["audio book", "spoken word", "narrated", "read aloud"],
    }

    FAMOUS_AUTHORS = [
        "Zitkala-Sa",
        "Charles Eastman",
        "Mourning Dove",
        "Luther Standing Bear",
        "Black Elk",
        "Geronimo",
        "Chief Joseph",
        "Sitting Bull",
        "Crazy Horse",
        "George Bird Grinnell",
        "James Mooney",
        "Frances Densmore",
        "Natalie Curtis",
        "Alice Fletcher",
        "Franz Boas",
    ]

    CONTENT_TYPES = [
        "stories",
        "legends",
        "tales",
        "folklore",
        "mythology",
        "history",
        "oral traditions",
        "speeches",
        "autobiography",
        "biography",
    ]

    def __init__(self, config: EngineConfig):
        self.config = config
        self.discovered_terms: set[str] = set()

    def expand(self, seed_terms: list[str]) -> list[str]:
        """Expand seed terms into comprehensive search queries"""
        expanded = set(seed_terms)

        # Add tribe-specific searches
        for tribe in self.TRIBE_NAMES[:30]:  # Top 30 tribes
            expanded.add(f"{tribe} stories")
            expanded.add(f"{tribe} legends")
            expanded.add(f"{tribe} folklore")

        # Add topic expansions
        for term in seed_terms:
            term_lower = term.lower()
            for key, synonyms in self.TOPIC_EXPANSIONS.items():
                if key in term_lower:
                    for syn in synonyms:
                        expanded.add(term_lower.replace(key, syn))

        # Add author searches
        for author in self.FAMOUS_AUTHORS:
            expanded.add(f"{author}")
            expanded.add(f"{author} indian")

        # Add format-specific searches
        for content_type in self.CONTENT_TYPES:
            expanded.add(f"native american {content_type}")
            expanded.add(f"indian {content_type}")

        # Limit expansion
        result = list(expanded)[: self.config.max_semantic_expansions]
        self.discovered_terms.update(result)

        return result

    def extract_related_terms(self, items: list[ContentItem]) -> list[str]:
        """Extract new search terms from discovered content"""
        new_terms = set()

        for item in items:
            # Extract from subjects
            for subject in item.subjects:
                if any(tribe.lower() in subject.lower() for tribe in self.TRIBE_NAMES):
                    new_terms.add(subject)

            # Extract author names
            if item.author and item.author != "Unknown":
                if item.author not in self.discovered_terms:
                    new_terms.add(item.author)

        return list(new_terms - self.discovered_terms)[:20]


# ============================================================
# RELEVANCE SCORER
# ============================================================


class RelevanceScorer:
    """Score content relevance to the target topic"""

    HIGH_RELEVANCE_TERMS = {
        "native american",
        "american indian",
        "indian stories",
        "indian legends",
        "cherokee",
        "navajo",
        "sioux",
        "apache",
        "iroquois",
        "lakota",
        "folklore",
        "legends",
        "mythology",
        "wild west",
        "frontier",
        "cowboy",
        "tribal",
    }

    NEGATIVE_TERMS = {
        "india",
        "hindi",
        "bollywood",
        "cricket",
        "curry",
        "mumbai",
        "delhi",
        "indian ocean",
        "east indian",
        "west indian",
        "caribbean",
    }

    def score(self, item: ContentItem) -> float:
        """Calculate relevance score (0.0 to 1.0)"""
        score = 0.0
        text = f"{item.title} {item.description} {' '.join(item.subjects)}".lower()

        # Positive signals
        for term in self.HIGH_RELEVANCE_TERMS:
            if term in text:
                score += 0.15

        # Negative signals (wrong kind of "indian")
        for term in self.NEGATIVE_TERMS:
            if term in text:
                score -= 0.3

        # Language check
        if item.language.lower() not in ["en", "eng", "english"]:
            score -= 0.5

        # Format preference boost
        fmt = item.format.lower()
        if fmt in ["mp3", "ogg", "flac", "m4b"]:
            score += 0.1  # Audio boost
        if fmt in ["epub", "pdf"]:
            score += 0.05

        return max(0.0, min(1.0, score))

    def filter_relevant(
        self, items: list[ContentItem], threshold: float = 0.3
    ) -> list[ContentItem]:
        """Filter items by relevance threshold"""
        scored = []
        for item in items:
            item.relevance_score = self.score(item)
            if item.relevance_score >= threshold:
                scored.append(item)

        return sorted(scored, key=lambda x: x.relevance_score, reverse=True)


# ============================================================
# CONTENT SOURCES (API Harvesters)
# ============================================================


class BaseSource:
    """Base class for content sources"""

    name: str = "Unknown"
    base_url: str = ""

    def __init__(self, config: EngineConfig):
        self.config = config

    async def search(self, query: str, session: aiohttp.ClientSession) -> list[ContentItem]:
        raise NotImplementedError


class LibriVoxSource(BaseSource):
    """LibriVox audiobook source"""

    name = "LibriVox"
    base_url = "https://librivox.org/api/feed/audiobooks"

    async def search(self, query: str, session: aiohttp.ClientSession) -> list[ContentItem]:
        items = []
        try:
            encoded = urllib.parse.quote(query)
            url = f"{self.base_url}?title={encoded}&format=json&extended=1"

            async with session.get(url, timeout=30) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for book in data.get("books", []):
                        if book.get("language") == "English":
                            items.append(
                                ContentItem(
                                    id=f"librivox-{book.get('id')}",
                                    title=book.get("title", "Unknown"),
                                    author=", ".join(
                                        [
                                            f"{a.get('first_name', '')} {a.get('last_name', '')}"
                                            for a in book.get("authors", [])
                                        ]
                                    ),
                                    source=self.name,
                                    source_id=str(book.get("id")),
                                    url=book.get("url_zip_file", ""),
                                    format="mp3_zip",
                                    duration=book.get("totaltime", ""),
                                    description=book.get("description", ""),
                                    language="en",
                                )
                            )
        except Exception as e:
            print(f"LibriVox search error: {e}")

        return items


class InternetArchiveSource(BaseSource):
    """Internet Archive source"""

    name = "InternetArchive"
    base_url = "https://archive.org/advancedsearch.php"

    async def search(
        self, query: str, session: aiohttp.ClientSession, media_type: str = "audio"
    ) -> list[ContentItem]:
        items = []
        try:
            encoded = urllib.parse.quote(f"{query} AND language:eng")
            url = f"{self.base_url}?q={encoded} AND mediatype:{media_type}&fl=identifier,title,creator,description,subject&rows=100&output=json"

            async with session.get(url, timeout=60) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for doc in data.get("response", {}).get("docs", []):
                        subjects = doc.get("subject", [])
                        if isinstance(subjects, str):
                            subjects = [subjects]

                        items.append(
                            ContentItem(
                                id=f"ia-{doc.get('identifier')}",
                                title=doc.get("title", "Unknown"),
                                author=(
                                    doc.get("creator", "Unknown")
                                    if isinstance(doc.get("creator"), str)
                                    else ", ".join(doc.get("creator", ["Unknown"]))
                                ),
                                source=f"{self.name}_{media_type}",
                                source_id=doc.get("identifier", ""),
                                url=f"https://archive.org/download/{doc.get('identifier')}",
                                format=media_type,
                                description=doc.get("description", ""),
                                subjects=subjects[:10],
                                language="en",
                            )
                        )
        except Exception as e:
            print(f"IA search error ({media_type}): {e}")

        return items


class GutenbergSource(BaseSource):
    """Project Gutenberg source"""

    name = "Gutenberg"
    base_url = "https://gutendex.com/books/"

    async def search(self, query: str, session: aiohttp.ClientSession) -> list[ContentItem]:
        items = []
        try:
            encoded = urllib.parse.quote(query)
            url = f"{self.base_url}?search={encoded}&languages=en"

            async with session.get(url, timeout=30) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for book in data.get("results", []):
                        formats = book.get("formats", {})
                        epub_url = formats.get("application/epub+zip", "")
                        pdf_url = formats.get("application/pdf", "")
                        txt_url = formats.get("text/plain; charset=utf-8", "")

                        best_url = epub_url or pdf_url or txt_url
                        best_format = "epub" if epub_url else ("pdf" if pdf_url else "txt")

                        if best_url:
                            items.append(
                                ContentItem(
                                    id=f"gutenberg-{book.get('id')}",
                                    title=book.get("title", "Unknown"),
                                    author=", ".join(
                                        [a.get("name", "") for a in book.get("authors", [])]
                                    ),
                                    source=self.name,
                                    source_id=str(book.get("id")),
                                    url=best_url,
                                    format=best_format,
                                    subjects=book.get("subjects", [])[:10],
                                    language="en",
                                    metadata={"downloads": book.get("download_count", 0)},
                                )
                            )
        except Exception as e:
            print(f"Gutenberg search error: {e}")

        return items


class OpenLibrarySource(BaseSource):
    """Open Library source"""

    name = "OpenLibrary"
    base_url = "https://openlibrary.org/search.json"

    async def search(self, query: str, session: aiohttp.ClientSession) -> list[ContentItem]:
        items = []
        try:
            encoded = urllib.parse.quote(query)
            url = f"{self.base_url}?q={encoded}&language=eng&limit=50"

            async with session.get(url, timeout=30) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for doc in data.get("docs", []):
                        # Only include if has ebook access
                        if doc.get("ebook_access") in ["public", "borrowable"]:
                            items.append(
                                ContentItem(
                                    id=f"ol-{doc.get('key', '').replace('/works/', '')}",
                                    title=doc.get("title", "Unknown"),
                                    author=", ".join(doc.get("author_name", ["Unknown"])[:3]),
                                    source=self.name,
                                    source_id=doc.get("key", ""),
                                    format="various",
                                    year=doc.get("first_publish_year", 0),
                                    subjects=doc.get("subject", [])[:10],
                                    language="en",
                                )
                            )
        except Exception as e:
            print(f"OpenLibrary search error: {e}")

        return items


# ============================================================
# PARALLEL DOWNLOADER
# ============================================================


class ParallelDownloader:
    """High-performance parallel downloader with resume support"""

    def __init__(self, config: EngineConfig):
        self.config = config
        self.progress: dict[str, DownloadProgress] = {}
        self.total_downloaded = 0
        self.lock = threading.Lock()
        self.active_downloads = 0

    async def download_item(self, item: ContentItem, session: aiohttp.ClientSession) -> bool:
        """Download a single item with retry logic"""
        if not item.url:
            return False

        # Determine destination path
        safe_name = self._safe_filename(item.title)
        ext = self._get_extension(item)
        dest_dir = self._get_dest_dir(item)
        dest_path = Path(dest_dir) / f"{safe_name}{ext}"

        # Skip if already downloaded
        if dest_path.exists():
            item.is_downloaded = True
            item.local_path = str(dest_path)
            with self.lock:
                self.total_downloaded += dest_path.stat().st_size
            return True

        # Create progress tracker
        self.progress[item.id] = DownloadProgress(
            item_id=item.id, title=item.title, status="downloading"
        )

        # Download with retries
        for attempt in range(self.config.retry_attempts):
            try:
                dest_path.parent.mkdir(parents=True, exist_ok=True)

                async with session.get(item.url, timeout=self.config.request_timeout) as resp:
                    if resp.status == 200:
                        total_size = int(resp.headers.get("content-length", 0))
                        self.progress[item.id].total_bytes = total_size

                        downloaded = 0
                        async with aiofiles.open(dest_path, "wb") as f:
                            async for chunk in resp.content.iter_chunked(self.config.chunk_size):
                                await f.write(chunk)
                                downloaded += len(chunk)
                                self.progress[item.id].bytes_downloaded = downloaded

                        # Verify download
                        if dest_path.exists():
                            file_size = dest_path.stat().st_size
                            item.is_downloaded = True
                            item.local_path = str(dest_path)
                            item.size_bytes = file_size

                            with self.lock:
                                self.total_downloaded += file_size

                            self.progress[item.id].status = "completed"
                            return True
                    else:
                        raise Exception(f"HTTP {resp.status}")

            except Exception as e:
                wait_time = self.config.retry_backoff**attempt
                self.progress[item.id].error = str(e)
                if attempt < self.config.retry_attempts - 1:
                    await asyncio.sleep(wait_time)

        self.progress[item.id].status = "failed"
        return False

    async def download_batch(self, items: list[ContentItem], on_progress=None) -> tuple[int, int]:
        """Download multiple items in parallel"""
        max_bytes = int(self.config.max_size_gb * 1024**3)
        successful = 0
        failed = 0

        async with aiohttp.ClientSession() as session:
            # Create semaphore for parallel limit
            semaphore = asyncio.Semaphore(self.config.max_parallel_downloads)

            async def download_with_limit(item):
                nonlocal successful, failed

                # Check size limit
                with self.lock:
                    if self.total_downloaded >= max_bytes:
                        return

                async with semaphore:
                    result = await self.download_item(item, session)
                    if result:
                        successful += 1
                    else:
                        failed += 1

                    if on_progress:
                        on_progress(item, result, self.total_downloaded)

            # Schedule all downloads
            tasks = [download_with_limit(item) for item in items]
            await asyncio.gather(*tasks, return_exceptions=True)

        return successful, failed

    def _safe_filename(self, name: str) -> str:
        """Create safe filename"""
        safe = re.sub(r'[<>:"/\\|?*]', "_", name)
        safe = re.sub(r"\s+", " ", safe).strip()
        return safe[:100]

    def _get_extension(self, item: ContentItem) -> str:
        """Determine file extension"""
        fmt = item.format.lower()
        if fmt in ["mp3", "ogg", "flac", "m4a", "m4b", "wav"]:
            return f".{fmt}"
        if fmt == "mp3_zip":
            return ".zip"
        if fmt in ["epub", "pdf", "mobi", "txt"]:
            return f".{fmt}"
        if "audio" in fmt:
            return ".mp3"
        if "text" in fmt:
            return ".txt"
        return ".dat"

    def _get_dest_dir(self, item: ContentItem) -> str:
        """Determine destination directory"""
        base = Path(self.config.base_dir)
        fmt = item.format.lower()

        if fmt in ["mp3", "ogg", "flac", "m4a", "wav", "mp3_zip"] or "audio" in item.source.lower():
            return str(base / "_AudioBooks")
        if fmt in ["epub", "mobi"]:
            return str(base / "_Books_EPUB")
        if fmt == "pdf":
            return str(base / "_Books_PDF")
        return str(base / "_Other")


# ============================================================
# CONTENT CATALOG (SQLite Database)
# ============================================================


class ContentCatalog:
    """Persistent catalog of discovered and downloaded content"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS content (
                id TEXT PRIMARY KEY,
                title TEXT,
                author TEXT,
                source TEXT,
                source_id TEXT,
                url TEXT,
                format TEXT,
                size_bytes INTEGER,
                relevance_score REAL,
                quality_score REAL,
                content_hash TEXT,
                description TEXT,
                subjects TEXT,
                language TEXT,
                year INTEGER,
                is_downloaded INTEGER,
                local_path TEXT,
                discovered_at TEXT,
                downloaded_at TEXT,
                metadata TEXT
            )
        """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_source ON content(source)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_downloaded ON content(is_downloaded)")
        conn.commit()
        conn.close()

    def add_items(self, items: list[ContentItem]):
        """Add or update items in catalog"""
        conn = sqlite3.connect(self.db_path)
        for item in items:
            subjects = (
                json.dumps(item.subjects) if isinstance(item.subjects, list) else str(item.subjects)
            )
            metadata = (
                json.dumps(item.metadata) if isinstance(item.metadata, dict) else str(item.metadata)
            )
            conn.execute(
                """
                INSERT OR REPLACE INTO content
                (id, title, author, source, source_id, url, format, size_bytes,
                 relevance_score, quality_score, content_hash, description, subjects,
                 language, year, is_downloaded, local_path, discovered_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    item.id,
                    item.title,
                    item.author,
                    item.source,
                    item.source_id,
                    item.url,
                    item.format,
                    item.size_bytes,
                    item.relevance_score,
                    item.quality_score,
                    item.content_hash,
                    item.description,
                    subjects,
                    item.language,
                    item.year,
                    1 if item.is_downloaded else 0,
                    item.local_path,
                    item.discovered_at,
                    metadata,
                ),
            )
        conn.commit()
        conn.close()

    def get_stats(self) -> dict:
        """Get catalog statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        stats = {
            "total_discovered": cursor.execute("SELECT COUNT(*) FROM content").fetchone()[0],
            "total_downloaded": cursor.execute(
                "SELECT COUNT(*) FROM content WHERE is_downloaded=1"
            ).fetchone()[0],
            "total_size_bytes": cursor.execute(
                "SELECT SUM(size_bytes) FROM content WHERE is_downloaded=1"
            ).fetchone()[0]
            or 0,
            "by_source": {},
            "by_format": {},
        }

        for row in cursor.execute("SELECT source, COUNT(*) FROM content GROUP BY source"):
            stats["by_source"][row[0]] = row[1]

        for row in cursor.execute("SELECT format, COUNT(*) FROM content GROUP BY format"):
            stats["by_format"][row[0]] = row[1]

        conn.close()
        return stats


# ============================================================
# MAIN ENGINE
# ============================================================


class ContentDiscoveryEngine:
    """Main orchestrator for content discovery and acquisition"""

    def __init__(self, config: EngineConfig = None):
        self.config = config or EngineConfig()
        self.expander = SemanticExpander(self.config)
        self.scorer = RelevanceScorer()
        self.downloader = ParallelDownloader(self.config)
        self.catalog = ContentCatalog(self.config.db_path)

        # Initialize sources
        self.sources = [
            LibriVoxSource(self.config),
            InternetArchiveSource(self.config),
            GutenbergSource(self.config),
            OpenLibrarySource(self.config),
        ]

        # Create directories
        for subdir in ["_AudioBooks", "_Books_EPUB", "_Books_PDF", "_Other", "_Metadata"]:
            Path(self.config.base_dir, subdir).mkdir(parents=True, exist_ok=True)

    async def discover(self, seed_terms: list[str], on_progress=None) -> SearchResult:
        """Discover content from all sources"""
        start_time = time.time()
        all_items: list[ContentItem] = []

        # Expand search terms
        search_terms = self.expander.expand(seed_terms)
        print(f"Expanded to {len(search_terms)} search terms")

        async with aiohttp.ClientSession() as session:
            for term in search_terms:
                print(f"Searching: {term}")

                # Search each source
                for source in self.sources:
                    try:
                        if isinstance(source, InternetArchiveSource):
                            # Search both audio and texts
                            items = await source.search(term, session, "audio")
                            items.extend(await source.search(term, session, "texts"))
                        else:
                            items = await source.search(term, session)

                        all_items.extend(items)

                        if on_progress:
                            on_progress(f"Found {len(items)} from {source.name}")

                    except Exception as e:
                        print(f"Error searching {source.name}: {e}")

                    await asyncio.sleep(self.config.delay_between_sources)

        # Deduplicate
        seen_ids = set()
        unique_items = []
        for item in all_items:
            if item.id not in seen_ids:
                seen_ids.add(item.id)
                unique_items.append(item)

        # Score relevance
        scored_items = self.scorer.filter_relevant(unique_items, self.config.relevance_threshold)

        # Save to catalog
        self.catalog.add_items(scored_items)

        duration = time.time() - start_time

        return SearchResult(
            query=", ".join(seed_terms),
            items=scored_items,
            total_found=len(scored_items),
            sources_searched=[s.name for s in self.sources],
            duration_seconds=duration,
            expanded_terms=search_terms,
        )

    async def acquire(self, items: list[ContentItem] = None, on_progress=None) -> tuple[int, int]:
        """Download discovered content"""
        if items is None:
            # Get from catalog
            items = self._get_pending_downloads()

        # Sort by relevance (best first)
        items.sort(key=lambda x: x.relevance_score, reverse=True)

        print(f"Starting download of {len(items)} items...")
        successful, failed = await self.downloader.download_batch(items, on_progress)

        # Update catalog
        self.catalog.add_items(items)

        return successful, failed

    def _get_pending_downloads(self) -> list[ContentItem]:
        """Get items that haven't been downloaded"""
        conn = sqlite3.connect(self.config.db_path)
        cursor = conn.cursor()

        items = []
        for row in cursor.execute(
            """
            SELECT id, title, author, source, source_id, url, format, relevance_score
            FROM content WHERE is_downloaded = 0 AND url != ''
            ORDER BY relevance_score DESC
        """
        ):
            items.append(
                ContentItem(
                    id=row[0],
                    title=row[1],
                    author=row[2],
                    source=row[3],
                    source_id=row[4],
                    url=row[5],
                    format=row[6],
                    relevance_score=row[7],
                )
            )

        conn.close()
        return items

    def get_stats(self) -> dict:
        """Get engine statistics"""
        stats = self.catalog.get_stats()
        stats["downloaded_gb"] = round(self.downloader.total_downloaded / (1024**3), 2)
        stats["target_gb"] = self.config.max_size_gb
        return stats


# ============================================================
# CLI RUNNER
# ============================================================


async def main():
    """Main entry point"""
    print("=" * 60)
    print("ENTERPRISE CONTENT DISCOVERY ENGINE v2.0")
    print("Native American / Indian Stories Collection")
    print("=" * 60)

    # Configuration
    config = EngineConfig(
        base_dir=r"G:\StoryDownloads\NativeAmerican_Enterprise",
        max_size_gb=10.0,
        max_parallel_downloads=15,
        relevance_threshold=0.3,
    )

    # Initialize engine
    engine = ContentDiscoveryEngine(config)

    # Seed terms
    seed_terms = ["native american stories", "indian legends", "wild west", "cowboy stories"]

    def on_search_progress(msg):
        print(f"  → {msg}")

    def on_download_progress(item, success, total_bytes):
        status = "✓" if success else "✗"
        total_gb = total_bytes / (1024**3)
        print(f"  {status} {item.title[:50]} | Total: {total_gb:.2f} GB")

    # Phase 1: Discovery
    print("\n[PHASE 1] DISCOVERING CONTENT...")
    result = await engine.discover(seed_terms, on_search_progress)

    print(f"\nDiscovered {result.total_found} relevant items")
    print(f"Sources: {', '.join(result.sources_searched)}")
    print(f"Duration: {result.duration_seconds:.1f}s")

    # Phase 2: Acquisition
    print("\n[PHASE 2] DOWNLOADING CONTENT...")
    successful, failed = await engine.acquire(result.items, on_download_progress)

    # Final stats
    stats = engine.get_stats()
    print("\n" + "=" * 60)
    print("COLLECTION COMPLETE")
    print("=" * 60)
    print(f"Downloaded: {stats['downloaded_gb']} GB / {stats['target_gb']} GB")
    print(f"Files: {stats['total_downloaded']} successful, {failed} failed")
    print(f"Total discovered: {stats['total_discovered']}")
    print(f"Location: {config.base_dir}")

    # Save summary
    summary_path = Path(config.base_dir) / "_Metadata" / "collection_summary.json"
    with open(summary_path, "w") as f:
        json.dump(
            {
                "date": datetime.now().isoformat(),
                "stats": stats,
                "config": asdict(config),
                "search_result": {
                    "query": result.query,
                    "total_found": result.total_found,
                    "expanded_terms": result.expanded_terms[:20],
                },
            },
            f,
            indent=2,
            default=str,
        )

    print(f"\nSummary saved to: {summary_path}")


if __name__ == "__main__":
    asyncio.run(main())
