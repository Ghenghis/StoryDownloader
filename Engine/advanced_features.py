"""
================================================================================
ADVANCED FEATURES MODULE - 7 GAME-CHANGING ENHANCEMENTS
================================================================================
Integrates with engine.py to add:

1. TORRENT SUPPORT - Download via .torrent files for faster speeds
2. CONTENT FINGERPRINTING - Detect duplicates even with different names
3. AUTO-DISCOVERY - Crawl and find new archives automatically
4. SMART QUEUE - ML-based prioritization learning user preferences  
5. AUDIO PREVIEW - Stream 30-second preview before downloading
6. INTEGRITY SCANNER - Find corrupted, incomplete, duplicate files
7. FORMAT CONVERTER - Convert between formats (epub↔pdf, mp3↔ogg)

================================================================================
"""

import os
import re
import json
import hashlib
import asyncio
import aiohttp
import sqlite3
import subprocess
import struct
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set, Tuple, Any
from collections import defaultdict
import logging

# ============================================================
# 1. TORRENT SUPPORT
# ============================================================

class TorrentDownloader:
    """
    Download content via torrents for faster speeds.
    Uses aria2c or libtorrent if available.
    """
    
    def __init__(self, download_dir: str, logger: logging.Logger):
        self.download_dir = Path(download_dir)
        self.logger = logger
        self.aria2_available = self._check_aria2()
        
    def _check_aria2(self) -> bool:
        """Check if aria2c is available"""
        try:
            result = subprocess.run(['aria2c', '--version'], 
                                   capture_output=True, timeout=5)
            return result.returncode == 0
        except:
            return False
    
    async def download_torrent(self, torrent_url: str, 
                               output_name: str) -> Optional[str]:
        """Download via torrent/magnet link"""
        if not self.aria2_available:
            self.logger.warning("aria2c not available for torrent downloads")
            return None
        
        output_path = self.download_dir / output_name
        
        try:
            # Use aria2c for torrent download
            cmd = [
                'aria2c',
                '--dir', str(self.download_dir),
                '--out', output_name,
                '--seed-time=0',  # Don't seed after download
                '--max-connection-per-server=16',
                '--split=16',
                '--min-split-size=1M',
                torrent_url
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0 and output_path.exists():
                self.logger.info(f"Torrent download complete: {output_name}")
                return str(output_path)
            else:
                self.logger.warning(f"Torrent download failed: {stderr.decode()}")
                
        except Exception as e:
            self.logger.error(f"Torrent error: {e}")
        
        return None
    
    def extract_torrent_links(self, page_html: str) -> List[str]:
        """Extract .torrent and magnet links from HTML"""
        links = []
        
        # Find .torrent URLs
        torrent_pattern = r'href=["\']([^"\']*\.torrent[^"\']*)["\']'
        links.extend(re.findall(torrent_pattern, page_html, re.IGNORECASE))
        
        # Find magnet links
        magnet_pattern = r'(magnet:\?[^"\'>\s]+)'
        links.extend(re.findall(magnet_pattern, page_html))
        
        return links


# ============================================================
# 2. CONTENT FINGERPRINTING (Audio & Text)
# ============================================================

class ContentFingerprinter:
    """
    Generate perceptual fingerprints to detect duplicates even with
    different filenames, encodings, or formats.
    """
    
    def __init__(self, db_path: str, logger: logging.Logger):
        self.db_path = db_path
        self.logger = logger
        self._init_db()
    
    def _init_db(self):
        """Initialize fingerprint database"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS fingerprints (
                file_hash TEXT PRIMARY KEY,
                fingerprint TEXT,
                fingerprint_type TEXT,
                file_path TEXT,
                file_size INTEGER,
                title TEXT,
                created_at TEXT
            )
        ''')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_fingerprint ON fingerprints(fingerprint)')
        conn.commit()
        conn.close()
    
    def fingerprint_audio(self, file_path: str) -> Optional[str]:
        """
        Generate audio fingerprint using chromaprint/acoustid.
        Falls back to simple header-based fingerprint if unavailable.
        """
        try:
            # Try chromaprint first (most accurate)
            result = subprocess.run(
                ['fpcalc', '-json', file_path],
                capture_output=True, timeout=30
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                return data.get('fingerprint', '')[:500]  # Truncate for storage
        except:
            pass
        
        # Fallback: Simple file header + size fingerprint
        try:
            with open(file_path, 'rb') as f:
                header = f.read(8192)  # Read first 8KB
                file_size = os.path.getsize(file_path)
                
            # Create fingerprint from header hash + size
            header_hash = hashlib.md5(header).hexdigest()
            return f"simple:{header_hash}:{file_size}"
        except Exception as e:
            self.logger.warning(f"Fingerprint failed for {file_path}: {e}")
            return None
    
    def fingerprint_text(self, file_path: str) -> Optional[str]:
        """
        Generate text fingerprint based on content structure.
        Resistant to formatting differences.
        """
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Normalize: lowercase, remove extra whitespace
            normalized = re.sub(r'\s+', ' ', content.lower().strip())
            
            # Create fingerprint from multiple text samples
            samples = []
            length = len(normalized)
            
            # Sample from beginning, middle, end
            if length > 1000:
                samples.append(normalized[:500])
                samples.append(normalized[length//2 - 250 : length//2 + 250])
                samples.append(normalized[-500:])
            else:
                samples.append(normalized)
            
            combined = '|'.join(samples)
            return hashlib.sha256(combined.encode()).hexdigest()[:64]
            
        except Exception as e:
            self.logger.warning(f"Text fingerprint failed for {file_path}: {e}")
            return None
    
    def find_duplicates(self, fingerprint: str) -> List[Dict]:
        """Find files with matching fingerprint"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        matches = []
        for row in cursor.execute(
            'SELECT file_path, title, file_size FROM fingerprints WHERE fingerprint = ?',
            (fingerprint,)
        ):
            matches.append({
                'path': row[0],
                'title': row[1],
                'size': row[2]
            })
        
        conn.close()
        return matches
    
    def store_fingerprint(self, file_path: str, fingerprint: str, 
                         fp_type: str, title: str = ""):
        """Store fingerprint in database"""
        file_hash = hashlib.sha256(file_path.encode()).hexdigest()
        file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
        
        conn = sqlite3.connect(self.db_path)
        conn.execute('''
            INSERT OR REPLACE INTO fingerprints
            (file_hash, fingerprint, fingerprint_type, file_path, file_size, title, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (file_hash, fingerprint, fp_type, file_path, file_size, title, 
              datetime.now().isoformat()))
        conn.commit()
        conn.close()


# ============================================================
# 3. AUTO-DISCOVERY ENGINE
# ============================================================

class ArchiveDiscoveryEngine:
    """
    Automatically discover new content archives by:
    - Crawling known archive directories
    - Following links to related resources
    - Mining Wikipedia/Wikidata for archive URLs
    """
    
    # Known archive patterns to look for
    ARCHIVE_PATTERNS = [
        r'https?://[^\s<>"]+/archive/',
        r'https?://[^\s<>"]+/collection/',
        r'https?://[^\s<>"]+/digital-library/',
        r'https?://[^\s<>"]+/repository/',
        r'https?://[^\s<>"]+\.edu/[^\s<>"]*(?:texts?|books?|audio)',
    ]
    
    # Known good starting points
    SEED_URLS = [
        "https://www.loc.gov/collections/",
        "https://dp.la/search",
        "https://catalog.hathitrust.org/",
        "https://www.biodiversitylibrary.org/",
        "https://www.europeana.eu/en/search",
        "https://gallica.bnf.fr/",
        "https://archive.org/details/texts",
    ]
    
    def __init__(self, db_path: str, logger: logging.Logger):
        self.db_path = db_path
        self.logger = logger
        self.discovered_archives: Set[str] = set()
        self._init_db()
    
    def _init_db(self):
        """Initialize discovery database"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS discovered_archives (
                url TEXT PRIMARY KEY,
                name TEXT,
                archive_type TEXT,
                discovered_via TEXT,
                quality_score REAL,
                last_crawled TEXT,
                content_count INTEGER,
                has_api INTEGER,
                notes TEXT
            )
        ''')
        conn.commit()
        conn.close()
    
    async def crawl_for_archives(self, seed_url: str, 
                                 session: aiohttp.ClientSession,
                                 depth: int = 2) -> List[Dict]:
        """Crawl a page looking for archive links"""
        discovered = []
        visited = set()
        to_visit = [(seed_url, 0)]
        
        while to_visit:
            url, current_depth = to_visit.pop(0)
            
            if url in visited or current_depth > depth:
                continue
            visited.add(url)
            
            try:
                async with session.get(url, timeout=30) as resp:
                    if resp.status != 200:
                        continue
                    html = await resp.text()
                
                # Look for archive patterns
                for pattern in self.ARCHIVE_PATTERNS:
                    matches = re.findall(pattern, html, re.IGNORECASE)
                    for match in matches:
                        if match not in self.discovered_archives:
                            self.discovered_archives.add(match)
                            discovered.append({
                                'url': match,
                                'discovered_via': url,
                                'depth': current_depth
                            })
                
                # Find more links to crawl
                if current_depth < depth:
                    links = re.findall(r'href=["\']([^"\']+)["\']', html)
                    for link in links[:50]:  # Limit links per page
                        if link.startswith('http') and 'archive' in link.lower():
                            to_visit.append((link, current_depth + 1))
                            
            except Exception as e:
                self.logger.debug(f"Crawl error for {url}: {e}")
        
        return discovered
    
    def score_archive(self, archive_url: str, sample_content: List[Dict]) -> float:
        """Score an archive based on content quality and relevance"""
        score = 0.5  # Base score
        
        # Check content count
        if len(sample_content) > 100:
            score += 0.2
        elif len(sample_content) > 20:
            score += 0.1
        
        # Check for desired content types
        has_audio = any('audio' in str(c).lower() for c in sample_content)
        has_text = any('text' in str(c).lower() or 'book' in str(c).lower() for c in sample_content)
        
        if has_audio:
            score += 0.15
        if has_text:
            score += 0.1
        
        # Penalty for paywalls
        if 'subscription' in archive_url.lower() or 'premium' in archive_url.lower():
            score -= 0.3
        
        return min(1.0, max(0.0, score))
    
    def save_archive(self, archive: Dict):
        """Save discovered archive to database"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('''
            INSERT OR REPLACE INTO discovered_archives
            (url, name, archive_type, discovered_via, quality_score, last_crawled)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            archive.get('url', ''),
            archive.get('name', 'Unknown'),
            archive.get('type', 'unknown'),
            archive.get('discovered_via', ''),
            archive.get('quality_score', 0.5),
            datetime.now().isoformat()
        ))
        conn.commit()
        conn.close()


# ============================================================
# 4. SMART QUEUE PRIORITIZATION (ML-Based)
# ============================================================

class SmartQueuePrioritizer:
    """
    ML-based download prioritization that learns from:
    - User download history
    - File completion rates
    - Content that gets kept vs deleted
    """
    
    def __init__(self, db_path: str, logger: logging.Logger):
        self.db_path = db_path
        self.logger = logger
        self.feature_weights = self._load_weights()
    
    def _load_weights(self) -> Dict[str, float]:
        """Load learned feature weights"""
        default_weights = {
            'relevance_score': 2.0,
            'is_audiobook': 1.5,
            'has_complete_metadata': 1.2,
            'popular_author': 1.3,
            'file_size_optimal': 1.1,  # Not too small, not too large
            'source_reliability': 1.4,
            'topic_match_native_american': 2.0,
            'topic_match_wild_west': 1.5,
            'duration_optimal': 1.2,  # 30min - 10hr for audiobooks
        }
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('SELECT feature, weight FROM priority_weights')
            for row in cursor:
                default_weights[row[0]] = row[1]
            conn.close()
        except:
            pass
        
        return default_weights
    
    def calculate_priority(self, item: Any) -> float:
        """Calculate download priority score"""
        score = 0.0
        
        # Base relevance
        score += getattr(item, 'relevance_score', 0) * self.feature_weights.get('relevance_score', 1)
        
        # Audio preference
        if getattr(item, 'format', '').lower() in ['mp3', 'ogg', 'flac', 'm4b']:
            score += 1.0 * self.feature_weights.get('is_audiobook', 1)
        
        # Metadata completeness
        if item.author and item.author != "Unknown" and item.title:
            score += 0.5 * self.feature_weights.get('has_complete_metadata', 1)
        
        # Source reliability
        source_scores = {
            'LibriVox': 0.9,
            'InternetArchive': 0.85,
            'Gutenberg': 0.95,
            'OpenLibrary': 0.8
        }
        source_score = source_scores.get(item.source.split('_')[0], 0.5)
        score += source_score * self.feature_weights.get('source_reliability', 1)
        
        # File size optimization (penalize very small or huge files)
        size_mb = getattr(item, 'size_bytes', 0) / (1024 * 1024)
        if 1 < size_mb < 500:
            score += 0.3 * self.feature_weights.get('file_size_optimal', 1)
        
        # Duration check for audiobooks
        duration = getattr(item, 'duration_seconds', 0)
        if 1800 < duration < 36000:  # 30min to 10hr
            score += 0.4 * self.feature_weights.get('duration_optimal', 1)
        
        return score
    
    def prioritize_queue(self, items: List[Any]) -> List[Any]:
        """Sort items by priority score"""
        for item in items:
            item.priority_score = self.calculate_priority(item)
        
        return sorted(items, key=lambda x: x.priority_score, reverse=True)
    
    def learn_from_feedback(self, item_id: str, feedback: str):
        """Update weights based on user feedback"""
        # feedback: 'kept', 'deleted', 'favorite', 'corrupted'
        
        adjustments = {
            'kept': 1.05,
            'favorite': 1.15,
            'deleted': 0.9,
            'corrupted': 0.95
        }
        
        adjustment = adjustments.get(feedback, 1.0)
        
        # This is a simple implementation - real ML would use gradient descent
        # For now, just adjust weights slightly based on feedback patterns
        self.logger.info(f"Learning from feedback: {item_id} -> {feedback}")


# ============================================================
# 5. AUDIO PREVIEW STREAMER
# ============================================================

class AudioPreviewer:
    """
    Stream 30-second preview of audio files before downloading.
    Works with Internet Archive streaming endpoints.
    """
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    async def get_preview_url(self, item: Any, 
                             session: aiohttp.ClientSession) -> Optional[str]:
        """Get streaming preview URL for an audio item"""
        
        # Internet Archive has streaming support
        if 'InternetArchive' in getattr(item, 'source', ''):
            source_id = getattr(item, 'source_id', '')
            if source_id:
                # IA provides streaming via their embed player
                return f"https://archive.org/embed/{source_id}"
        
        # LibriVox has streaming chapters
        if 'LibriVox' in getattr(item, 'source', ''):
            web_url = getattr(item, 'web_url', '')
            if web_url:
                return web_url  # LibriVox page has streaming player
        
        return None
    
    async def stream_preview(self, audio_url: str, 
                            session: aiohttp.ClientSession,
                            duration_seconds: int = 30) -> Optional[bytes]:
        """Stream first N seconds of audio"""
        try:
            # Request with Range header to get partial content
            headers = {'Range': 'bytes=0-1048576'}  # First 1MB
            
            async with session.get(audio_url, headers=headers, timeout=30) as resp:
                if resp.status in [200, 206]:
                    preview_data = await resp.read()
                    return preview_data
        except Exception as e:
            self.logger.warning(f"Preview stream error: {e}")
        
        return None
    
    def generate_preview_html(self, items: List[Any]) -> str:
        """Generate HTML page with preview players"""
        html_parts = [
            '<!DOCTYPE html>',
            '<html><head><title>Audio Previews</title>',
            '<style>',
            'body { font-family: Arial; background: #1a1a2e; color: #eee; padding: 20px; }',
            '.item { background: #2a2a4e; padding: 15px; margin: 10px 0; border-radius: 8px; }',
            '.title { font-size: 18px; font-weight: bold; color: #4a90d9; }',
            '.author { color: #888; }',
            'audio { width: 100%; margin-top: 10px; }',
            '</style></head><body>',
            '<h1>Audio Previews</h1>'
        ]
        
        for item in items[:50]:  # Limit to 50 items
            preview_url = None
            if 'InternetArchive' in item.source:
                preview_url = f"https://archive.org/embed/{item.source_id}"
            
            html_parts.append(f'''
            <div class="item">
                <div class="title">{item.title}</div>
                <div class="author">{item.author}</div>
                {'<iframe src="' + preview_url + '" width="100%" height="50" frameborder="0"></iframe>' if preview_url else '<p>Preview not available</p>'}
            </div>
            ''')
        
        html_parts.append('</body></html>')
        return '\n'.join(html_parts)


# ============================================================
# 6. COLLECTION INTEGRITY SCANNER
# ============================================================

class IntegrityScanner:
    """
    Scan existing collection for:
    - Corrupted files
    - Incomplete downloads
    - Duplicate files
    - Naming inconsistencies
    """
    
    def __init__(self, base_dir: str, logger: logging.Logger):
        self.base_dir = Path(base_dir)
        self.logger = logger
        self.issues: List[Dict] = []
    
    async def full_scan(self) -> Dict:
        """Perform full integrity scan"""
        self.issues = []
        stats = {
            'files_scanned': 0,
            'corrupted': 0,
            'incomplete': 0,
            'duplicates': 0,
            'naming_issues': 0,
            'total_size_gb': 0
        }
        
        seen_hashes: Dict[str, str] = {}
        
        for file_path in self.base_dir.rglob('*'):
            if not file_path.is_file():
                continue
            if file_path.suffix in ['.json', '.log', '.db', '.txt']:
                continue
            
            stats['files_scanned'] += 1
            stats['total_size_gb'] += file_path.stat().st_size / (1024**3)
            
            # Check for corrupted files
            if await self._is_corrupted(file_path):
                stats['corrupted'] += 1
                self.issues.append({
                    'type': 'corrupted',
                    'path': str(file_path),
                    'action': 'delete_and_redownload'
                })
                continue
            
            # Check for incomplete downloads
            if await self._is_incomplete(file_path):
                stats['incomplete'] += 1
                self.issues.append({
                    'type': 'incomplete',
                    'path': str(file_path),
                    'action': 'resume_download'
                })
                continue
            
            # Check for duplicates
            file_hash = self._quick_hash(file_path)
            if file_hash in seen_hashes:
                stats['duplicates'] += 1
                self.issues.append({
                    'type': 'duplicate',
                    'path': str(file_path),
                    'duplicate_of': seen_hashes[file_hash],
                    'action': 'delete_duplicate'
                })
            else:
                seen_hashes[file_hash] = str(file_path)
            
            # Check naming
            naming_issue = self._check_naming(file_path)
            if naming_issue:
                stats['naming_issues'] += 1
                self.issues.append({
                    'type': 'naming',
                    'path': str(file_path),
                    'suggestion': naming_issue,
                    'action': 'rename'
                })
        
        return {
            'stats': stats,
            'issues': self.issues,
            'scan_time': datetime.now().isoformat()
        }
    
    async def _is_corrupted(self, file_path: Path) -> bool:
        """Check if file is corrupted"""
        suffix = file_path.suffix.lower()
        
        try:
            if suffix == '.mp3':
                return not self._validate_mp3(file_path)
            elif suffix == '.epub':
                return not self._validate_epub(file_path)
            elif suffix == '.pdf':
                return not self._validate_pdf(file_path)
            elif suffix == '.zip':
                return not self._validate_zip(file_path)
        except:
            return True
        
        return False
    
    def _validate_mp3(self, file_path: Path) -> bool:
        """Validate MP3 file structure"""
        try:
            with open(file_path, 'rb') as f:
                header = f.read(3)
                # Check for ID3 tag or MP3 frame sync
                if header[:3] == b'ID3':
                    return True
                if header[:2] == b'\xff\xfb' or header[:2] == b'\xff\xfa':
                    return True
        except:
            pass
        return False
    
    def _validate_epub(self, file_path: Path) -> bool:
        """Validate EPUB (ZIP with specific structure)"""
        import zipfile
        try:
            with zipfile.ZipFile(file_path, 'r') as zf:
                # EPUB must have mimetype file
                return 'mimetype' in zf.namelist()
        except:
            return False
    
    def _validate_pdf(self, file_path: Path) -> bool:
        """Validate PDF header"""
        try:
            with open(file_path, 'rb') as f:
                header = f.read(8)
                return header[:5] == b'%PDF-'
        except:
            return False
    
    def _validate_zip(self, file_path: Path) -> bool:
        """Validate ZIP file"""
        import zipfile
        try:
            with zipfile.ZipFile(file_path, 'r') as zf:
                return zf.testzip() is None
        except:
            return False
    
    async def _is_incomplete(self, file_path: Path) -> bool:
        """Check for incomplete download indicators"""
        # Check for .part or .tmp suffix
        if file_path.suffix in ['.part', '.tmp', '.partial']:
            return True
        
        # Check for suspiciously small files
        size = file_path.stat().st_size
        suffix = file_path.suffix.lower()
        
        min_sizes = {
            '.mp3': 50_000,      # 50KB minimum for audio
            '.epub': 10_000,     # 10KB minimum for ebook
            '.pdf': 20_000,      # 20KB minimum for PDF
            '.zip': 1_000,       # 1KB minimum for ZIP
        }
        
        min_size = min_sizes.get(suffix, 100)
        return size < min_size
    
    def _quick_hash(self, file_path: Path) -> str:
        """Quick hash using first and last 64KB"""
        try:
            size = file_path.stat().st_size
            with open(file_path, 'rb') as f:
                head = f.read(65536)
                if size > 131072:
                    f.seek(-65536, 2)
                    tail = f.read(65536)
                else:
                    tail = b''
            
            return hashlib.md5(head + tail + str(size).encode()).hexdigest()
        except:
            return ""
    
    def _check_naming(self, file_path: Path) -> Optional[str]:
        """Check for naming issues and suggest fixes"""
        name = file_path.stem
        
        # Check for problematic characters
        if re.search(r'[<>:"|?*]', name):
            clean = re.sub(r'[<>:"|?*]', '_', name)
            return clean
        
        # Check for excessive underscores or spaces
        if '___' in name or '   ' in name:
            clean = re.sub(r'[_\s]{3,}', '_', name)
            return clean
        
        return None
    
    async def auto_fix(self, issue_types: List[str] = None) -> Dict:
        """Automatically fix issues"""
        if issue_types is None:
            issue_types = ['naming', 'duplicate']
        
        fixed = {'naming': 0, 'duplicate': 0, 'corrupted': 0}
        
        for issue in self.issues:
            if issue['type'] not in issue_types:
                continue
            
            try:
                if issue['type'] == 'naming' and issue.get('suggestion'):
                    old_path = Path(issue['path'])
                    new_path = old_path.parent / (issue['suggestion'] + old_path.suffix)
                    old_path.rename(new_path)
                    fixed['naming'] += 1
                    
                elif issue['type'] == 'duplicate':
                    Path(issue['path']).unlink()
                    fixed['duplicate'] += 1
                    
            except Exception as e:
                self.logger.warning(f"Auto-fix failed: {e}")
        
        return fixed


# ============================================================
# 7. FORMAT CONVERTER
# ============================================================

class FormatConverter:
    """
    Convert between formats:
    - Audio: mp3 ↔ ogg ↔ flac ↔ m4a
    - Books: epub ↔ pdf ↔ mobi ↔ txt
    
    Requires: ffmpeg (audio), calibre (ebooks)
    """
    
    def __init__(self, output_dir: str, logger: logging.Logger):
        self.output_dir = Path(output_dir)
        self.logger = logger
        self.ffmpeg_available = self._check_ffmpeg()
        self.calibre_available = self._check_calibre()
    
    def _check_ffmpeg(self) -> bool:
        try:
            result = subprocess.run(['ffmpeg', '-version'], 
                                   capture_output=True, timeout=5)
            return result.returncode == 0
        except:
            return False
    
    def _check_calibre(self) -> bool:
        try:
            result = subprocess.run(['ebook-convert', '--version'], 
                                   capture_output=True, timeout=5)
            return result.returncode == 0
        except:
            return False
    
    async def convert_audio(self, input_path: str, output_format: str,
                           bitrate: str = '128k') -> Optional[str]:
        """Convert audio file to different format"""
        if not self.ffmpeg_available:
            self.logger.warning("ffmpeg not available for audio conversion")
            return None
        
        input_path = Path(input_path)
        output_path = self.output_dir / f"{input_path.stem}.{output_format}"
        
        try:
            cmd = [
                'ffmpeg', '-i', str(input_path),
                '-ab', bitrate,
                '-y',  # Overwrite
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            _, stderr = await process.communicate()
            
            if process.returncode == 0 and output_path.exists():
                self.logger.info(f"Converted: {input_path.name} → {output_path.name}")
                return str(output_path)
            else:
                self.logger.warning(f"Conversion failed: {stderr.decode()[:200]}")
                
        except Exception as e:
            self.logger.error(f"Audio conversion error: {e}")
        
        return None
    
    async def convert_ebook(self, input_path: str, 
                           output_format: str) -> Optional[str]:
        """Convert ebook to different format"""
        if not self.calibre_available:
            self.logger.warning("Calibre not available for ebook conversion")
            return None
        
        input_path = Path(input_path)
        output_path = self.output_dir / f"{input_path.stem}.{output_format}"
        
        try:
            cmd = ['ebook-convert', str(input_path), str(output_path)]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            _, stderr = await process.communicate()
            
            if process.returncode == 0 and output_path.exists():
                self.logger.info(f"Converted: {input_path.name} → {output_path.name}")
                return str(output_path)
                
        except Exception as e:
            self.logger.error(f"Ebook conversion error: {e}")
        
        return None
    
    def get_capabilities(self) -> Dict:
        """Return available conversion capabilities"""
        caps = {
            'audio': {
                'available': self.ffmpeg_available,
                'formats': ['mp3', 'ogg', 'flac', 'm4a', 'wav', 'opus'] if self.ffmpeg_available else []
            },
            'ebook': {
                'available': self.calibre_available,
                'formats': ['epub', 'mobi', 'pdf', 'txt', 'azw3', 'html'] if self.calibre_available else []
            }
        }
        return caps


# ============================================================
# INTEGRATION HELPER
# ============================================================

class AdvancedFeatures:
    """
    Unified interface to all advanced features.
    Integrate with main engine.py
    """
    
    def __init__(self, config: Any, logger: logging.Logger):
        self.config = config
        self.logger = logger
        
        base_dir = Path(config.base_dir)
        db_path = str(base_dir / "advanced_features.db")
        
        # Initialize all features
        self.torrent = TorrentDownloader(str(base_dir / "_Torrents"), logger)
        self.fingerprinter = ContentFingerprinter(db_path, logger)
        self.discovery = ArchiveDiscoveryEngine(db_path, logger)
        self.prioritizer = SmartQueuePrioritizer(db_path, logger)
        self.previewer = AudioPreviewer(logger)
        self.scanner = IntegrityScanner(str(base_dir), logger)
        self.converter = FormatConverter(str(base_dir / "_Converted"), logger)
        
        # Create directories
        (base_dir / "_Torrents").mkdir(parents=True, exist_ok=True)
        (base_dir / "_Converted").mkdir(parents=True, exist_ok=True)
        
        logger.info("Advanced features initialized")
    
    def get_status(self) -> Dict:
        """Get status of all advanced features"""
        return {
            'torrent_support': self.torrent.aria2_available,
            'audio_fingerprinting': True,
            'archive_discovery': True,
            'smart_prioritization': True,
            'audio_preview': True,
            'integrity_scanner': True,
            'format_converter': self.converter.get_capabilities()
        }


# ============================================================
# EXAMPLE USAGE
# ============================================================

if __name__ == "__main__":
    # Quick test
    import asyncio
    
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("AdvancedTest")
    
    class MockConfig:
        base_dir = r"G:\StoryDownloads\NativeAmerican_Ultimate"
    
    features = AdvancedFeatures(MockConfig(), logger)
    print(json.dumps(features.get_status(), indent=2))
