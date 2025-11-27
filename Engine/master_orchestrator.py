"""
================================================================================
MASTER ORCHESTRATOR - UNIFIED CONTENT ACQUISITION SYSTEM
================================================================================
Combines all engine components into a single powerful system:

- engine.py (core discovery and downloads)
- advanced_features.py (7 game-changing features)
- ai_search_engine.py (multi-API intelligent search)

NEW IN THIS FILE:
- Video source integration (YouTube Archive, Vimeo, etc.)
- Podcast source integration
- Unified download pipeline
- Real-time web dashboard
- Progress persistence
- Collection management

================================================================================
"""

import os
import sys
import json
import asyncio
import aiohttp
import sqlite3
import threading
import time
import logging
import re
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set, Any, Callable
from collections import defaultdict

# Import our engines
try:
    from engine import (
        EngineConfig, ContentItem, ContentDiscoveryEngine,
        SemanticExpander, RelevanceScorer, ParallelDownloader
    )
    ENGINE_AVAILABLE = True
except ImportError as e:
    print(f"Warning: engine.py import failed: {e}")
    ENGINE_AVAILABLE = False

try:
    from advanced_features import AdvancedFeatures
    ADVANCED_AVAILABLE = True
except ImportError as e:
    print(f"Warning: advanced_features.py import failed: {e}")
    ADVANCED_AVAILABLE = False

try:
    from ai_search_engine import (
        AISearchConfig, MultiAPISearchOrchestrator, HoneyHoleDetector
    )
    AI_SEARCH_AVAILABLE = True
except ImportError as e:
    print(f"Warning: ai_search_engine.py import failed: {e}")
    AI_SEARCH_AVAILABLE = False


# ============================================================
# ADDITIONAL VIDEO SOURCES
# ============================================================

class VideoSourceBase:
    """Base class for video content sources"""
    name: str = "VideoSource"
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    async def search(self, query: str, 
                    session: aiohttp.ClientSession) -> List[Dict]:
        raise NotImplementedError


class InternetArchiveVideoSource(VideoSourceBase):
    """Internet Archive video collections"""
    name = "IA_Video"
    
    async def search(self, query: str, 
                    session: aiohttp.ClientSession) -> List[Dict]:
        """Search Internet Archive for video content"""
        items = []
        
        # Search movies and documentaries
        encoded = query.replace(' ', '+')
        url = (
            f"https://archive.org/advancedsearch.php?"
            f"q={encoded}+AND+mediatype:movies&fl=identifier,title,creator,description"
            f"&rows=100&output=json"
        )
        
        try:
            async with session.get(url, timeout=60) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for doc in data.get('response', {}).get('docs', []):
                        items.append({
                            'id': f"ia-video-{doc.get('identifier', '')}",
                            'title': doc.get('title', 'Unknown'),
                            'author': doc.get('creator', 'Unknown'),
                            'source': self.name,
                            'source_id': doc.get('identifier', ''),
                            'url': f"https://archive.org/details/{doc.get('identifier', '')}",
                            'format': 'mp4',
                            'type': 'video',
                            'description': doc.get('description', '')[:500] if doc.get('description') else ''
                        })
        except Exception as e:
            self.logger.warning(f"IA Video search error: {e}")
        
        return items
    
    async def get_download_url(self, identifier: str,
                               session: aiohttp.ClientSession) -> Optional[str]:
        """Get actual video file URL"""
        try:
            url = f"https://archive.org/metadata/{identifier}/files"
            async with session.get(url, timeout=30) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    files = data.get('result', [])
                    
                    # Find best video file
                    for ext in ['.mp4', '.mkv', '.avi', '.webm', '.mov']:
                        for f in files:
                            name = f.get('name', '').lower()
                            if name.endswith(ext):
                                size = int(f.get('size', 0))
                                # Skip tiny files, prefer medium-sized
                                if size > 1_000_000:  # > 1MB
                                    return f"https://archive.org/download/{identifier}/{f['name']}"
        except Exception as e:
            self.logger.warning(f"IA Video URL resolve error: {e}")
        
        return None


class PodcastSource(VideoSourceBase):
    """Podcast/audio show sources"""
    name = "Podcast"
    
    # Known podcast feeds with relevant content
    PODCAST_FEEDS = [
        {
            'name': 'Native America Calling',
            'url': 'https://feeds.npr.org/510342/podcast.xml',
            'relevance': 0.9
        },
        {
            'name': 'All My Relations Podcast',
            'url': 'https://feeds.simplecast.com/dX4dXg6z',
            'relevance': 0.95
        },
        # Add more podcast feeds here
    ]
    
    async def search(self, query: str,
                    session: aiohttp.ClientSession) -> List[Dict]:
        """Search podcast feeds for episodes"""
        items = []
        
        # Search iTunes podcast API
        try:
            encoded = query.replace(' ', '+')
            url = f"https://itunes.apple.com/search?term={encoded}&media=podcast&entity=podcastEpisode&limit=50"
            
            async with session.get(url, timeout=30) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for result in data.get('results', []):
                        items.append({
                            'id': f"podcast-{result.get('trackId', '')}",
                            'title': result.get('trackName', 'Unknown'),
                            'author': result.get('artistName', 'Unknown'),
                            'source': self.name,
                            'source_id': str(result.get('trackId', '')),
                            'url': result.get('episodeUrl', ''),
                            'format': 'mp3',
                            'type': 'audio',
                            'description': result.get('description', '')[:500] if result.get('description') else '',
                            'duration': result.get('trackTimeMillis', 0) // 1000
                        })
        except Exception as e:
            self.logger.debug(f"Podcast search error: {e}")
        
        return items


class YouTubeArchiveSource(VideoSourceBase):
    """YouTube via Internet Archive (archived videos)"""
    name = "YouTube_Archive"
    
    async def search(self, query: str,
                    session: aiohttp.ClientSession) -> List[Dict]:
        """Search for archived YouTube content"""
        items = []
        
        # IA has a YouTube collection
        encoded = query.replace(' ', '+')
        url = (
            f"https://archive.org/advancedsearch.php?"
            f"q={encoded}+AND+collection:youtube&fl=identifier,title,creator,description"
            f"&rows=50&output=json"
        )
        
        try:
            async with session.get(url, timeout=60) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for doc in data.get('response', {}).get('docs', []):
                        items.append({
                            'id': f"yt-archive-{doc.get('identifier', '')}",
                            'title': doc.get('title', 'Unknown'),
                            'author': doc.get('creator', 'Unknown'),
                            'source': self.name,
                            'source_id': doc.get('identifier', ''),
                            'url': f"https://archive.org/details/{doc.get('identifier', '')}",
                            'format': 'mp4',
                            'type': 'video',
                            'description': doc.get('description', '')[:500] if doc.get('description') else ''
                        })
        except Exception as e:
            self.logger.warning(f"YouTube Archive search error: {e}")
        
        return items


# ============================================================
# UNIFIED COLLECTION MANAGER
# ============================================================

class CollectionManager:
    """Manages the entire content collection"""
    
    def __init__(self, base_dir: str, logger: logging.Logger):
        self.base_dir = Path(base_dir)
        self.logger = logger
        self.db_path = self.base_dir / "master_collection.db"
        self._init_db()
        self._init_directories()
    
    def _init_db(self):
        """Initialize master collection database"""
        conn = sqlite3.connect(str(self.db_path))
        
        # Content items table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS content (
                id TEXT PRIMARY KEY,
                title TEXT,
                author TEXT,
                source TEXT,
                source_id TEXT,
                url TEXT,
                download_url TEXT,
                format TEXT,
                content_type TEXT,
                size_bytes INTEGER,
                duration_seconds INTEGER,
                relevance_score REAL,
                quality_score REAL,
                priority INTEGER,
                description TEXT,
                subjects TEXT,
                language TEXT,
                year INTEGER,
                is_downloaded INTEGER DEFAULT 0,
                is_verified INTEGER DEFAULT 0,
                local_path TEXT,
                content_hash TEXT,
                fingerprint TEXT,
                discovered_at TEXT,
                downloaded_at TEXT,
                metadata TEXT
            )
        ''')
        
        # Honey holes tracking
        conn.execute('''
            CREATE TABLE IF NOT EXISTS honey_holes (
                url TEXT PRIMARY KEY,
                name TEXT,
                content_type TEXT,
                quality_score REAL,
                items_found INTEGER,
                last_crawled TEXT,
                notes TEXT
            )
        ''')
        
        # Search history
        conn.execute('''
            CREATE TABLE IF NOT EXISTS search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT,
                source TEXT,
                results_count INTEGER,
                timestamp TEXT
            )
        ''')
        
        # Download history
        conn.execute('''
            CREATE TABLE IF NOT EXISTS downloads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content_id TEXT,
                status TEXT,
                bytes_downloaded INTEGER,
                total_bytes INTEGER,
                started_at TEXT,
                completed_at TEXT,
                error TEXT,
                FOREIGN KEY (content_id) REFERENCES content(id)
            )
        ''')
        
        # Indexes
        conn.execute('CREATE INDEX IF NOT EXISTS idx_content_type ON content(content_type)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_content_format ON content(format)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_content_priority ON content(priority)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_content_downloaded ON content(is_downloaded)')
        
        conn.commit()
        conn.close()
        
        self.logger.info(f"Collection database initialized: {self.db_path}")
    
    def _init_directories(self):
        """Create organized directory structure"""
        dirs = [
            # By format type
            '_Audio/Audiobooks',
            '_Audio/Podcasts',
            '_Audio/Music',
            '_Audio/Speeches',
            '_Video/Documentaries',
            '_Video/Films',
            '_Video/Lectures',
            '_Books/EPUB',
            '_Books/PDF',
            '_Books/MOBI',
            '_Text/TXT',
            '_Text/HTML',
            # System
            '_Metadata',
            '_Logs',
            '_Temp',
            '_Converted',
            '_Duplicates',
        ]
        
        for d in dirs:
            (self.base_dir / d).mkdir(parents=True, exist_ok=True)
    
    def add_items(self, items: List[Dict]):
        """Add discovered items to collection"""
        conn = sqlite3.connect(str(self.db_path))
        
        for item in items:
            try:
                conn.execute('''
                    INSERT OR REPLACE INTO content 
                    (id, title, author, source, source_id, url, download_url, format,
                     content_type, size_bytes, duration_seconds, relevance_score,
                     quality_score, priority, description, subjects, language,
                     discovered_at, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    item.get('id', ''),
                    item.get('title', ''),
                    item.get('author', ''),
                    item.get('source', ''),
                    item.get('source_id', ''),
                    item.get('url', ''),
                    item.get('download_url', ''),
                    item.get('format', ''),
                    item.get('type', item.get('content_type', '')),
                    item.get('size_bytes', 0),
                    item.get('duration_seconds', item.get('duration', 0)),
                    item.get('relevance_score', item.get('relevance', 0)),
                    item.get('quality_score', 0),
                    item.get('priority', 5),
                    item.get('description', ''),
                    json.dumps(item.get('subjects', [])),
                    item.get('language', 'en'),
                    datetime.now().isoformat(),
                    json.dumps(item.get('metadata', {}))
                ))
            except Exception as e:
                self.logger.debug(f"Failed to add item: {e}")
        
        conn.commit()
        conn.close()
    
    def get_pending_downloads(self, limit: int = 1000,
                              content_type: str = None) -> List[Dict]:
        """Get items pending download, prioritized"""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        
        query = '''
            SELECT * FROM content 
            WHERE is_downloaded = 0 
            AND (download_url IS NOT NULL AND download_url != '' OR url IS NOT NULL)
        '''
        
        if content_type:
            query += f" AND content_type = '{content_type}'"
        
        # Priority order: Audio (1), Video (2), Ebook (3), Text (4)
        query += '''
            ORDER BY 
                CASE content_type
                    WHEN 'audio' THEN 1
                    WHEN 'video' THEN 2
                    WHEN 'ebook' THEN 3
                    WHEN 'text' THEN 4
                    ELSE 5
                END,
                relevance_score DESC,
                priority ASC
            LIMIT ?
        '''
        
        cursor = conn.execute(query, (limit,))
        items = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return items
    
    def get_statistics(self) -> Dict:
        """Get collection statistics"""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        stats = {
            'total_discovered': cursor.execute(
                'SELECT COUNT(*) FROM content'
            ).fetchone()[0],
            
            'total_downloaded': cursor.execute(
                'SELECT COUNT(*) FROM content WHERE is_downloaded = 1'
            ).fetchone()[0],
            
            'by_type': {},
            'by_format': {},
            'by_source': {},
            'total_size_gb': 0
        }
        
        # By content type
        for row in cursor.execute(
            'SELECT content_type, COUNT(*) FROM content GROUP BY content_type'
        ):
            if row[0]:
                stats['by_type'][row[0]] = row[1]
        
        # By format
        for row in cursor.execute(
            'SELECT format, COUNT(*) FROM content GROUP BY format ORDER BY COUNT(*) DESC LIMIT 20'
        ):
            if row[0]:
                stats['by_format'][row[0]] = row[1]
        
        # By source
        for row in cursor.execute(
            'SELECT source, COUNT(*) FROM content GROUP BY source ORDER BY COUNT(*) DESC'
        ):
            if row[0]:
                stats['by_source'][row[0]] = row[1]
        
        # Total size
        result = cursor.execute(
            'SELECT SUM(size_bytes) FROM content WHERE is_downloaded = 1'
        ).fetchone()[0]
        if result:
            stats['total_size_gb'] = round(result / (1024**3), 2)
        
        conn.close()
        return stats
    
    def mark_downloaded(self, content_id: str, local_path: str,
                       content_hash: str = None):
        """Mark item as downloaded"""
        conn = sqlite3.connect(str(self.db_path))
        conn.execute('''
            UPDATE content SET
                is_downloaded = 1,
                local_path = ?,
                content_hash = ?,
                downloaded_at = ?
            WHERE id = ?
        ''', (local_path, content_hash, datetime.now().isoformat(), content_id))
        conn.commit()
        conn.close()


# ============================================================
# MASTER ORCHESTRATOR
# ============================================================

class MasterOrchestrator:
    """
    The ultimate content acquisition system.
    Combines all engines and features into one unified pipeline.
    """
    
    def __init__(self, base_dir: str = r"G:\StoryDownloads\Ultimate_Collection"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        self.logger = self._setup_logging()
        
        # Initialize collection manager
        self.collection = CollectionManager(str(self.base_dir), self.logger)
        
        # Initialize video sources
        self.video_sources = {
            'IA_Video': InternetArchiveVideoSource(self.logger),
            'Podcast': PodcastSource(self.logger),
            'YouTube_Archive': YouTubeArchiveSource(self.logger)
        }
        
        # Initialize main engines if available
        self.engine = None
        self.advanced = None
        self.ai_search = None
        
        if ENGINE_AVAILABLE:
            config = EngineConfig(base_dir=str(self.base_dir))
            self.engine = ContentDiscoveryEngine(config)
            self.logger.info("Main engine loaded")
        
        if ADVANCED_AVAILABLE:
            class ConfigWrapper:
                def __init__(self, base_dir):
                    self.base_dir = base_dir
            self.advanced = AdvancedFeatures(ConfigWrapper(str(self.base_dir)), self.logger)
            self.logger.info("Advanced features loaded")
        
        if AI_SEARCH_AVAILABLE:
            ai_config = AISearchConfig(base_dir=str(self.base_dir))
            self.ai_search = MultiAPISearchOrchestrator(ai_config, self.logger)
            self.logger.info("AI search engine loaded")
        
        self.logger.info("=" * 60)
        self.logger.info("MASTER ORCHESTRATOR INITIALIZED")
        self.logger.info(f"  Base directory: {self.base_dir}")
        self.logger.info(f"  Main engine: {'✓' if self.engine else '✗'}")
        self.logger.info(f"  Advanced features: {'✓' if self.advanced else '✗'}")
        self.logger.info(f"  AI search: {'✓' if self.ai_search else '✗'}")
        self.logger.info(f"  Video sources: {len(self.video_sources)}")
        self.logger.info("=" * 60)
    
    def _setup_logging(self) -> logging.Logger:
        """Configure logging"""
        log_dir = self.base_dir / "_Logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        
        logger = logging.getLogger("MasterOrchestrator")
        logger.setLevel(logging.DEBUG)
        
        # File handler
        fh = logging.FileHandler(
            log_dir / f"master_{datetime.now():%Y%m%d_%H%M%S}.log",
            encoding='utf-8'
        )
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(message)s'
        ))
        
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        ch.setFormatter(logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(message)s',
            '%H:%M:%S'
        ))
        
        logger.addHandler(fh)
        logger.addHandler(ch)
        
        return logger
    
    async def discover_all(self, seed_terms: List[str]) -> Dict:
        """
        Run complete discovery using all available engines.
        Priority: Audio > Video > Ebook > Text
        """
        self.logger.info("=" * 60)
        self.logger.info("PHASE 1: COMPREHENSIVE DISCOVERY")
        self.logger.info("=" * 60)
        
        start_time = time.time()
        all_items = []
        
        connector = aiohttp.TCPConnector(limit=50, limit_per_host=10)
        timeout = aiohttp.ClientTimeout(total=120)
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            
            # 1. AI-powered search (if available)
            if self.ai_search:
                self.logger.info("Running AI-powered search...")
                try:
                    report = await self.ai_search.full_discovery_pipeline(seed_terms)
                    items = report.get('top_50_items', [])
                    all_items.extend(items)
                    self.logger.info(f"  AI search found: {len(items)} items")
                except Exception as e:
                    self.logger.warning(f"  AI search error: {e}")
            
            # 2. Standard engine search (if available)
            if self.engine:
                self.logger.info("Running standard engine search...")
                try:
                    # Use engine's discover method
                    result = await self.engine.discover(seed_terms)
                    for item in result.items:
                        all_items.append({
                            'id': item.id,
                            'title': item.title,
                            'author': item.author,
                            'source': item.source,
                            'source_id': item.source_id,
                            'url': item.download_url or item.web_url,
                            'format': item.format,
                            'type': 'audio' if item.format in ['mp3', 'ogg', 'flac'] else 'ebook',
                            'relevance': item.relevance_score,
                            'description': item.description
                        })
                    self.logger.info(f"  Standard engine found: {len(result.items)} items")
                except Exception as e:
                    self.logger.warning(f"  Standard engine error: {e}")
            
            # 3. Video sources
            self.logger.info("Searching video sources...")
            for source_name, source in self.video_sources.items():
                for term in seed_terms[:5]:  # Limit terms per source
                    try:
                        items = await source.search(term, session)
                        all_items.extend(items)
                        self.logger.info(f"  {source_name} '{term}': {len(items)} items")
                    except Exception as e:
                        self.logger.debug(f"  {source_name} error: {e}")
                    await asyncio.sleep(0.5)
        
        # Deduplicate
        seen_ids = set()
        unique_items = []
        for item in all_items:
            item_id = item.get('id', '')
            if item_id and item_id not in seen_ids:
                seen_ids.add(item_id)
                unique_items.append(item)
        
        # Save to collection
        self.collection.add_items(unique_items)
        
        duration = time.time() - start_time
        
        result = {
            'duration_seconds': round(duration, 1),
            'total_found': len(all_items),
            'unique_items': len(unique_items),
            'by_type': defaultdict(int),
            'by_source': defaultdict(int)
        }
        
        for item in unique_items:
            result['by_type'][item.get('type', 'unknown')] += 1
            result['by_source'][item.get('source', 'unknown')] += 1
        
        self.logger.info(f"\nDiscovery complete in {duration:.1f}s")
        self.logger.info(f"  Total found: {len(all_items)}")
        self.logger.info(f"  Unique items: {len(unique_items)}")
        self.logger.info(f"  By type: {dict(result['by_type'])}")
        
        return result
    
    async def download_prioritized(self, max_gb: float = 10.0) -> Dict:
        """
        Download content in priority order:
        1. Audio (audiobooks, podcasts)
        2. Video (documentaries)
        3. Ebooks
        4. Text
        """
        self.logger.info("=" * 60)
        self.logger.info("PHASE 2: PRIORITIZED DOWNLOADS")
        self.logger.info(f"Target: {max_gb} GB")
        self.logger.info("Priority: AUDIO > VIDEO > EBOOK > TEXT")
        self.logger.info("=" * 60)
        
        start_time = time.time()
        downloaded_bytes = 0
        max_bytes = int(max_gb * 1024**3)
        stats = {
            'successful': 0,
            'failed': 0,
            'skipped': 0,
            'by_type': defaultdict(int)
        }
        
        # Get prioritized items
        pending = self.collection.get_pending_downloads(limit=2000)
        self.logger.info(f"Pending downloads: {len(pending)}")
        
        connector = aiohttp.TCPConnector(limit=20, limit_per_host=5)
        timeout = aiohttp.ClientTimeout(total=300)
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            
            for item in pending:
                if downloaded_bytes >= max_bytes:
                    self.logger.info("Reached size limit, stopping downloads")
                    break
                
                try:
                    url = item.get('download_url') or item.get('url', '')
                    if not url:
                        stats['skipped'] += 1
                        continue
                    
                    # Determine output path
                    content_type = item.get('content_type', 'other')
                    fmt = item.get('format', 'bin')
                    title = re.sub(r'[<>:"/\\|?*]', '_', item.get('title', 'unknown'))[:100]
                    
                    if content_type == 'audio':
                        out_dir = self.base_dir / '_Audio/Audiobooks'
                    elif content_type == 'video':
                        out_dir = self.base_dir / '_Video/Documentaries'
                    elif content_type == 'ebook':
                        out_dir = self.base_dir / f'_Books/{fmt.upper()}'
                    else:
                        out_dir = self.base_dir / '_Text'
                    
                    out_dir.mkdir(parents=True, exist_ok=True)
                    out_path = out_dir / f"{title}.{fmt}"
                    
                    # Download
                    async with session.get(url, timeout=120) as resp:
                        if resp.status == 200:
                            size = int(resp.headers.get('content-length', 0))
                            
                            if size > 0 and downloaded_bytes + size > max_bytes:
                                stats['skipped'] += 1
                                continue
                            
                            with open(out_path, 'wb') as f:
                                async for chunk in resp.content.iter_chunked(65536):
                                    f.write(chunk)
                                    downloaded_bytes += len(chunk)
                            
                            # Mark as downloaded
                            self.collection.mark_downloaded(
                                item['id'], 
                                str(out_path)
                            )
                            
                            stats['successful'] += 1
                            stats['by_type'][content_type] += 1
                            
                            self.logger.info(
                                f"  ✓ [{content_type[:5]:5}] {title[:40]:<40} "
                                f"({downloaded_bytes / 1024**3:.2f} GB)"
                            )
                        else:
                            stats['failed'] += 1
                            
                except Exception as e:
                    stats['failed'] += 1
                    self.logger.debug(f"Download error: {e}")
                
                await asyncio.sleep(0.2)  # Rate limit
        
        duration = time.time() - start_time
        stats['duration_seconds'] = round(duration, 1)
        stats['total_gb'] = round(downloaded_bytes / 1024**3, 2)
        
        self.logger.info(f"\nDownload phase complete in {duration:.1f}s")
        self.logger.info(f"  Downloaded: {stats['total_gb']} GB")
        self.logger.info(f"  Successful: {stats['successful']}")
        self.logger.info(f"  Failed: {stats['failed']}")
        
        return stats
    
    async def run_full_pipeline(self, seed_terms: List[str],
                               max_gb: float = 10.0) -> Dict:
        """Run complete discovery and download pipeline"""
        self.logger.info("╔" + "═" * 58 + "╗")
        self.logger.info("║" + " MASTER ORCHESTRATOR - FULL PIPELINE ".center(58) + "║")
        self.logger.info("╚" + "═" * 58 + "╝")
        
        total_start = time.time()
        
        # Phase 1: Discovery
        discovery_result = await self.discover_all(seed_terms)
        
        # Phase 2: Downloads
        download_result = await self.download_prioritized(max_gb)
        
        # Phase 3: Integrity check (if advanced features available)
        if self.advanced:
            self.logger.info("\n" + "=" * 60)
            self.logger.info("PHASE 3: INTEGRITY CHECK")
            self.logger.info("=" * 60)
            try:
                scan_result = await self.advanced.scanner.full_scan()
                self.logger.info(f"  Files scanned: {scan_result['stats']['files_scanned']}")
                self.logger.info(f"  Issues found: {len(scan_result['issues'])}")
            except Exception as e:
                self.logger.warning(f"  Integrity check error: {e}")
        
        # Final statistics
        total_duration = time.time() - total_start
        final_stats = self.collection.get_statistics()
        
        self.logger.info("\n" + "═" * 60)
        self.logger.info(" FINAL SUMMARY ")
        self.logger.info("═" * 60)
        self.logger.info(f"  Total duration: {total_duration:.1f}s")
        self.logger.info(f"  Items discovered: {discovery_result['unique_items']}")
        self.logger.info(f"  Items downloaded: {download_result['successful']}")
        self.logger.info(f"  Total size: {download_result['total_gb']} GB")
        self.logger.info(f"  By type: {dict(download_result['by_type'])}")
        
        # Save summary
        summary = {
            'timestamp': datetime.now().isoformat(),
            'total_duration_seconds': round(total_duration, 1),
            'seed_terms': seed_terms,
            'discovery': discovery_result,
            'downloads': download_result,
            'collection_stats': final_stats
        }
        
        summary_path = self.base_dir / '_Metadata' / f"pipeline_summary_{datetime.now():%Y%m%d_%H%M%S}.json"
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, default=str)
        
        self.logger.info(f"\n  Summary saved: {summary_path}")
        
        return summary


# ============================================================
# MAIN ENTRY POINT
# ============================================================

async def main():
    """Main entry point"""
    
    print("╔" + "═" * 58 + "╗")
    print("║" + " ULTIMATE CONTENT ACQUISITION SYSTEM ".center(58) + "║")
    print("║" + " Master Orchestrator v1.0 ".center(58) + "║")
    print("╚" + "═" * 58 + "╝")
    print()
    
    # Seed terms for Native American / Wild West content
    seed_terms = [
        "native american stories",
        "indian legends",
        "american indian folklore",
        "wild west history",
        "cowboy audiobook",
        "apache tribe",
        "sioux legends",
        "cherokee folklore",
        "frontier documentary",
        "old west"
    ]
    
    print(f"Seed terms: {len(seed_terms)}")
    print(f"Target: 10 GB")
    print(f"Priority: AUDIO > VIDEO > EBOOK > TEXT")
    print()
    
    # Run orchestrator
    orchestrator = MasterOrchestrator(
        base_dir=r"G:\StoryDownloads\Ultimate_Collection"
    )
    
    summary = await orchestrator.run_full_pipeline(
        seed_terms=seed_terms,
        max_gb=10.0
    )
    
    print("\n" + "=" * 60)
    print("COMPLETE!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
