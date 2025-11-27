"""
================================================================================
ASSET LIBRARY MANAGER
================================================================================

Organize all gathered content for easy reuse in video production.

FEATURES:
- Categorized media browser (audio, video, images)
- Tag system (tribe, era, mood, theme)
- Reusable music, sounds, images
- Duplicate detection
- Quick search and filter
- Asset metadata extraction

USAGE:
    from asset_library import AssetLibrary
    
    library = AssetLibrary()
    library.scan_all()  # Index all assets
    
    # Find assets
    music = library.search(type='audio', mood='dramatic', tribe='cherokee')
    images = library.search(type='image', theme='nature')

================================================================================
"""

import os
import sys
import json
import sqlite3
import hashlib
import asyncio
import aiofiles
import mimetypes
import re
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set, Tuple, Any
from enum import Enum
import logging

# Try to import audio/video metadata libraries
try:
    import mutagen
    from mutagen.mp3 import MP3
    from mutagen.mp4 import MP4
    from mutagen.flac import FLAC
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# Load environment
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / '.env.local')


# ============================================================
# ENUMS AND DATA CLASSES
# ============================================================

class AssetType(Enum):
    AUDIO = "audio"
    VIDEO = "video"
    IMAGE = "image"
    TEXT = "text"
    OTHER = "other"


class AudioCategory(Enum):
    MUSIC = "music"
    NARRATION = "narration"
    SOUND_EFFECT = "sound_effect"
    AMBIENT = "ambient"
    SPEECH = "speech"


class ImageCategory(Enum):
    SCENE = "scene"
    PORTRAIT = "portrait"
    LANDSCAPE = "landscape"
    THUMBNAIL = "thumbnail"
    ARTWORK = "artwork"
    PHOTOGRAPH = "photograph"


@dataclass
class Asset:
    """Represents a media asset"""
    asset_id: str
    filename: str
    filepath: str
    asset_type: AssetType
    category: str = ""
    
    # Metadata
    title: str = ""
    description: str = ""
    duration_seconds: float = 0
    width: int = 0
    height: int = 0
    file_size: int = 0
    format: str = ""
    
    # Tags for search
    tags: List[str] = field(default_factory=list)
    tribe: str = ""
    era: str = ""
    mood: str = ""
    theme: str = ""
    
    # Hashing for duplicate detection
    content_hash: str = ""
    
    # Timestamps
    created_at: str = ""
    indexed_at: str = ""
    
    # Usage tracking
    use_count: int = 0
    last_used: str = ""
    
    def to_dict(self) -> Dict:
        return {
            'asset_id': self.asset_id,
            'filename': self.filename,
            'filepath': self.filepath,
            'asset_type': self.asset_type.value,
            'category': self.category,
            'title': self.title,
            'description': self.description,
            'duration_seconds': self.duration_seconds,
            'width': self.width,
            'height': self.height,
            'file_size': self.file_size,
            'format': self.format,
            'tags': self.tags,
            'tribe': self.tribe,
            'era': self.era,
            'mood': self.mood,
            'theme': self.theme,
            'content_hash': self.content_hash,
            'use_count': self.use_count
        }


# ============================================================
# NATIVE AMERICAN TAGS
# ============================================================

TRIBE_TAGS = [
    'cherokee', 'apache', 'sioux', 'lakota', 'navajo', 'cheyenne',
    'comanche', 'crow', 'blackfoot', 'iroquois', 'mohawk', 'seminole',
    'choctaw', 'chickasaw', 'creek', 'shawnee', 'pawnee', 'arapaho',
    'kiowa', 'ute', 'hopi', 'zuni', 'pueblo', 'nez_perce', 'chinook',
    'salish', 'cree', 'ojibwe', 'potawatomi', 'menominee', 'winnebago'
]

ERA_TAGS = [
    'pre_colonial', 'colonial', '1800s', 'civil_war', 'frontier',
    'indian_wars', 'reservation', 'modern', 'contemporary', 'ancient'
]

MOOD_TAGS = [
    'dramatic', 'peaceful', 'sad', 'triumphant', 'mysterious',
    'hopeful', 'reverent', 'adventurous', 'melancholic', 'spiritual',
    'intense', 'calm', 'nostalgic', 'epic', 'intimate'
]

THEME_TAGS = [
    'nature', 'battle', 'ceremony', 'hunting', 'migration',
    'family', 'wisdom', 'legend', 'history', 'culture',
    'survival', 'resistance', 'harmony', 'journey', 'spirit',
    'buffalo', 'horse', 'eagle', 'wolf', 'bear', 'mountains',
    'plains', 'forest', 'river', 'desert', 'sky'
]


# ============================================================
# ASSET DATABASE
# ============================================================

class AssetDatabase:
    """SQLite database for asset management"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        
        # Main assets table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS assets (
                asset_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                filepath TEXT NOT NULL UNIQUE,
                asset_type TEXT NOT NULL,
                category TEXT,
                title TEXT,
                description TEXT,
                duration_seconds REAL DEFAULT 0,
                width INTEGER DEFAULT 0,
                height INTEGER DEFAULT 0,
                file_size INTEGER DEFAULT 0,
                format TEXT,
                content_hash TEXT,
                tribe TEXT,
                era TEXT,
                mood TEXT,
                theme TEXT,
                created_at TEXT,
                indexed_at TEXT,
                use_count INTEGER DEFAULT 0,
                last_used TEXT
            )
        ''')
        
        # Tags table (many-to-many)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS asset_tags (
                asset_id TEXT,
                tag TEXT,
                PRIMARY KEY (asset_id, tag),
                FOREIGN KEY (asset_id) REFERENCES assets(asset_id)
            )
        ''')
        
        # Collections table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS collections (
                collection_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                created_at TEXT
            )
        ''')
        
        # Collection items
        conn.execute('''
            CREATE TABLE IF NOT EXISTS collection_items (
                collection_id TEXT,
                asset_id TEXT,
                added_at TEXT,
                PRIMARY KEY (collection_id, asset_id)
            )
        ''')
        
        # Indexes
        conn.execute('CREATE INDEX IF NOT EXISTS idx_assets_type ON assets(asset_type)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_assets_hash ON assets(content_hash)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_assets_tribe ON assets(tribe)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_assets_mood ON assets(mood)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_tags_tag ON asset_tags(tag)')
        
        conn.commit()
        conn.close()
    
    def add_asset(self, asset: Asset) -> bool:
        """Add asset to database"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            conn.execute('''
                INSERT OR REPLACE INTO assets 
                (asset_id, filename, filepath, asset_type, category, title, 
                 description, duration_seconds, width, height, file_size, format,
                 content_hash, tribe, era, mood, theme, created_at, indexed_at,
                 use_count, last_used)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                asset.asset_id, asset.filename, asset.filepath,
                asset.asset_type.value, asset.category, asset.title,
                asset.description, asset.duration_seconds, asset.width,
                asset.height, asset.file_size, asset.format,
                asset.content_hash, asset.tribe, asset.era,
                asset.mood, asset.theme, asset.created_at, asset.indexed_at,
                asset.use_count, asset.last_used
            ))
            
            # Add tags
            for tag in asset.tags:
                conn.execute(
                    'INSERT OR IGNORE INTO asset_tags (asset_id, tag) VALUES (?, ?)',
                    (asset.asset_id, tag.lower())
                )
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error adding asset: {e}")
            return False
    
    def search(self, asset_type: str = None, category: str = None,
               tags: List[str] = None, tribe: str = None, era: str = None,
               mood: str = None, theme: str = None, query: str = None,
               limit: int = 100) -> List[Dict]:
        """Search assets with filters"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        sql = 'SELECT * FROM assets WHERE 1=1'
        params = []
        
        if asset_type:
            sql += ' AND asset_type = ?'
            params.append(asset_type)
        
        if category:
            sql += ' AND category = ?'
            params.append(category)
        
        if tribe:
            sql += ' AND tribe = ?'
            params.append(tribe)
        
        if era:
            sql += ' AND era = ?'
            params.append(era)
        
        if mood:
            sql += ' AND mood = ?'
            params.append(mood)
        
        if theme:
            sql += ' AND theme = ?'
            params.append(theme)
        
        if query:
            sql += ' AND (title LIKE ? OR filename LIKE ? OR description LIKE ?)'
            q = f'%{query}%'
            params.extend([q, q, q])
        
        if tags:
            # Join with tags table
            sql = f'''
                SELECT DISTINCT a.* FROM assets a
                INNER JOIN asset_tags t ON a.asset_id = t.asset_id
                WHERE t.tag IN ({','.join('?' * len(tags))})
            '''
            params = list(tags)
        
        sql += ' ORDER BY use_count DESC, indexed_at DESC LIMIT ?'
        params.append(limit)
        
        cursor = conn.execute(sql, params)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return results
    
    def get_by_hash(self, content_hash: str) -> Optional[Dict]:
        """Find asset by content hash (duplicate detection)"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            'SELECT * FROM assets WHERE content_hash = ?',
            (content_hash,)
        )
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def increment_use(self, asset_id: str):
        """Increment use count"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('''
            UPDATE assets SET 
                use_count = use_count + 1,
                last_used = ?
            WHERE asset_id = ?
        ''', (datetime.now().isoformat(), asset_id))
        conn.commit()
        conn.close()
    
    def get_statistics(self) -> Dict:
        """Get library statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {
            'total_assets': cursor.execute('SELECT COUNT(*) FROM assets').fetchone()[0],
            'by_type': {},
            'total_size_gb': 0,
            'total_duration_hours': 0
        }
        
        # By type
        for row in cursor.execute(
            'SELECT asset_type, COUNT(*) FROM assets GROUP BY asset_type'
        ):
            stats['by_type'][row[0]] = row[1]
        
        # Total size
        size = cursor.execute('SELECT SUM(file_size) FROM assets').fetchone()[0]
        stats['total_size_gb'] = round((size or 0) / (1024**3), 2)
        
        # Total duration
        duration = cursor.execute('SELECT SUM(duration_seconds) FROM assets').fetchone()[0]
        stats['total_duration_hours'] = round((duration or 0) / 3600, 1)
        
        conn.close()
        return stats


# ============================================================
# ASSET LIBRARY MANAGER
# ============================================================

class AssetLibrary:
    """
    Main asset library manager.
    
    Indexes, organizes, and provides search for all media assets.
    """
    
    def __init__(self, base_dir: str = None):
        self.base_dir = Path(base_dir or os.getenv('DATA_DIR', r'G:\StoryDownloads'))
        self.library_dir = self.base_dir / 'Asset_Library'
        self.library_dir.mkdir(parents=True, exist_ok=True)
        
        self.db = AssetDatabase(str(self.library_dir / 'assets.db'))
        self.logger = self._setup_logging()
        
        # Supported formats
        self.audio_formats = {'.mp3', '.wav', '.flac', '.ogg', '.m4a', '.aac', '.wma', '.opus'}
        self.video_formats = {'.mp4', '.mkv', '.avi', '.mov', '.webm', '.wmv', '.flv'}
        self.image_formats = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff'}
        self.text_formats = {'.txt', '.md', '.html', '.htm', '.rtf', '.doc', '.docx'}
        
        self.logger.info("Asset Library initialized")
        self.logger.info(f"Base directory: {self.base_dir}")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging"""
        logger = logging.getLogger("AssetLibrary")
        logger.setLevel(logging.DEBUG)
        
        if not logger.handlers:
            ch = logging.StreamHandler()
            ch.setLevel(logging.INFO)
            ch.setFormatter(logging.Formatter('%(asctime)s | %(message)s', '%H:%M:%S'))
            logger.addHandler(ch)
        
        return logger
    
    def _get_file_hash(self, filepath: Path, quick: bool = True) -> str:
        """Calculate file hash for duplicate detection"""
        hasher = hashlib.md5()
        
        try:
            with open(filepath, 'rb') as f:
                if quick:
                    # Quick hash: first 64KB + last 64KB + file size
                    hasher.update(f.read(65536))
                    f.seek(-65536, 2)  # Seek to last 64KB
                    hasher.update(f.read(65536))
                    hasher.update(str(filepath.stat().st_size).encode())
                else:
                    # Full file hash (slower but more accurate)
                    for chunk in iter(lambda: f.read(65536), b''):
                        hasher.update(chunk)
        except Exception:
            hasher.update(str(filepath).encode())
        
        return hasher.hexdigest()
    
    def _detect_asset_type(self, filepath: Path) -> AssetType:
        """Detect asset type from file extension"""
        ext = filepath.suffix.lower()
        
        if ext in self.audio_formats:
            return AssetType.AUDIO
        elif ext in self.video_formats:
            return AssetType.VIDEO
        elif ext in self.image_formats:
            return AssetType.IMAGE
        elif ext in self.text_formats:
            return AssetType.TEXT
        else:
            return AssetType.OTHER
    
    def _extract_metadata(self, filepath: Path, asset_type: AssetType) -> Dict:
        """Extract metadata from file"""
        metadata = {
            'duration_seconds': 0,
            'width': 0,
            'height': 0,
            'title': '',
            'format': filepath.suffix[1:].lower()
        }
        
        try:
            if asset_type == AssetType.AUDIO and MUTAGEN_AVAILABLE:
                audio = mutagen.File(str(filepath))
                if audio:
                    metadata['duration_seconds'] = audio.info.length if hasattr(audio.info, 'length') else 0
                    if hasattr(audio, 'tags') and audio.tags:
                        metadata['title'] = str(audio.tags.get('TIT2', [''])[0])
            
            elif asset_type == AssetType.IMAGE and PIL_AVAILABLE:
                with Image.open(filepath) as img:
                    metadata['width'], metadata['height'] = img.size
            
        except Exception as e:
            self.logger.debug(f"Metadata extraction error for {filepath}: {e}")
        
        return metadata
    
    def _auto_tag(self, filepath: Path, asset: Asset) -> List[str]:
        """Automatically generate tags based on filename and path"""
        tags = []
        
        # Get words from filename and path
        text = f"{filepath.stem} {filepath.parent.name}".lower()
        text = re.sub(r'[_\-\.]', ' ', text)
        words = text.split()
        
        # Check against known tags
        for word in words:
            if word in TRIBE_TAGS:
                tags.append(word)
                asset.tribe = word
            elif word in ERA_TAGS:
                tags.append(word)
                asset.era = word
            elif word in MOOD_TAGS:
                tags.append(word)
                asset.mood = word
            elif word in THEME_TAGS:
                tags.append(word)
                asset.theme = word
        
        # Add default tags based on type
        if asset.asset_type == AssetType.AUDIO:
            if 'music' in text or 'song' in text or 'soundtrack' in text:
                tags.append('music')
            elif 'narration' in text or 'voice' in text:
                tags.append('narration')
            elif 'effect' in text or 'sfx' in text:
                tags.append('sound_effect')
        
        return list(set(tags))
    
    def index_file(self, filepath: Path) -> Optional[Asset]:
        """Index a single file"""
        if not filepath.exists() or not filepath.is_file():
            return None
        
        # Detect type
        asset_type = self._detect_asset_type(filepath)
        if asset_type == AssetType.OTHER:
            return None
        
        # Calculate hash
        content_hash = self._get_file_hash(filepath)
        
        # Check for duplicate
        existing = self.db.get_by_hash(content_hash)
        if existing:
            self.logger.debug(f"Duplicate detected: {filepath.name}")
            return None
        
        # Create asset
        asset_id = f"{asset_type.value}_{content_hash[:12]}"
        
        asset = Asset(
            asset_id=asset_id,
            filename=filepath.name,
            filepath=str(filepath),
            asset_type=asset_type,
            file_size=filepath.stat().st_size,
            content_hash=content_hash,
            created_at=datetime.fromtimestamp(filepath.stat().st_ctime).isoformat(),
            indexed_at=datetime.now().isoformat()
        )
        
        # Extract metadata
        metadata = self._extract_metadata(filepath, asset_type)
        asset.duration_seconds = metadata.get('duration_seconds', 0)
        asset.width = metadata.get('width', 0)
        asset.height = metadata.get('height', 0)
        asset.title = metadata.get('title', '') or filepath.stem
        asset.format = metadata.get('format', '')
        
        # Auto-tag
        asset.tags = self._auto_tag(filepath, asset)
        
        # Save to database
        if self.db.add_asset(asset):
            return asset
        
        return None
    
    def scan_directory(self, directory: Path, recursive: bool = True) -> int:
        """Scan a directory and index all assets"""
        self.logger.info(f"Scanning: {directory}")
        
        count = 0
        pattern = '**/*' if recursive else '*'
        
        for filepath in directory.glob(pattern):
            if filepath.is_file():
                asset = self.index_file(filepath)
                if asset:
                    count += 1
                    if count % 100 == 0:
                        self.logger.info(f"  Indexed {count} files...")
        
        self.logger.info(f"  Total indexed: {count}")
        return count
    
    def scan_all(self) -> Dict:
        """Scan all known content directories"""
        self.logger.info("=" * 60)
        self.logger.info("FULL LIBRARY SCAN")
        self.logger.info("=" * 60)
        
        total = 0
        
        # Directories to scan
        scan_dirs = [
            self.base_dir / 'YouTube_Videos',
            self.base_dir / 'Batch_Videos',
            self.base_dir / 'Ultimate_Collection',
            self.base_dir / 'NativeAmerican_Ultimate',
        ]
        
        for dir_path in scan_dirs:
            if dir_path.exists():
                total += self.scan_directory(dir_path)
        
        stats = self.db.get_statistics()
        
        self.logger.info("\n" + "=" * 60)
        self.logger.info(f"Scan complete. Total assets: {stats['total_assets']}")
        self.logger.info(f"  Audio: {stats['by_type'].get('audio', 0)}")
        self.logger.info(f"  Video: {stats['by_type'].get('video', 0)}")
        self.logger.info(f"  Images: {stats['by_type'].get('image', 0)}")
        self.logger.info(f"  Total size: {stats['total_size_gb']} GB")
        self.logger.info("=" * 60)
        
        return stats
    
    def search(self, asset_type: str = None, **kwargs) -> List[Dict]:
        """Search for assets"""
        return self.db.search(asset_type=asset_type, **kwargs)
    
    def get_music(self, mood: str = None, tribe: str = None) -> List[Dict]:
        """Get background music assets"""
        return self.search(
            asset_type='audio',
            category='music',
            mood=mood,
            tribe=tribe
        )
    
    def get_images(self, theme: str = None, tribe: str = None) -> List[Dict]:
        """Get image assets"""
        return self.search(
            asset_type='image',
            theme=theme,
            tribe=tribe
        )
    
    def get_sound_effects(self, tags: List[str] = None) -> List[Dict]:
        """Get sound effect assets"""
        return self.search(
            asset_type='audio',
            category='sound_effect',
            tags=tags
        )
    
    def mark_used(self, asset_id: str):
        """Mark asset as used"""
        self.db.increment_use(asset_id)
    
    def get_statistics(self) -> Dict:
        """Get library statistics"""
        return self.db.get_statistics()
    
    def find_duplicates(self) -> List[List[Dict]]:
        """Find potential duplicate assets"""
        conn = sqlite3.connect(self.db.db_path)
        conn.row_factory = sqlite3.Row
        
        # Find duplicate hashes
        cursor = conn.execute('''
            SELECT content_hash, GROUP_CONCAT(filepath, '|||') as files
            FROM assets
            GROUP BY content_hash
            HAVING COUNT(*) > 1
        ''')
        
        duplicates = []
        for row in cursor.fetchall():
            files = row['files'].split('|||')
            duplicates.append(files)
        
        conn.close()
        return duplicates


# ============================================================
# CLI INTERFACE
# ============================================================

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Asset Library Manager')
    parser.add_argument('--scan', action='store_true', help='Scan all directories')
    parser.add_argument('--stats', action='store_true', help='Show statistics')
    parser.add_argument('--search', type=str, help='Search query')
    parser.add_argument('--type', type=str, help='Asset type filter')
    parser.add_argument('--mood', type=str, help='Mood filter')
    parser.add_argument('--tribe', type=str, help='Tribe filter')
    parser.add_argument('--duplicates', action='store_true', help='Find duplicates')
    
    args = parser.parse_args()
    
    print("╔" + "═" * 58 + "╗")
    print("║" + " ASSET LIBRARY MANAGER ".center(58) + "║")
    print("║" + " Native American / Western Content ".center(58) + "║")
    print("╚" + "═" * 58 + "╝")
    print()
    
    library = AssetLibrary()
    
    if args.scan:
        library.scan_all()
    
    elif args.stats:
        stats = library.get_statistics()
        print("Library Statistics:")
        print(f"  Total assets: {stats['total_assets']}")
        print(f"  By type: {stats['by_type']}")
        print(f"  Total size: {stats['total_size_gb']} GB")
        print(f"  Total duration: {stats['total_duration_hours']} hours")
    
    elif args.search:
        results = library.search(
            query=args.search,
            asset_type=args.type,
            mood=args.mood,
            tribe=args.tribe
        )
        print(f"Found {len(results)} assets:")
        for r in results[:20]:
            print(f"  [{r['asset_type']:6}] {r['filename'][:50]}")
    
    elif args.duplicates:
        dups = library.find_duplicates()
        print(f"Found {len(dups)} duplicate groups:")
        for group in dups[:10]:
            print(f"  Duplicate files:")
            for f in group:
                print(f"    - {f}")
    
    else:
        stats = library.get_statistics()
        print(f"Library: {stats['total_assets']} assets")
        print("Use --scan to index new files")
        print("Use --stats for detailed statistics")
        print("Use --search <query> to find assets")


if __name__ == '__main__':
    main()
