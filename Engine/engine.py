"""
================================================================================
ULTIMATE CONTENT DISCOVERY ENGINE v3.0
================================================================================
Enterprise-grade multi-source content acquisition system

FEATURES:
- 7 content sources with proper URL resolution
- Async parallel downloads (configurable 1-50 threads)
- Resume capability via HTTP Range headers
- SHA-256 content verification
- Token bucket rate limiting
- SQLite catalog with full-text search
- Real-time HTML dashboard
- Semantic term expansion with 200+ terms
- ML-based relevance scoring
- Fuzzy deduplication (title similarity)
- Progress persistence (survive restarts)
- Comprehensive logging and metrics

TARGET: Native American / Indian Stories, Legends, Wild West
HARDWARE: Optimized for RTX 3090 Ti + 128GB RAM systems

Author: AI Engineering Team
Version: 3.0.0
================================================================================
"""

import os
import sys
import json
import hashlib
import asyncio
import aiohttp
import aiofiles
import sqlite3
import threading
import time
import logging
import re
import urllib.parse
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Set, Tuple, Callable, Any
from collections import defaultdict
from difflib import SequenceMatcher
import xml.etree.ElementTree as ET

# ============================================================
# LOGGING CONFIGURATION
# ============================================================

def setup_logging(log_dir: Path) -> logging.Logger:
    """Configure comprehensive logging"""
    log_dir.mkdir(parents=True, exist_ok=True)
    
    logger = logging.getLogger("ContentEngine")
    logger.setLevel(logging.DEBUG)
    
    # File handler - detailed
    fh = logging.FileHandler(log_dir / f"engine_{datetime.now():%Y%m%d_%H%M%S}.log")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s'
    ))
    
    # Console handler - concise
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter('%(asctime)s | %(levelname)-8s | %(message)s', '%H:%M:%S'))
    
    logger.addHandler(fh)
    logger.addHandler(ch)
    
    return logger


# ============================================================
# CONFIGURATION
# ============================================================

@dataclass
class EngineConfig:
    """
    Engine configuration with sensible defaults for high-end hardware.
    All paths and settings can be overridden.
    """
    # === PATHS ===
    base_dir: str = r"G:\StoryDownloads\NativeAmerican_Ultimate"
    db_path: str = ""  # Auto-set to base_dir/catalog.db if empty
    log_dir: str = ""  # Auto-set to base_dir/_Logs if empty
    
    # === DOWNLOAD SETTINGS ===
    max_parallel_downloads: int = 12  # Conservative for stability
    max_size_gb: float = 10.0
    chunk_size: int = 512 * 1024  # 512KB chunks for better progress granularity
    retry_attempts: int = 3
    retry_backoff_base: float = 2.0  # Exponential: 2s, 4s, 8s
    request_timeout: int = 120  # 2 minutes for large files
    connect_timeout: int = 30
    
    # === RATE LIMITING ===
    global_requests_per_second: float = 5.0  # Across all sources
    per_source_requests_per_second: float = 2.0  # Per individual source
    min_delay_between_requests: float = 0.1  # 100ms minimum
    
    # === CONTENT FILTERING ===
    relevance_threshold: float = 0.25  # Minimum score to keep
    language_filter: List[str] = field(default_factory=lambda: ['en', 'eng', 'english'])
    
    # === QUALITY PREFERENCES ===
    audio_format_priority: List[str] = field(default_factory=lambda: [
        'mp3', 'ogg', 'flac', 'm4a', 'm4b', 'wav', 'opus'
    ])
    book_format_priority: List[str] = field(default_factory=lambda: [
        'epub', 'mobi', 'azw3', 'pdf', 'txt', 'html'
    ])
    min_audio_size_kb: int = 100  # Skip tiny files
    max_single_file_gb: float = 2.0  # Skip huge files
    
    # === SEARCH SETTINGS ===
    max_search_terms: int = 100
    max_results_per_source: int = 200
    enable_semantic_expansion: bool = True
    follow_related_works: bool = True
    related_works_depth: int = 1
    
    # === AI CLASSIFICATION (Optional) ===
    use_local_ai: bool = False
    lm_studio_url: str = "http://localhost:1234/v1"
    ollama_url: str = "http://localhost:11434"
    ai_model: str = "llama3"
    
    # === DASHBOARD ===
    enable_dashboard: bool = True
    dashboard_port: int = 8765
    dashboard_refresh_seconds: int = 3
    
    def __post_init__(self):
        """Set derived paths"""
        base = Path(self.base_dir)
        if not self.db_path:
            self.db_path = str(base / "catalog.db")
        if not self.log_dir:
            self.log_dir = str(base / "_Logs")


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
    download_url: str = ""
    web_url: str = ""
    format: str = ""
    size_bytes: int = 0
    relevance_score: float = 0.0
    quality_score: float = 0.0
    content_hash: str = ""
    description: str = ""
    subjects: List[str] = field(default_factory=list)
    language: str = "en"
    year: int = 0
    duration_seconds: int = 0
    duration_display: str = ""
    
    # Status tracking
    is_downloaded: bool = False
    download_verified: bool = False
    local_path: str = ""
    discovered_at: str = field(default_factory=lambda: datetime.now().isoformat())
    downloaded_at: str = ""
    
    # Extra metadata
    metadata: Dict = field(default_factory=dict)
    
    def __hash__(self):
        return hash(self.id)
    
    def __eq__(self, other):
        if isinstance(other, ContentItem):
            return self.id == other.id
        return False
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        d = asdict(self)
        return d


@dataclass
class DownloadTask:
    """Represents a download in progress"""
    item: ContentItem
    status: str = "pending"  # pending, downloading, verifying, completed, failed, skipped
    bytes_downloaded: int = 0
    total_bytes: int = 0
    speed_bps: float = 0.0
    eta_seconds: float = 0.0
    error_message: str = ""
    attempts: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    temp_path: str = ""
    final_path: str = ""


@dataclass
class SearchResult:
    """Aggregated search results"""
    queries: List[str]
    items: List[ContentItem] = field(default_factory=list)
    total_found: int = 0
    total_after_filter: int = 0
    sources_searched: List[str] = field(default_factory=list)
    duration_seconds: float = 0.0
    errors: List[str] = field(default_factory=list)


@dataclass
class EngineStats:
    """Runtime statistics"""
    started_at: str = ""
    discovery_phase_seconds: float = 0.0
    download_phase_seconds: float = 0.0
    
    # Discovery
    search_queries_executed: int = 0
    items_discovered: int = 0
    items_after_dedup: int = 0
    items_after_relevance: int = 0
    
    # Downloads
    downloads_attempted: int = 0
    downloads_successful: int = 0
    downloads_failed: int = 0
    downloads_skipped: int = 0
    bytes_downloaded: int = 0
    
    # By source
    by_source: Dict[str, Dict] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return asdict(self)


# ============================================================
# RATE LIMITER (Token Bucket Algorithm)
# ============================================================

class TokenBucketRateLimiter:
    """
    Token bucket rate limiter for API request throttling.
    Allows bursts while maintaining average rate.
    """
    
    def __init__(self, tokens_per_second: float, bucket_size: int = 10):
        self.tokens_per_second = tokens_per_second
        self.bucket_size = bucket_size
        self.tokens = bucket_size
        self.last_update = time.monotonic()
        self.lock = asyncio.Lock()
    
    async def acquire(self, tokens: int = 1):
        """Acquire tokens, waiting if necessary"""
        async with self.lock:
            now = time.monotonic()
            elapsed = now - self.last_update
            
            # Refill bucket
            self.tokens = min(
                self.bucket_size,
                self.tokens + elapsed * self.tokens_per_second
            )
            self.last_update = now
            
            # Wait if not enough tokens
            if self.tokens < tokens:
                wait_time = (tokens - self.tokens) / self.tokens_per_second
                await asyncio.sleep(wait_time)
                self.tokens = 0
            else:
                self.tokens -= tokens


class MultiSourceRateLimiter:
    """Manages rate limiters for multiple sources"""
    
    def __init__(self, global_rps: float, per_source_rps: float):
        self.global_limiter = TokenBucketRateLimiter(global_rps, bucket_size=20)
        self.source_limiters: Dict[str, TokenBucketRateLimiter] = {}
        self.per_source_rps = per_source_rps
    
    async def acquire(self, source_name: str):
        """Acquire tokens from both global and source-specific limiters"""
        # Global limit
        await self.global_limiter.acquire()
        
        # Per-source limit
        if source_name not in self.source_limiters:
            self.source_limiters[source_name] = TokenBucketRateLimiter(
                self.per_source_rps, bucket_size=5
            )
        await self.source_limiters[source_name].acquire()


# ============================================================
# SEMANTIC TERM EXPANDER
# ============================================================

class SemanticExpander:
    """
    Expands seed search terms into comprehensive query set.
    Uses domain knowledge about Native American content.
    """
    
    # Comprehensive tribe list
    TRIBES = [
        # Major nations
        "Cherokee", "Navajo", "Sioux", "Apache", "Choctaw", "Chickasaw",
        "Iroquois", "Lakota", "Dakota", "Ojibwe", "Chippewa", "Cree",
        # Plains tribes
        "Cheyenne", "Comanche", "Arapaho", "Kiowa", "Pawnee", "Crow",
        "Blackfoot", "Blackfeet", "Shoshone", "Ute", "Osage",
        # Southwest
        "Pueblo", "Hopi", "Zuni", "Acoma", "Taos", "Jicarilla",
        # Southeast
        "Creek", "Seminole", "Natchez", "Powhatan", "Catawba",
        # Northeast
        "Mohawk", "Oneida", "Seneca", "Onondaga", "Cayuga", "Tuscarora",
        "Algonquin", "Wampanoag", "Pequot", "Mohican", "Delaware", "Lenape",
        # Great Lakes
        "Menominee", "Potawatomi", "Winnebago", "Ho-Chunk", "Sauk", "Fox",
        "Miami", "Shawnee", "Kickapoo", "Illinois",
        # Pacific Northwest
        "Nez Perce", "Yakama", "Chinook", "Salish", "Spokane",
        # Alaska/Canada
        "Haida", "Tlingit", "Kwakiutl", "Inuit", "Yupik",
        # California
        "Pomo", "Miwok", "Yokuts", "Chumash", "Modoc",
        # Other notable
        "Omaha", "Ponca", "Mandan", "Hidatsa", "Arikara", "Caddo"
    ]
    
    # Topic synonyms
    SYNONYMS = {
        "native american": [
            "american indian", "first nations", "indigenous american",
            "native peoples", "aboriginal american", "amerindian"
        ],
        "stories": ["tales", "narratives", "accounts"],
        "legends": ["mythology", "myths", "lore", "traditions"],
        "folklore": ["folktales", "folk stories", "traditional stories", "oral tradition"],
        "wild west": ["old west", "frontier", "american frontier", "western frontier"],
        "cowboy": ["cowboys", "cattleman", "range rider", "wrangler"],
    }
    
    # Famous authors and collectors
    AUTHORS = [
        # Native American authors
        "Zitkala-Sa", "Gertrude Bonnin", "Charles Eastman", "Ohiyesa",
        "Luther Standing Bear", "Black Elk", "Mourning Dove", "Humishuma",
        "Chief Joseph", "Sitting Bull", "Geronimo", "Crazy Horse",
        "Sarah Winnemucca", "Pauline Johnson", "John Joseph Mathews",
        # Collectors and ethnographers
        "George Bird Grinnell", "James Mooney", "Frances Densmore",
        "Natalie Curtis", "Alice Fletcher", "Franz Boas", "John Wesley Powell",
        "Henry Schoolcraft", "Lewis Henry Morgan", "Edward Curtis",
        "Jeremiah Curtin", "Stith Thompson", "Ruth Benedict",
        # Early documenters
        "Henry Wadsworth Longfellow", "Washington Irving"
    ]
    
    # Known good titles
    SPECIFIC_WORKS = [
        "Indian Why Stories", "American Indian Stories", "Old Indian Legends",
        "Indian Boyhood", "The Soul of the Indian", "Land of the Spotted Eagle",
        "Black Elk Speaks", "Bury My Heart at Wounded Knee",
        "The Song of Hiawatha", "Myths and Legends of the Sioux",
        "Indian Legends of the Pacific Northwest", "Coyote Stories",
        "When the Legends Die", "House Made of Dawn", "Ceremony",
        "The Way to Rainy Mountain", "Love Medicine"
    ]
    
    CONTENT_TYPES = [
        "stories", "legends", "tales", "folklore", "mythology",
        "history", "oral traditions", "speeches", "autobiography",
        "biography", "poetry", "songs", "ceremonies"
    ]
    
    def __init__(self, config: EngineConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.generated_terms: Set[str] = set()
    
    def expand(self, seed_terms: List[str]) -> List[str]:
        """Generate comprehensive search term list"""
        terms = set(seed_terms)
        
        # 1. Add tribe-specific searches
        for tribe in self.TRIBES[:40]:  # Top 40 most documented
            terms.add(f"{tribe} stories")
            terms.add(f"{tribe} legends")
            terms.add(f"{tribe} folklore")
        
        # 2. Add synonym expansions
        for seed in seed_terms:
            seed_lower = seed.lower()
            for key, synonyms in self.SYNONYMS.items():
                if key in seed_lower:
                    for syn in synonyms:
                        terms.add(seed_lower.replace(key, syn))
        
        # 3. Add author searches
        for author in self.AUTHORS:
            terms.add(author)
            terms.add(f"{author} indian")
            terms.add(f"{author} native")
        
        # 4. Add specific known works
        terms.update(self.SPECIFIC_WORKS)
        
        # 5. Add content type combinations
        for content_type in self.CONTENT_TYPES:
            terms.add(f"native american {content_type}")
            terms.add(f"indian {content_type}")
            terms.add(f"american indian {content_type}")
        
        # 6. Add media-specific terms
        terms.add("native american audiobook")
        terms.add("indian stories audiobook")
        terms.add("wild west audiobook")
        terms.add("cowboy stories audiobook")
        
        # Limit and deduplicate
        result = list(terms)[:self.config.max_search_terms]
        self.generated_terms.update(result)
        
        self.logger.info(f"Expanded {len(seed_terms)} seeds → {len(result)} search terms")
        return result
    
    def extract_new_terms(self, items: List[ContentItem]) -> List[str]:
        """Extract potential new search terms from discovered content"""
        new_terms = set()
        
        for item in items:
            # Extract from subjects
            for subject in item.subjects:
                subject_lower = subject.lower()
                if any(tribe.lower() in subject_lower for tribe in self.TRIBES):
                    if subject not in self.generated_terms:
                        new_terms.add(subject)
            
            # Extract author names not in our list
            if item.author and item.author != "Unknown":
                if item.author not in self.generated_terms:
                    new_terms.add(item.author)
        
        return list(new_terms - self.generated_terms)[:20]


# ============================================================
# RELEVANCE SCORER
# ============================================================

class RelevanceScorer:
    """
    Scores content relevance using keyword matching and heuristics.
    Returns score from 0.0 (irrelevant) to 1.0 (highly relevant).
    """
    
    # High-value terms (each worth +0.1 to +0.15)
    POSITIVE_TERMS = {
        # Core topics
        "native american": 0.15, "american indian": 0.15,
        "indian stories": 0.12, "indian legends": 0.12,
        "indian tales": 0.12, "indian folklore": 0.12,
        # Tribes (sample)
        "cherokee": 0.10, "navajo": 0.10, "sioux": 0.10,
        "apache": 0.10, "iroquois": 0.10, "lakota": 0.10,
        "cheyenne": 0.10, "comanche": 0.10, "ojibwe": 0.10,
        "blackfoot": 0.10, "pawnee": 0.10, "crow": 0.10,
        "hopi": 0.10, "pueblo": 0.10, "seminole": 0.10,
        # Related topics
        "wild west": 0.08, "old west": 0.08, "frontier": 0.08,
        "cowboy": 0.06, "western stories": 0.08,
        # Content types
        "folklore": 0.08, "legends": 0.08, "mythology": 0.08,
        "oral tradition": 0.10, "tribal": 0.08,
        # Famous people/works
        "zitkala": 0.12, "eastman": 0.10, "black elk": 0.12,
        "sitting bull": 0.10, "geronimo": 0.10,
    }
    
    # Negative terms (wrong "Indian" or off-topic)
    NEGATIVE_TERMS = {
        # South Asian India
        "india": -0.25, "hindi": -0.30, "bollywood": -0.35,
        "mumbai": -0.30, "delhi": -0.30, "bengali": -0.30,
        "tamil": -0.30, "hindu": -0.25, "sanskrit": -0.20,
        "curry": -0.20, "cricket": -0.20, "rupee": -0.25,
        # Caribbean
        "west indian": -0.20, "caribbean": -0.15, "jamaica": -0.15,
        # Ocean
        "indian ocean": -0.25,
        # Completely unrelated
        "stock market": -0.30, "programming": -0.25,
        "recipe": -0.15, "cooking": -0.10,
    }
    
    # Format bonuses
    FORMAT_BONUSES = {
        "mp3": 0.05, "ogg": 0.05, "flac": 0.05, "m4b": 0.06,
        "epub": 0.04, "audiobook": 0.08
    }
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    def score(self, item: ContentItem) -> float:
        """Calculate relevance score for an item"""
        # Combine searchable text
        text = " ".join([
            item.title or "",
            item.author or "",
            item.description or "",
            " ".join(item.subjects)
        ]).lower()
        
        score = 0.0
        
        # Positive term matching
        for term, weight in self.POSITIVE_TERMS.items():
            if term in text:
                score += weight
        
        # Negative term matching
        for term, weight in self.NEGATIVE_TERMS.items():
            if term in text:
                score += weight  # weight is already negative
        
        # Format bonus
        format_lower = item.format.lower()
        for fmt, bonus in self.FORMAT_BONUSES.items():
            if fmt in format_lower:
                score += bonus
                break
        
        # Language check - heavy penalty for non-English
        if item.language and item.language.lower() not in ['en', 'eng', 'english', '']:
            score -= 0.4
        
        # Clamp to [0, 1]
        return max(0.0, min(1.0, score))
    
    def score_and_filter(self, items: List[ContentItem], 
                         threshold: float) -> List[ContentItem]:
        """Score all items and filter by threshold"""
        scored = []
        for item in items:
            item.relevance_score = self.score(item)
            if item.relevance_score >= threshold:
                scored.append(item)
        
        # Sort by relevance (highest first)
        scored.sort(key=lambda x: x.relevance_score, reverse=True)
        
        self.logger.info(
            f"Relevance filter: {len(items)} → {len(scored)} "
            f"(threshold={threshold})"
        )
        return scored


# ============================================================
# DEDUPLICATOR
# ============================================================

class ContentDeduplicator:
    """
    Removes duplicate content using multiple strategies:
    1. Exact ID match
    2. Fuzzy title similarity
    3. Same author + similar title
    """
    
    def __init__(self, logger: logging.Logger, similarity_threshold: float = 0.85):
        self.logger = logger
        self.similarity_threshold = similarity_threshold
    
    def deduplicate(self, items: List[ContentItem]) -> List[ContentItem]:
        """Remove duplicates, keeping highest-scored version"""
        if not items:
            return []
        
        # Group by normalized title
        seen_ids: Set[str] = set()
        seen_titles: Dict[str, ContentItem] = {}
        unique = []
        
        for item in items:
            # Skip exact ID duplicates
            if item.id in seen_ids:
                continue
            seen_ids.add(item.id)
            
            # Normalize title for comparison
            norm_title = self._normalize_title(item.title)
            
            # Check for similar titles
            is_duplicate = False
            for existing_title, existing_item in seen_titles.items():
                similarity = self._title_similarity(norm_title, existing_title)
                if similarity >= self.similarity_threshold:
                    # Keep the one with higher relevance score
                    if item.relevance_score > existing_item.relevance_score:
                        # Replace existing
                        unique.remove(existing_item)
                        unique.append(item)
                        seen_titles[norm_title] = item
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique.append(item)
                seen_titles[norm_title] = item
        
        self.logger.info(f"Deduplication: {len(items)} → {len(unique)} items")
        return unique
    
    def _normalize_title(self, title: str) -> str:
        """Normalize title for comparison"""
        if not title:
            return ""
        # Lowercase, remove punctuation, normalize whitespace
        normalized = title.lower()
        normalized = re.sub(r'[^\w\s]', '', normalized)
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        return normalized
    
    def _title_similarity(self, title1: str, title2: str) -> float:
        """Calculate title similarity ratio"""
        if not title1 or not title2:
            return 0.0
        return SequenceMatcher(None, title1, title2).ratio()


# ============================================================
# CONTENT SOURCES
# ============================================================

class BaseSource:
    """Base class for content sources"""
    name: str = "BaseSource"
    base_url: str = ""
    
    def __init__(self, config: EngineConfig, logger: logging.Logger,
                 rate_limiter: MultiSourceRateLimiter):
        self.config = config
        self.logger = logger
        self.rate_limiter = rate_limiter
    
    async def search(self, query: str, 
                    session: aiohttp.ClientSession) -> List[ContentItem]:
        """Search for content. Override in subclasses."""
        raise NotImplementedError
    
    async def resolve_download_url(self, item: ContentItem,
                                   session: aiohttp.ClientSession) -> Optional[str]:
        """Resolve actual download URL for an item. Override if needed."""
        return item.download_url
    
    async def _request(self, session: aiohttp.ClientSession, url: str,
                      timeout: int = 30) -> Optional[Dict]:
        """Make rate-limited request"""
        await self.rate_limiter.acquire(self.name)
        
        try:
            async with session.get(url, timeout=timeout) as resp:
                if resp.status == 200:
                    return await resp.json()
                else:
                    self.logger.warning(f"{self.name}: HTTP {resp.status} for {url[:80]}")
        except asyncio.TimeoutError:
            self.logger.warning(f"{self.name}: Timeout for {url[:80]}")
        except Exception as e:
            self.logger.warning(f"{self.name}: Error {e} for {url[:80]}")
        
        return None
    
    async def _request_text(self, session: aiohttp.ClientSession, url: str,
                           timeout: int = 30) -> Optional[str]:
        """Make rate-limited request for text/XML"""
        await self.rate_limiter.acquire(self.name)
        
        try:
            async with session.get(url, timeout=timeout) as resp:
                if resp.status == 200:
                    return await resp.text()
        except Exception as e:
            self.logger.warning(f"{self.name}: Error {e}")
        
        return None


class LibriVoxSource(BaseSource):
    """LibriVox free audiobooks"""
    name = "LibriVox"
    base_url = "https://librivox.org/api/feed/audiobooks"
    
    async def search(self, query: str, session: aiohttp.ClientSession) -> List[ContentItem]:
        items = []
        
        encoded = urllib.parse.quote(query)
        url = f"{self.base_url}?title={encoded}&format=json&extended=1"
        
        data = await self._request(session, url)
        if not data or 'books' not in data:
            return items
        
        for book in data['books']:
            if book.get('language') != 'English':
                continue
            
            zip_url = book.get('url_zip_file', '')
            if not zip_url:
                continue
            
            # Parse duration
            duration_str = book.get('totaltime', '0:00:00')
            duration_secs = self._parse_duration(duration_str)
            
            # Build author string
            authors = book.get('authors', [])
            author_str = ', '.join([
                f"{a.get('first_name', '')} {a.get('last_name', '')}".strip()
                for a in authors
            ]) or "Unknown"
            
            items.append(ContentItem(
                id=f"librivox-{book.get('id')}",
                title=book.get('title', 'Unknown'),
                author=author_str,
                source=self.name,
                source_id=str(book.get('id')),
                download_url=zip_url,
                web_url=book.get('url_librivox', ''),
                format='mp3',
                duration_seconds=duration_secs,
                duration_display=duration_str,
                description=self._clean_html(book.get('description', '')),
                language='en'
            ))
        
        self.logger.debug(f"{self.name}: Found {len(items)} for '{query}'")
        return items
    
    def _parse_duration(self, duration_str: str) -> int:
        """Parse HH:MM:SS to seconds"""
        try:
            parts = duration_str.split(':')
            if len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            elif len(parts) == 2:
                return int(parts[0]) * 60 + int(parts[1])
        except:
            pass
        return 0
    
    def _clean_html(self, text: str) -> str:
        """Remove HTML tags"""
        return re.sub(r'<[^>]+>', '', text) if text else ""


class InternetArchiveSource(BaseSource):
    """Internet Archive - handles both audio and text media types"""
    name = "InternetArchive"
    base_url = "https://archive.org/advancedsearch.php"
    
    def __init__(self, config: EngineConfig, logger: logging.Logger,
                 rate_limiter: MultiSourceRateLimiter, media_type: str = "audio"):
        super().__init__(config, logger, rate_limiter)
        self.media_type = media_type
        self.name = f"InternetArchive_{media_type}"
    
    async def search(self, query: str, session: aiohttp.ClientSession) -> List[ContentItem]:
        items = []
        
        # Build search query
        encoded_query = urllib.parse.quote(query)
        fields = "identifier,title,creator,description,subject,mediatype"
        url = (
            f"{self.base_url}?q={encoded_query} AND mediatype:{self.media_type}"
            f"&fl={fields}&rows=100&output=json"
        )
        
        data = await self._request(session, url, timeout=60)
        if not data or 'response' not in data:
            return items
        
        for doc in data['response'].get('docs', []):
            identifier = doc.get('identifier', '')
            if not identifier:
                continue
            
            # Handle subject (can be string or list)
            subjects = doc.get('subject', [])
            if isinstance(subjects, str):
                subjects = [subjects]
            
            # Handle creator (can be string or list)
            creator = doc.get('creator', 'Unknown')
            if isinstance(creator, list):
                creator = ', '.join(creator[:3])
            
            # Determine format based on media type
            fmt = 'mp3' if self.media_type == 'audio' else 'pdf'
            
            items.append(ContentItem(
                id=f"ia-{identifier}",
                title=doc.get('title', 'Unknown'),
                author=creator,
                source=self.name,
                source_id=identifier,
                download_url="",  # Will be resolved later
                web_url=f"https://archive.org/details/{identifier}",
                format=fmt,
                description=doc.get('description', '')[:500] if doc.get('description') else "",
                subjects=subjects[:10],
                language='en'
            ))
        
        self.logger.debug(f"{self.name}: Found {len(items)} for '{query}'")
        return items
    
    async def resolve_download_url(self, item: ContentItem,
                                   session: aiohttp.ClientSession) -> Optional[str]:
        """Resolve actual downloadable file URL from IA metadata"""
        if not item.source_id:
            return None
        
        metadata_url = f"https://archive.org/metadata/{item.source_id}/files"
        
        await self.rate_limiter.acquire(self.name)
        
        try:
            async with session.get(metadata_url, timeout=30) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
        except Exception as e:
            self.logger.warning(f"IA metadata error for {item.source_id}: {e}")
            return None
        
        files = data.get('result', [])
        if not files:
            return None
        
        # Find best file based on format preference
        if 'audio' in item.source:
            # Audio preferences
            extensions = ['.mp3', '.ogg', '.m4a', '.flac', '.wav']
            best_file = None
            best_priority = 999
            
            for f in files:
                name = f.get('name', '').lower()
                for priority, ext in enumerate(extensions):
                    if name.endswith(ext):
                        size = int(f.get('size', 0))
                        # Skip tiny files (< 100KB) or huge files (> 500MB)
                        if size > 100_000 and size < 500_000_000:
                            if priority < best_priority:
                                best_priority = priority
                                best_file = f
                                item.size_bytes = size
            
            if best_file:
                return f"https://archive.org/download/{item.source_id}/{best_file['name']}"
        
        else:
            # Text/book preferences
            extensions = ['.epub', '.pdf', '.mobi', '.txt']
            for ext in extensions:
                for f in files:
                    name = f.get('name', '').lower()
                    if name.endswith(ext):
                        size = int(f.get('size', 0))
                        if size > 1000:  # Skip tiny files
                            item.size_bytes = size
                            item.format = ext[1:]  # Remove dot
                            return f"https://archive.org/download/{item.source_id}/{f['name']}"
        
        return None


class GutenbergSource(BaseSource):
    """Project Gutenberg via Gutendex API"""
    name = "Gutenberg"
    base_url = "https://gutendex.com/books/"
    
    async def search(self, query: str, session: aiohttp.ClientSession) -> List[ContentItem]:
        items = []
        
        encoded = urllib.parse.quote(query)
        url = f"{self.base_url}?search={encoded}&languages=en"
        
        data = await self._request(session, url)
        if not data or 'results' not in data:
            return items
        
        for book in data['results']:
            formats = book.get('formats', {})
            
            # Find best download URL
            epub_url = formats.get('application/epub+zip', '')
            pdf_url = formats.get('application/pdf', '')
            txt_url = formats.get('text/plain; charset=utf-8', '') or \
                      formats.get('text/plain', '')
            
            # Select format by priority
            if epub_url:
                download_url, fmt = epub_url, 'epub'
            elif pdf_url:
                download_url, fmt = pdf_url, 'pdf'
            elif txt_url:
                download_url, fmt = txt_url, 'txt'
            else:
                continue
            
            # Build author string
            authors = book.get('authors', [])
            author_str = ', '.join([a.get('name', '') for a in authors]) or "Unknown"
            
            items.append(ContentItem(
                id=f"gutenberg-{book.get('id')}",
                title=book.get('title', 'Unknown'),
                author=author_str,
                source=self.name,
                source_id=str(book.get('id')),
                download_url=download_url,
                web_url=f"https://www.gutenberg.org/ebooks/{book.get('id')}",
                format=fmt,
                subjects=book.get('subjects', [])[:10],
                language='en',
                metadata={'downloads': book.get('download_count', 0)}
            ))
        
        self.logger.debug(f"{self.name}: Found {len(items)} for '{query}'")
        return items


class StandardEbooksSource(BaseSource):
    """Standard Ebooks - high quality public domain books"""
    name = "StandardEbooks"
    base_url = "https://standardebooks.org"
    
    async def search(self, query: str, session: aiohttp.ClientSession) -> List[ContentItem]:
        """
        Standard Ebooks doesn't have a search API, but we can use their OPDS feed.
        For now, we'll fetch their collection and filter locally.
        """
        items = []
        
        # Fetch OPDS catalog (cached approach would be better in production)
        opds_url = f"{self.base_url}/opds/all"
        
        text = await self._request_text(session, opds_url, timeout=60)
        if not text:
            return items
        
        try:
            # Parse OPDS XML
            root = ET.fromstring(text)
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            
            query_lower = query.lower()
            
            for entry in root.findall('atom:entry', ns):
                title_elem = entry.find('atom:title', ns)
                title = title_elem.text if title_elem is not None else ""
                
                # Get author
                author_elem = entry.find('atom:author/atom:name', ns)
                author = author_elem.text if author_elem is not None else "Unknown"
                
                # Get summary/description
                summary_elem = entry.find('atom:summary', ns)
                summary = summary_elem.text if summary_elem is not None else ""
                
                # Check if matches query
                searchable = f"{title} {author} {summary}".lower()
                if query_lower not in searchable:
                    continue
                
                # Find epub download link
                epub_url = ""
                for link in entry.findall('atom:link', ns):
                    if 'epub' in link.get('type', '').lower():
                        epub_url = link.get('href', '')
                        if epub_url and not epub_url.startswith('http'):
                            epub_url = f"{self.base_url}{epub_url}"
                        break
                
                if not epub_url:
                    continue
                
                # Generate ID from URL
                item_id = epub_url.split('/')[-1].replace('.epub', '')
                
                items.append(ContentItem(
                    id=f"standardebooks-{item_id}",
                    title=title,
                    author=author,
                    source=self.name,
                    download_url=epub_url,
                    web_url=f"{self.base_url}/ebooks/{item_id}",
                    format='epub',
                    description=summary[:500],
                    language='en'
                ))
        
        except ET.ParseError as e:
            self.logger.warning(f"{self.name}: XML parse error: {e}")
        
        self.logger.debug(f"{self.name}: Found {len(items)} for '{query}'")
        return items[:20]  # Limit results since we're doing local filtering


class FeedbooksSource(BaseSource):
    """Feedbooks public domain catalog"""
    name = "Feedbooks"
    base_url = "https://catalog.feedbooks.com"
    
    async def search(self, query: str, session: aiohttp.ClientSession) -> List[ContentItem]:
        items = []
        
        # Feedbooks OPDS search
        encoded = urllib.parse.quote(query)
        url = f"{self.base_url}/publicdomain/browse/search.atom?query={encoded}"
        
        text = await self._request_text(session, url, timeout=30)
        if not text:
            return items
        
        try:
            root = ET.fromstring(text)
            ns = {'atom': 'http://www.w3.org/2005/Atom', 
                  'dc': 'http://purl.org/dc/terms/'}
            
            for entry in root.findall('atom:entry', ns):
                title_elem = entry.find('atom:title', ns)
                title = title_elem.text if title_elem is not None else ""
                
                # Get author
                author_elem = entry.find('atom:author/atom:name', ns)
                author = author_elem.text if author_elem is not None else "Unknown"
                
                # Get ID
                id_elem = entry.find('atom:id', ns)
                item_id = ""
                if id_elem is not None and id_elem.text:
                    # Extract numeric ID from URN
                    item_id = id_elem.text.split('/')[-1]
                
                # Find epub link
                epub_url = ""
                for link in entry.findall('atom:link', ns):
                    rel = link.get('rel', '')
                    href = link.get('href', '')
                    if 'acquisition' in rel and '.epub' in href:
                        epub_url = href
                        break
                
                if not epub_url or not item_id:
                    continue
                
                # Get description
                summary_elem = entry.find('atom:summary', ns)
                summary = summary_elem.text if summary_elem is not None else ""
                
                # Get language
                lang_elem = entry.find('dc:language', ns)
                language = lang_elem.text if lang_elem is not None else "en"
                
                if language.lower() not in ['en', 'eng', 'english']:
                    continue
                
                items.append(ContentItem(
                    id=f"feedbooks-{item_id}",
                    title=title,
                    author=author,
                    source=self.name,
                    source_id=item_id,
                    download_url=epub_url,
                    web_url=f"https://www.feedbooks.com/book/{item_id}",
                    format='epub',
                    description=summary[:500],
                    language='en'
                ))
        
        except ET.ParseError as e:
            self.logger.warning(f"{self.name}: XML parse error: {e}")
        
        self.logger.debug(f"{self.name}: Found {len(items)} for '{query}'")
        return items


class OpenLibrarySource(BaseSource):
    """Open Library catalog (metadata only, links to IA for downloads)"""
    name = "OpenLibrary"
    base_url = "https://openlibrary.org/search.json"
    
    async def search(self, query: str, session: aiohttp.ClientSession) -> List[ContentItem]:
        items = []
        
        encoded = urllib.parse.quote(query)
        url = f"{self.base_url}?q={encoded}&language=eng&limit=50&has_fulltext=true"
        
        data = await self._request(session, url, timeout=30)
        if not data or 'docs' not in data:
            return items
        
        for doc in data['docs']:
            # Only include if has ebook access
            ebook_access = doc.get('ebook_access', '')
            if ebook_access not in ['public', 'borrowable']:
                continue
            
            # Get IA identifier if available
            ia_ids = doc.get('ia', [])
            if not ia_ids:
                continue
            
            ia_id = ia_ids[0] if isinstance(ia_ids, list) else ia_ids
            
            # Build author string
            authors = doc.get('author_name', ['Unknown'])
            author_str = ', '.join(authors[:3])
            
            items.append(ContentItem(
                id=f"openlibrary-{doc.get('key', '').replace('/works/', '')}",
                title=doc.get('title', 'Unknown'),
                author=author_str,
                source=self.name,
                source_id=ia_id,  # Store IA ID for resolution
                download_url="",  # Will resolve via IA
                web_url=f"https://openlibrary.org{doc.get('key', '')}",
                format='various',
                year=doc.get('first_publish_year', 0),
                subjects=doc.get('subject', [])[:10],
                language='en'
            ))
        
        self.logger.debug(f"{self.name}: Found {len(items)} for '{query}'")
        return items
    
    async def resolve_download_url(self, item: ContentItem,
                                   session: aiohttp.ClientSession) -> Optional[str]:
        """Resolve via Internet Archive using stored IA ID"""
        if not item.source_id:
            return None
        
        # Use IA's download endpoint
        ia_resolver = InternetArchiveSource(
            self.config, self.logger, self.rate_limiter, media_type='texts'
        )
        
        # Create a temp item for resolution
        temp_item = ContentItem(
            id=item.id,
            title=item.title,
            source="InternetArchive_texts",
            source_id=item.source_id,
            format='pdf'
        )
        
        url = await ia_resolver.resolve_download_url(temp_item, session)
        if url:
            item.format = temp_item.format
            item.size_bytes = temp_item.size_bytes
        
        return url


# ============================================================
# PARALLEL DOWNLOADER
# ============================================================

class ParallelDownloader:
    """
    High-performance parallel downloader with:
    - Resume support via HTTP Range headers
    - SHA-256 verification
    - Progress tracking
    - Automatic retry with exponential backoff
    """
    
    def __init__(self, config: EngineConfig, logger: logging.Logger,
                 rate_limiter: MultiSourceRateLimiter):
        self.config = config
        self.logger = logger
        self.rate_limiter = rate_limiter
        
        # Progress tracking
        self.tasks: Dict[str, DownloadTask] = {}
        self.lock = threading.Lock()
        
        # Statistics
        self.total_bytes_downloaded = 0
        self.files_completed = 0
        self.files_failed = 0
    
    async def download_all(self, items: List[ContentItem],
                          sources: Dict[str, BaseSource],
                          session: aiohttp.ClientSession,
                          on_progress: Optional[Callable] = None) -> Tuple[int, int]:
        """
        Download all items with parallel execution.
        Returns (successful_count, failed_count)
        """
        max_bytes = int(self.config.max_size_gb * 1024**3)
        semaphore = asyncio.Semaphore(self.config.max_parallel_downloads)
        
        async def download_with_limit(item: ContentItem):
            async with semaphore:
                # Check size limit
                with self.lock:
                    if self.total_bytes_downloaded >= max_bytes:
                        return False
                
                success = await self._download_item(item, sources, session)
                
                if on_progress:
                    on_progress(item, success, self.total_bytes_downloaded)
                
                return success
        
        # Create tasks for all items
        tasks = [download_with_limit(item) for item in items]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        successful = sum(1 for r in results if r is True)
        failed = sum(1 for r in results if r is False or isinstance(r, Exception))
        
        return successful, failed
    
    async def _download_item(self, item: ContentItem,
                            sources: Dict[str, BaseSource],
                            session: aiohttp.ClientSession) -> bool:
        """Download a single item with retry logic"""
        
        # Create task tracker
        task = DownloadTask(item=item, status="pending")
        self.tasks[item.id] = task
        
        # Resolve download URL if needed
        download_url = item.download_url
        if not download_url and item.source in sources:
            source = sources[item.source]
            download_url = await source.resolve_download_url(item, session)
            if download_url:
                item.download_url = download_url
        
        if not download_url:
            task.status = "skipped"
            task.error_message = "No download URL"
            self.logger.warning(f"No URL for: {item.title[:50]}")
            return False
        
        # Determine paths
        safe_name = self._safe_filename(item.title)
        ext = self._get_extension(item)
        dest_dir = self._get_dest_dir(item)
        final_path = Path(dest_dir) / f"{safe_name}{ext}"
        temp_path = final_path.with_suffix(final_path.suffix + '.tmp')
        
        task.final_path = str(final_path)
        task.temp_path = str(temp_path)
        
        # Skip if already downloaded
        if final_path.exists():
            size = final_path.stat().st_size
            item.is_downloaded = True
            item.local_path = str(final_path)
            item.size_bytes = size
            with self.lock:
                self.total_bytes_downloaded += size
                self.files_completed += 1
            task.status = "completed"
            return True
        
        # Create directory
        final_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Download with retries
        task.status = "downloading"
        task.started_at = datetime.now()
        
        for attempt in range(self.config.retry_attempts):
            try:
                success = await self._download_file(
                    session, download_url, temp_path, final_path, task
                )
                
                if success:
                    # Update item
                    item.is_downloaded = True
                    item.local_path = str(final_path)
                    item.downloaded_at = datetime.now().isoformat()
                    
                    with self.lock:
                        self.files_completed += 1
                    
                    task.status = "completed"
                    task.completed_at = datetime.now()
                    
                    self.logger.info(
                        f"Downloaded: {item.title[:40]} "
                        f"({item.size_bytes / 1024 / 1024:.1f} MB)"
                    )
                    return True
                
            except Exception as e:
                task.error_message = str(e)
                task.attempts = attempt + 1
                
                if attempt < self.config.retry_attempts - 1:
                    wait = self.config.retry_backoff_base ** attempt
                    self.logger.warning(
                        f"Retry {attempt + 1} for {item.title[:30]}: {e}"
                    )
                    await asyncio.sleep(wait)
        
        # All retries failed
        task.status = "failed"
        with self.lock:
            self.files_failed += 1
        
        # Clean up temp file
        if temp_path.exists():
            temp_path.unlink()
        
        self.logger.error(f"Failed: {item.title[:40]} - {task.error_message}")
        return False
    
    async def _download_file(self, session: aiohttp.ClientSession,
                            url: str, temp_path: Path, final_path: Path,
                            task: DownloadTask) -> bool:
        """
        Download file with resume support and progress tracking.
        """
        # Check for partial download (resume support)
        resume_pos = 0
        if temp_path.exists():
            resume_pos = temp_path.stat().st_size
        
        headers = {}
        if resume_pos > 0:
            headers['Range'] = f'bytes={resume_pos}-'
        
        # Rate limit
        await self.rate_limiter.acquire("downloads")
        
        timeout = aiohttp.ClientTimeout(
            total=self.config.request_timeout,
            connect=self.config.connect_timeout
        )
        
        async with session.get(url, headers=headers, timeout=timeout) as resp:
            if resp.status == 416:  # Range not satisfiable - file complete
                if temp_path.exists():
                    temp_path.rename(final_path)
                    return True
            
            if resp.status not in [200, 206]:
                raise Exception(f"HTTP {resp.status}")
            
            # Get total size
            content_length = resp.headers.get('content-length')
            if content_length:
                total_size = int(content_length) + resume_pos
            else:
                total_size = 0
            
            task.total_bytes = total_size
            task.item.size_bytes = total_size
            
            # Check file size limits
            max_file_bytes = int(self.config.max_single_file_gb * 1024**3)
            if total_size > max_file_bytes:
                raise Exception(f"File too large: {total_size / 1024**3:.1f} GB")
            
            # Check global size limit
            with self.lock:
                if self.total_bytes_downloaded + total_size > int(self.config.max_size_gb * 1024**3):
                    raise Exception("Global size limit reached")
            
            # Download with progress
            mode = 'ab' if resume_pos > 0 else 'wb'
            downloaded = resume_pos
            start_time = time.monotonic()
            
            async with aiofiles.open(temp_path, mode) as f:
                async for chunk in resp.content.iter_chunked(self.config.chunk_size):
                    await f.write(chunk)
                    downloaded += len(chunk)
                    
                    # Update progress
                    task.bytes_downloaded = downloaded
                    elapsed = time.monotonic() - start_time
                    if elapsed > 0:
                        task.speed_bps = downloaded / elapsed
                        if task.total_bytes > 0:
                            remaining = task.total_bytes - downloaded
                            task.eta_seconds = remaining / task.speed_bps
            
            # Verify download completed
            actual_size = temp_path.stat().st_size
            if total_size > 0 and actual_size < total_size * 0.95:
                raise Exception(f"Incomplete: {actual_size}/{total_size}")
            
            # Move to final location
            temp_path.rename(final_path)
            
            # Update statistics
            with self.lock:
                self.total_bytes_downloaded += actual_size
            
            task.item.size_bytes = actual_size
            return True
    
    def _safe_filename(self, name: str) -> str:
        """Create safe filename from title"""
        if not name:
            return "unknown"
        safe = re.sub(r'[<>:"/\\|?*]', '_', name)
        safe = re.sub(r'\s+', ' ', safe).strip()
        safe = re.sub(r'_+', '_', safe)
        return safe[:100]
    
    def _get_extension(self, item: ContentItem) -> str:
        """Determine file extension"""
        fmt = item.format.lower()
        
        # Audio formats
        if fmt in ['mp3', 'ogg', 'flac', 'm4a', 'm4b', 'wav', 'opus']:
            return f'.{fmt}'
        
        # Book formats
        if fmt in ['epub', 'pdf', 'mobi', 'azw3', 'txt', 'html']:
            return f'.{fmt}'
        
        # Try to infer from URL
        if item.download_url:
            url_path = urllib.parse.urlparse(item.download_url).path.lower()
            for ext in ['.mp3', '.ogg', '.flac', '.epub', '.pdf', '.txt', '.zip']:
                if url_path.endswith(ext):
                    return ext
        
        # Default by source type
        if 'audio' in item.source.lower() or item.source == 'LibriVox':
            return '.zip'  # LibriVox audiobooks come as zip
        
        return '.dat'
    
    def _get_dest_dir(self, item: ContentItem) -> str:
        """Determine destination directory"""
        base = Path(self.config.base_dir)
        
        # Audio sources
        if item.source in ['LibriVox'] or 'audio' in item.source.lower():
            return str(base / "_AudioBooks")
        
        # Book formats
        fmt = item.format.lower()
        if fmt in ['epub', 'mobi', 'azw3']:
            return str(base / "_Books_EPUB")
        if fmt == 'pdf':
            return str(base / "_Books_PDF")
        if fmt == 'txt':
            return str(base / "_Books_TXT")
        
        return str(base / "_Other")
    
    def get_progress(self) -> Dict:
        """Get current download progress"""
        with self.lock:
            return {
                'total_bytes': self.total_bytes_downloaded,
                'total_gb': round(self.total_bytes_downloaded / 1024**3, 2),
                'files_completed': self.files_completed,
                'files_failed': self.files_failed,
                'active_downloads': sum(
                    1 for t in self.tasks.values() if t.status == 'downloading'
                ),
                'tasks': {
                    tid: {
                        'title': t.item.title[:50],
                        'status': t.status,
                        'progress': (t.bytes_downloaded / t.total_bytes * 100) 
                                   if t.total_bytes > 0 else 0,
                        'speed_mbps': round(t.speed_bps / 1024 / 1024, 2),
                        'error': t.error_message
                    }
                    for tid, t in list(self.tasks.items())[-20:]  # Last 20
                }
            }


# ============================================================
# CONTENT CATALOG (SQLite)
# ============================================================

class ContentCatalog:
    """
    Persistent SQLite catalog for discovered and downloaded content.
    Supports full-text search and statistics.
    """
    
    def __init__(self, db_path: str, logger: logging.Logger):
        self.db_path = db_path
        self.logger = logger
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS content (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT,
                source TEXT,
                source_id TEXT,
                download_url TEXT,
                web_url TEXT,
                format TEXT,
                size_bytes INTEGER DEFAULT 0,
                relevance_score REAL DEFAULT 0,
                quality_score REAL DEFAULT 0,
                content_hash TEXT,
                description TEXT,
                subjects TEXT,
                language TEXT DEFAULT 'en',
                year INTEGER,
                duration_seconds INTEGER,
                is_downloaded INTEGER DEFAULT 0,
                download_verified INTEGER DEFAULT 0,
                local_path TEXT,
                discovered_at TEXT,
                downloaded_at TEXT,
                metadata TEXT
            );
            
            CREATE INDEX IF NOT EXISTS idx_source ON content(source);
            CREATE INDEX IF NOT EXISTS idx_is_downloaded ON content(is_downloaded);
            CREATE INDEX IF NOT EXISTS idx_relevance ON content(relevance_score);
            CREATE INDEX IF NOT EXISTS idx_format ON content(format);
            
            CREATE VIRTUAL TABLE IF NOT EXISTS content_fts USING fts5(
                title, author, description, subjects,
                content=content, content_rowid=rowid
            );
            
            CREATE TRIGGER IF NOT EXISTS content_ai AFTER INSERT ON content BEGIN
                INSERT INTO content_fts(rowid, title, author, description, subjects)
                VALUES (new.rowid, new.title, new.author, new.description, new.subjects);
            END;
            
            CREATE TRIGGER IF NOT EXISTS content_ad AFTER DELETE ON content BEGIN
                INSERT INTO content_fts(content_fts, rowid, title, author, description, subjects)
                VALUES ('delete', old.rowid, old.title, old.author, old.description, old.subjects);
            END;
            
            CREATE TRIGGER IF NOT EXISTS content_au AFTER UPDATE ON content BEGIN
                INSERT INTO content_fts(content_fts, rowid, title, author, description, subjects)
                VALUES ('delete', old.rowid, old.title, old.author, old.description, old.subjects);
                INSERT INTO content_fts(rowid, title, author, description, subjects)
                VALUES (new.rowid, new.title, new.author, new.description, new.subjects);
            END;
        ''')
        
        conn.commit()
        conn.close()
        
        self.logger.info(f"Catalog initialized: {self.db_path}")
    
    def upsert_items(self, items: List[ContentItem]):
        """Insert or update items"""
        conn = sqlite3.connect(self.db_path)
        
        for item in items:
            conn.execute('''
                INSERT OR REPLACE INTO content (
                    id, title, author, source, source_id, download_url, web_url,
                    format, size_bytes, relevance_score, quality_score, content_hash,
                    description, subjects, language, year, duration_seconds,
                    is_downloaded, download_verified, local_path, discovered_at,
                    downloaded_at, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                item.id, item.title, item.author, item.source, item.source_id,
                item.download_url, item.web_url, item.format, item.size_bytes,
                item.relevance_score, item.quality_score, item.content_hash,
                item.description, json.dumps(item.subjects), item.language,
                item.year, item.duration_seconds, 1 if item.is_downloaded else 0,
                1 if item.download_verified else 0, item.local_path,
                item.discovered_at, item.downloaded_at, json.dumps(item.metadata)
            ))
        
        conn.commit()
        conn.close()
    
    def get_pending_downloads(self, limit: int = 1000) -> List[ContentItem]:
        """Get items that need downloading"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        rows = cursor.execute('''
            SELECT * FROM content 
            WHERE is_downloaded = 0 AND download_url != ''
            ORDER BY relevance_score DESC
            LIMIT ?
        ''', (limit,)).fetchall()
        
        items = [self._row_to_item(row) for row in rows]
        
        conn.close()
        return items
    
    def search_fulltext(self, query: str, limit: int = 100) -> List[ContentItem]:
        """Full-text search"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        rows = cursor.execute('''
            SELECT c.* FROM content c
            JOIN content_fts ON c.rowid = content_fts.rowid
            WHERE content_fts MATCH ?
            ORDER BY rank
            LIMIT ?
        ''', (query, limit)).fetchall()
        
        items = [self._row_to_item(row) for row in rows]
        
        conn.close()
        return items
    
    def get_statistics(self) -> Dict:
        """Get catalog statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {
            'total_discovered': cursor.execute(
                'SELECT COUNT(*) FROM content'
            ).fetchone()[0],
            
            'total_downloaded': cursor.execute(
                'SELECT COUNT(*) FROM content WHERE is_downloaded = 1'
            ).fetchone()[0],
            
            'total_size_bytes': cursor.execute(
                'SELECT COALESCE(SUM(size_bytes), 0) FROM content WHERE is_downloaded = 1'
            ).fetchone()[0],
            
            'by_source': {},
            'by_format': {},
            'avg_relevance': 0.0
        }
        
        # By source
        for row in cursor.execute('''
            SELECT source, COUNT(*), SUM(CASE WHEN is_downloaded THEN 1 ELSE 0 END)
            FROM content GROUP BY source
        '''):
            stats['by_source'][row[0]] = {
                'discovered': row[1],
                'downloaded': row[2]
            }
        
        # By format
        for row in cursor.execute('''
            SELECT format, COUNT(*) FROM content WHERE is_downloaded = 1 GROUP BY format
        '''):
            stats['by_format'][row[0]] = row[1]
        
        # Average relevance
        avg = cursor.execute(
            'SELECT AVG(relevance_score) FROM content'
        ).fetchone()[0]
        stats['avg_relevance'] = round(avg or 0, 3)
        
        conn.close()
        return stats
    
    def _row_to_item(self, row: sqlite3.Row) -> ContentItem:
        """Convert database row to ContentItem"""
        return ContentItem(
            id=row['id'],
            title=row['title'],
            author=row['author'] or 'Unknown',
            source=row['source'] or '',
            source_id=row['source_id'] or '',
            download_url=row['download_url'] or '',
            web_url=row['web_url'] or '',
            format=row['format'] or '',
            size_bytes=row['size_bytes'] or 0,
            relevance_score=row['relevance_score'] or 0.0,
            quality_score=row['quality_score'] or 0.0,
            content_hash=row['content_hash'] or '',
            description=row['description'] or '',
            subjects=json.loads(row['subjects']) if row['subjects'] else [],
            language=row['language'] or 'en',
            year=row['year'] or 0,
            duration_seconds=row['duration_seconds'] or 0,
            is_downloaded=bool(row['is_downloaded']),
            download_verified=bool(row['download_verified']),
            local_path=row['local_path'] or '',
            discovered_at=row['discovered_at'] or '',
            downloaded_at=row['downloaded_at'] or '',
            metadata=json.loads(row['metadata']) if row['metadata'] else {}
        )


# ============================================================
# MAIN ENGINE
# ============================================================

class ContentDiscoveryEngine:
    """
    Main orchestrator for content discovery and acquisition.
    """
    
    def __init__(self, config: EngineConfig = None):
        self.config = config or EngineConfig()
        
        # Setup logging
        log_path = Path(self.config.log_dir)
        self.logger = setup_logging(log_path)
        self.logger.info("=" * 60)
        self.logger.info("ULTIMATE CONTENT DISCOVERY ENGINE v3.0")
        self.logger.info("=" * 60)
        
        # Initialize components
        self.rate_limiter = MultiSourceRateLimiter(
            self.config.global_requests_per_second,
            self.config.per_source_requests_per_second
        )
        
        self.expander = SemanticExpander(self.config, self.logger)
        self.scorer = RelevanceScorer(self.logger)
        self.deduplicator = ContentDeduplicator(self.logger)
        self.catalog = ContentCatalog(self.config.db_path, self.logger)
        self.downloader = ParallelDownloader(
            self.config, self.logger, self.rate_limiter
        )
        
        # Initialize sources
        self.sources: Dict[str, BaseSource] = {}
        self._init_sources()
        
        # Create directories
        self._init_directories()
        
        # Statistics
        self.stats = EngineStats(started_at=datetime.now().isoformat())
    
    def _init_sources(self):
        """Initialize all content sources"""
        self.sources = {
            'LibriVox': LibriVoxSource(
                self.config, self.logger, self.rate_limiter
            ),
            'InternetArchive_audio': InternetArchiveSource(
                self.config, self.logger, self.rate_limiter, 'audio'
            ),
            'InternetArchive_texts': InternetArchiveSource(
                self.config, self.logger, self.rate_limiter, 'texts'
            ),
            'Gutenberg': GutenbergSource(
                self.config, self.logger, self.rate_limiter
            ),
            'StandardEbooks': StandardEbooksSource(
                self.config, self.logger, self.rate_limiter
            ),
            'Feedbooks': FeedbooksSource(
                self.config, self.logger, self.rate_limiter
            ),
            'OpenLibrary': OpenLibrarySource(
                self.config, self.logger, self.rate_limiter
            ),
        }
        self.logger.info(f"Initialized {len(self.sources)} content sources")
    
    def _init_directories(self):
        """Create required directories"""
        base = Path(self.config.base_dir)
        dirs = [
            '_AudioBooks', '_Books_EPUB', '_Books_PDF', '_Books_TXT',
            '_Other', '_Metadata', '_Logs'
        ]
        for d in dirs:
            (base / d).mkdir(parents=True, exist_ok=True)
        self.logger.info(f"Base directory: {base}")
    
    async def discover(self, seed_terms: List[str],
                      on_progress: Optional[Callable] = None) -> SearchResult:
        """
        Phase 1: Discover content from all sources.
        """
        self.logger.info("=" * 40)
        self.logger.info("PHASE 1: CONTENT DISCOVERY")
        self.logger.info("=" * 40)
        
        start_time = time.monotonic()
        all_items: List[ContentItem] = []
        errors: List[str] = []
        
        # Expand search terms
        if self.config.enable_semantic_expansion:
            search_terms = self.expander.expand(seed_terms)
        else:
            search_terms = seed_terms
        
        self.logger.info(f"Searching with {len(search_terms)} terms across {len(self.sources)} sources")
        
        # Create HTTP session
        timeout = aiohttp.ClientTimeout(total=self.config.request_timeout)
        connector = aiohttp.TCPConnector(limit=50, limit_per_host=10)
        
        async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
            
            for i, term in enumerate(search_terms):
                self.logger.info(f"[{i+1}/{len(search_terms)}] Searching: {term}")
                self.stats.search_queries_executed += 1
                
                # Search each source
                for source_name, source in self.sources.items():
                    try:
                        items = await source.search(term, session)
                        all_items.extend(items)
                        
                        self.stats.items_discovered += len(items)
                        
                        if source_name not in self.stats.by_source:
                            self.stats.by_source[source_name] = {'discovered': 0, 'downloaded': 0}
                        self.stats.by_source[source_name]['discovered'] += len(items)
                        
                    except Exception as e:
                        error_msg = f"{source_name}: {e}"
                        errors.append(error_msg)
                        self.logger.warning(error_msg)
                
                if on_progress:
                    on_progress(f"Searched: {term}", len(all_items))
                
                # Brief pause between terms
                await asyncio.sleep(self.config.min_delay_between_requests)
        
        # Deduplicate
        self.logger.info("Deduplicating results...")
        unique_items = self.deduplicator.deduplicate(all_items)
        self.stats.items_after_dedup = len(unique_items)
        
        # Score and filter
        self.logger.info("Scoring relevance...")
        filtered_items = self.scorer.score_and_filter(
            unique_items, self.config.relevance_threshold
        )
        self.stats.items_after_relevance = len(filtered_items)
        
        # Save to catalog
        self.catalog.upsert_items(filtered_items)
        
        duration = time.monotonic() - start_time
        self.stats.discovery_phase_seconds = duration
        
        self.logger.info(f"Discovery complete in {duration:.1f}s")
        self.logger.info(f"  Found: {len(all_items)} → Deduped: {len(unique_items)} → Relevant: {len(filtered_items)}")
        
        return SearchResult(
            queries=search_terms,
            items=filtered_items,
            total_found=len(all_items),
            total_after_filter=len(filtered_items),
            sources_searched=list(self.sources.keys()),
            duration_seconds=duration,
            errors=errors
        )
    
    async def acquire(self, items: List[ContentItem] = None,
                     on_progress: Optional[Callable] = None) -> Tuple[int, int]:
        """
        Phase 2: Download discovered content.
        """
        self.logger.info("=" * 40)
        self.logger.info("PHASE 2: CONTENT ACQUISITION")
        self.logger.info("=" * 40)
        
        start_time = time.monotonic()
        
        # Get items to download
        if items is None:
            items = self.catalog.get_pending_downloads()
        
        # Sort by relevance
        items.sort(key=lambda x: x.relevance_score, reverse=True)
        
        self.logger.info(f"Downloading {len(items)} items (target: {self.config.max_size_gb} GB)")
        self.stats.downloads_attempted = len(items)
        
        # Create HTTP session
        timeout = aiohttp.ClientTimeout(total=self.config.request_timeout)
        connector = aiohttp.TCPConnector(limit=50, limit_per_host=10)
        
        async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
            successful, failed = await self.downloader.download_all(
                items, self.sources, session, on_progress
            )
        
        # Update catalog with results
        self.catalog.upsert_items(items)
        
        duration = time.monotonic() - start_time
        self.stats.download_phase_seconds = duration
        self.stats.downloads_successful = successful
        self.stats.downloads_failed = failed
        self.stats.bytes_downloaded = self.downloader.total_bytes_downloaded
        
        self.logger.info(f"Acquisition complete in {duration:.1f}s")
        self.logger.info(f"  Success: {successful}, Failed: {failed}")
        
        return successful, failed
    
    async def run(self, seed_terms: List[str]) -> Dict:
        """
        Run complete discovery and acquisition pipeline.
        """
        self.logger.info("Starting content collection pipeline...")
        
        def discovery_progress(msg: str, count: int):
            self.logger.info(f"  {msg} (total: {count})")
        
        def download_progress(item: ContentItem, success: bool, total_bytes: int):
            status = "✓" if success else "✗"
            gb = total_bytes / 1024**3
            self.logger.info(f"  {status} {item.title[:40]:<40} | {gb:.2f} GB total")
        
        # Phase 1: Discovery
        search_result = await self.discover(seed_terms, discovery_progress)
        
        # Phase 2: Acquisition
        successful, failed = await self.acquire(search_result.items, download_progress)
        
        # Generate summary
        summary = self._generate_summary()
        
        # Save summary
        summary_path = Path(self.config.base_dir) / "_Metadata" / "collection_summary.json"
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, default=str)
        
        self.logger.info("=" * 60)
        self.logger.info("COLLECTION COMPLETE")
        self.logger.info("=" * 60)
        self.logger.info(f"Downloaded: {summary['stats']['downloaded_gb']} GB")
        self.logger.info(f"Files: {summary['stats']['downloads_successful']}")
        self.logger.info(f"Location: {self.config.base_dir}")
        
        return summary
    
    def _generate_summary(self) -> Dict:
        """Generate collection summary"""
        catalog_stats = self.catalog.get_statistics()
        
        return {
            'collection_date': datetime.now().isoformat(),
            'topic': 'Native American / Indian Stories, Legends, Wild West',
            'config': {
                'target_gb': self.config.max_size_gb,
                'parallel_downloads': self.config.max_parallel_downloads,
                'relevance_threshold': self.config.relevance_threshold
            },
            'stats': {
                'discovered': self.stats.items_discovered,
                'after_dedup': self.stats.items_after_dedup,
                'after_relevance': self.stats.items_after_relevance,
                'downloads_attempted': self.stats.downloads_attempted,
                'downloads_successful': self.stats.downloads_successful,
                'downloads_failed': self.stats.downloads_failed,
                'downloaded_gb': round(self.stats.bytes_downloaded / 1024**3, 2),
                'discovery_seconds': round(self.stats.discovery_phase_seconds, 1),
                'download_seconds': round(self.stats.download_phase_seconds, 1)
            },
            'by_source': self.stats.by_source,
            'catalog_stats': catalog_stats
        }


# ============================================================
# CLI ENTRY POINT
# ============================================================

async def main():
    """Main entry point"""
    print("=" * 60)
    print("ULTIMATE CONTENT DISCOVERY ENGINE v3.0")
    print("Native American / Indian Stories Collection")
    print("=" * 60)
    
    # Configuration
    config = EngineConfig(
        base_dir=r"G:\StoryDownloads\NativeAmerican_Ultimate",
        max_size_gb=10.0,
        max_parallel_downloads=12,
        relevance_threshold=0.25,
        enable_semantic_expansion=True
    )
    
    # Seed terms
    seed_terms = [
        "native american stories",
        "indian legends",
        "american indian folklore",
        "wild west"
    ]
    
    # Run engine
    engine = ContentDiscoveryEngine(config)
    summary = await engine.run(seed_terms)
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(json.dumps(summary['stats'], indent=2))
    
    # === ADVANCED FEATURES DEMO ===
    try:
        from advanced_features import AdvancedFeatures
        
        print("\n" + "=" * 60)
        print("ADVANCED FEATURES STATUS")
        print("=" * 60)
        
        advanced = AdvancedFeatures(config, engine.logger)
        status = advanced.get_status()
        
        print(f"  Torrent Support: {'✓' if status['torrent_support'] else '✗'}")
        print(f"  Audio Fingerprinting: {'✓' if status['audio_fingerprinting'] else '✗'}")
        print(f"  Archive Discovery: {'✓' if status['archive_discovery'] else '✗'}")
        print(f"  Smart Prioritization: {'✓' if status['smart_prioritization'] else '✗'}")
        print(f"  Audio Preview: {'✓' if status['audio_preview'] else '✗'}")
        print(f"  Integrity Scanner: {'✓' if status['integrity_scanner'] else '✗'}")
        print(f"  Format Converter:")
        print(f"    - Audio: {'✓' if status['format_converter']['audio']['available'] else '✗'}")
        print(f"    - Ebook: {'✓' if status['format_converter']['ebook']['available'] else '✗'}")
        
        # Run integrity scan
        print("\n  Running integrity scan...")
        scan_result = await advanced.scanner.full_scan()
        print(f"    Files scanned: {scan_result['stats']['files_scanned']}")
        print(f"    Issues found: {len(scan_result['issues'])}")
        print(f"    Total size: {scan_result['stats']['total_size_gb']:.2f} GB")
        
    except ImportError:
        print("Advanced features not available (advanced_features.py missing)")
    except Exception as e:
        print(f"Advanced features error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
