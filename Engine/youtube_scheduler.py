"""
================================================================================
YOUTUBE AUTO-SCHEDULER
================================================================================

Automatic video publishing schedule for YouTube channel.

FEATURES:
- Queue videos for specific dates/times
- Best time optimization
- Series/playlist creation
- Automatic publishing
- Schedule management

USAGE:
    from youtube_scheduler import YouTubeScheduler
    
    scheduler = YouTubeScheduler()
    scheduler.schedule_video(video_path, publish_time, title, description)
    scheduler.start()  # Start scheduler daemon

================================================================================
"""

import os
import sys
import json
import sqlite3
import asyncio
import threading
import time
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum
import logging
import schedule

# Load environment
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / '.env.local')


# ============================================================
# OPTIMAL PUBLISHING TIMES
# ============================================================

# Best times to post YouTube videos (based on research)
OPTIMAL_TIMES = {
    # Weekday: [(hour, minute), ...] in user's local time
    0: [(15, 0), (18, 0), (21, 0)],  # Monday
    1: [(15, 0), (18, 0), (21, 0)],  # Tuesday
    2: [(15, 0), (18, 0), (21, 0)],  # Wednesday - Best day
    3: [(12, 0), (15, 0), (18, 0)],  # Thursday
    4: [(12, 0), (15, 0), (17, 0)],  # Friday
    5: [(9, 0), (12, 0), (15, 0)],   # Saturday - Morning works
    6: [(9, 0), (12, 0), (15, 0)],   # Sunday - Morning works
}

# Best days ranked
BEST_DAYS = [2, 3, 1, 4, 0, 5, 6]  # Wed, Thu, Tue, Fri, Mon, Sat, Sun


# ============================================================
# DATA CLASSES
# ============================================================

class PublishStatus(Enum):
    SCHEDULED = "scheduled"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ScheduledVideo:
    """Represents a scheduled video upload"""
    schedule_id: str
    video_path: str
    thumbnail_path: Optional[str] = None
    
    # YouTube metadata
    title: str = ""
    description: str = ""
    tags: List[str] = field(default_factory=list)
    category_id: str = "27"  # Education
    privacy_status: str = "private"  # private, unlisted, public
    
    # Scheduling
    scheduled_time: str = ""  # ISO format
    publish_immediately: bool = False
    
    # Series/Playlist
    playlist_id: Optional[str] = None
    series_name: Optional[str] = None
    episode_number: int = 0
    
    # Status
    status: PublishStatus = PublishStatus.SCHEDULED
    youtube_video_id: Optional[str] = None
    published_at: Optional[str] = None
    error_message: Optional[str] = None
    
    # Timestamps
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict:
        return {
            'schedule_id': self.schedule_id,
            'video_path': self.video_path,
            'title': self.title,
            'scheduled_time': self.scheduled_time,
            'status': self.status.value,
            'youtube_video_id': self.youtube_video_id,
            'series_name': self.series_name,
            'episode_number': self.episode_number
        }


# ============================================================
# SCHEDULER DATABASE
# ============================================================

class SchedulerDatabase:
    """SQLite database for schedule management"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        
        conn.execute('''
            CREATE TABLE IF NOT EXISTS scheduled_videos (
                schedule_id TEXT PRIMARY KEY,
                video_path TEXT NOT NULL,
                thumbnail_path TEXT,
                title TEXT,
                description TEXT,
                tags TEXT,
                category_id TEXT DEFAULT '27',
                privacy_status TEXT DEFAULT 'private',
                scheduled_time TEXT,
                publish_immediately INTEGER DEFAULT 0,
                playlist_id TEXT,
                series_name TEXT,
                episode_number INTEGER DEFAULT 0,
                status TEXT DEFAULT 'scheduled',
                youtube_video_id TEXT,
                published_at TEXT,
                error_message TEXT,
                created_at TEXT
            )
        ''')
        
        conn.execute('''
            CREATE TABLE IF NOT EXISTS playlists (
                playlist_id TEXT PRIMARY KEY,
                youtube_playlist_id TEXT,
                name TEXT NOT NULL,
                description TEXT,
                video_count INTEGER DEFAULT 0,
                created_at TEXT
            )
        ''')
        
        conn.execute('''
            CREATE TABLE IF NOT EXISTS series (
                series_name TEXT PRIMARY KEY,
                description TEXT,
                playlist_id TEXT,
                episode_count INTEGER DEFAULT 0,
                created_at TEXT
            )
        ''')
        
        conn.execute('CREATE INDEX IF NOT EXISTS idx_scheduled_time ON scheduled_videos(scheduled_time)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_status ON scheduled_videos(status)')
        
        conn.commit()
        conn.close()
    
    def add_scheduled_video(self, video: ScheduledVideo) -> bool:
        """Add video to schedule"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute('''
                INSERT INTO scheduled_videos
                (schedule_id, video_path, thumbnail_path, title, description, tags,
                 category_id, privacy_status, scheduled_time, publish_immediately,
                 playlist_id, series_name, episode_number, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                video.schedule_id, video.video_path, video.thumbnail_path,
                video.title, video.description, json.dumps(video.tags),
                video.category_id, video.privacy_status, video.scheduled_time,
                1 if video.publish_immediately else 0, video.playlist_id,
                video.series_name, video.episode_number, video.status.value,
                video.created_at
            ))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error adding scheduled video: {e}")
            return False
    
    def update_status(self, schedule_id: str, status: PublishStatus,
                     youtube_id: str = None, error: str = None):
        """Update video status"""
        conn = sqlite3.connect(self.db_path)
        
        params = [status.value]
        sql = 'UPDATE scheduled_videos SET status = ?'
        
        if youtube_id:
            sql += ', youtube_video_id = ?, published_at = ?'
            params.extend([youtube_id, datetime.now().isoformat()])
        
        if error:
            sql += ', error_message = ?'
            params.append(error)
        
        sql += ' WHERE schedule_id = ?'
        params.append(schedule_id)
        
        conn.execute(sql, params)
        conn.commit()
        conn.close()
    
    def get_pending(self, before_time: datetime = None) -> List[ScheduledVideo]:
        """Get videos due for publishing"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        if before_time is None:
            before_time = datetime.now()
        
        cursor = conn.execute('''
            SELECT * FROM scheduled_videos
            WHERE status = 'scheduled'
            AND scheduled_time <= ?
            ORDER BY scheduled_time ASC
        ''', (before_time.isoformat(),))
        
        videos = []
        for row in cursor.fetchall():
            videos.append(ScheduledVideo(
                schedule_id=row['schedule_id'],
                video_path=row['video_path'],
                thumbnail_path=row['thumbnail_path'],
                title=row['title'],
                description=row['description'],
                tags=json.loads(row['tags'] or '[]'),
                category_id=row['category_id'],
                privacy_status=row['privacy_status'],
                scheduled_time=row['scheduled_time'],
                playlist_id=row['playlist_id'],
                series_name=row['series_name'],
                episode_number=row['episode_number'],
                status=PublishStatus(row['status']),
                created_at=row['created_at']
            ))
        
        conn.close()
        return videos
    
    def get_all_scheduled(self) -> List[Dict]:
        """Get all scheduled videos"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute('''
            SELECT * FROM scheduled_videos
            ORDER BY scheduled_time ASC
        ''')
        videos = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return videos
    
    def get_statistics(self) -> Dict:
        """Get schedule statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {
            'total': cursor.execute('SELECT COUNT(*) FROM scheduled_videos').fetchone()[0],
            'scheduled': cursor.execute(
                "SELECT COUNT(*) FROM scheduled_videos WHERE status='scheduled'"
            ).fetchone()[0],
            'published': cursor.execute(
                "SELECT COUNT(*) FROM scheduled_videos WHERE status='published'"
            ).fetchone()[0],
            'failed': cursor.execute(
                "SELECT COUNT(*) FROM scheduled_videos WHERE status='failed'"
            ).fetchone()[0],
        }
        
        # Next scheduled
        next_video = cursor.execute('''
            SELECT scheduled_time FROM scheduled_videos
            WHERE status='scheduled'
            ORDER BY scheduled_time ASC LIMIT 1
        ''').fetchone()
        
        stats['next_scheduled'] = next_video[0] if next_video else None
        
        conn.close()
        return stats


# ============================================================
# YOUTUBE SCHEDULER
# ============================================================

class YouTubeScheduler:
    """
    YouTube video scheduler with automatic publishing.
    """
    
    def __init__(self, base_dir: str = None):
        self.base_dir = Path(base_dir or os.getenv('DATA_DIR', r'G:\StoryDownloads'))
        self.schedule_dir = self.base_dir / 'Schedule'
        self.schedule_dir.mkdir(parents=True, exist_ok=True)
        
        self.db = SchedulerDatabase(str(self.schedule_dir / 'schedule.db'))
        self.logger = self._setup_logging()
        
        # YouTube uploader (lazy load)
        self._uploader = None
        
        # Scheduler state
        self._running = False
        self._thread = None
        
        self.logger.info("YouTube Scheduler initialized")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging"""
        log_dir = self.schedule_dir / 'logs'
        log_dir.mkdir(exist_ok=True)
        
        logger = logging.getLogger("YouTubeScheduler")
        logger.setLevel(logging.DEBUG)
        
        if not logger.handlers:
            fh = logging.FileHandler(
                log_dir / f"scheduler_{datetime.now():%Y%m%d}.log",
                encoding='utf-8'
            )
            fh.setFormatter(logging.Formatter('%(asctime)s | %(levelname)-8s | %(message)s'))
            
            ch = logging.StreamHandler()
            ch.setLevel(logging.INFO)
            ch.setFormatter(logging.Formatter('%(asctime)s | %(message)s', '%H:%M:%S'))
            
            logger.addHandler(fh)
            logger.addHandler(ch)
        
        return logger
    
    @property
    def uploader(self):
        """Lazy load YouTube uploader"""
        if self._uploader is None:
            try:
                from youtube_story_creator import YouTubeUploader, YouTubeStoryConfig
                config = YouTubeStoryConfig()
                self._uploader = YouTubeUploader(config, self.logger)
            except ImportError:
                self.logger.error("YouTube uploader not available")
        return self._uploader
    
    def get_next_optimal_time(self, days_ahead: int = 1) -> datetime:
        """Get the next optimal publishing time"""
        now = datetime.now()
        
        # Try each day starting from days_ahead
        for day_offset in range(days_ahead, days_ahead + 7):
            target_date = now + timedelta(days=day_offset)
            weekday = target_date.weekday()
            
            # Get optimal times for this day
            times = OPTIMAL_TIMES.get(weekday, [(15, 0)])
            
            for hour, minute in times:
                candidate = target_date.replace(hour=hour, minute=minute, second=0)
                
                if candidate > now:
                    return candidate
        
        # Fallback: tomorrow at 3 PM
        return (now + timedelta(days=1)).replace(hour=15, minute=0, second=0)
    
    def get_optimal_schedule(self, count: int, start_days: int = 1,
                            spacing_days: int = 1) -> List[datetime]:
        """
        Generate optimal publishing schedule for multiple videos.
        
        Args:
            count: Number of videos to schedule
            start_days: Days from now to start
            spacing_days: Days between videos
        """
        schedule = []
        current = self.get_next_optimal_time(start_days)
        
        for i in range(count):
            schedule.append(current)
            current = self.get_next_optimal_time(
                (current - datetime.now()).days + spacing_days
            )
        
        return schedule
    
    def schedule_video(self, video_path: str, 
                      publish_time: datetime = None,
                      title: str = "",
                      description: str = "",
                      tags: List[str] = None,
                      series_name: str = None,
                      episode_number: int = 0,
                      privacy: str = "private") -> str:
        """
        Schedule a video for publishing.
        
        Args:
            video_path: Path to video file
            publish_time: When to publish (None = next optimal time)
            title: Video title
            description: Video description
            tags: Video tags
            series_name: Optional series name
            episode_number: Episode number in series
            privacy: Privacy status (private, unlisted, public)
            
        Returns:
            Schedule ID
        """
        if publish_time is None:
            publish_time = self.get_next_optimal_time()
        
        schedule_id = f"sched_{int(time.time())}_{hash(video_path) % 10000}"
        
        # Generate description with series info
        if series_name and episode_number:
            desc_prefix = f"[{series_name} - Episode {episode_number}]\n\n"
            description = desc_prefix + description
        
        # Default tags for Native American content
        default_tags = [
            'native american', 'history', 'documentary', 'culture',
            'indigenous', 'american indian', 'storytelling'
        ]
        
        video = ScheduledVideo(
            schedule_id=schedule_id,
            video_path=video_path,
            title=title or f"Native American Story - {datetime.now():%Y%m%d}",
            description=description,
            tags=(tags or []) + default_tags,
            scheduled_time=publish_time.isoformat(),
            series_name=series_name,
            episode_number=episode_number,
            privacy_status=privacy
        )
        
        if self.db.add_scheduled_video(video):
            self.logger.info(f"Scheduled: {title[:40]}... for {publish_time:%Y-%m-%d %H:%M}")
            return schedule_id
        
        return None
    
    def schedule_batch(self, video_paths: List[str],
                      series_name: str = "Native American Stories",
                      start_days: int = 1,
                      spacing_days: int = 2) -> List[str]:
        """
        Schedule multiple videos as a series.
        
        Args:
            video_paths: List of video file paths
            series_name: Name of the series
            start_days: Days from now to start publishing
            spacing_days: Days between videos
            
        Returns:
            List of schedule IDs
        """
        schedule_ids = []
        times = self.get_optimal_schedule(len(video_paths), start_days, spacing_days)
        
        for i, (path, pub_time) in enumerate(zip(video_paths, times), 1):
            # Extract title from filename
            filename = Path(path).stem
            title = filename.replace('_', ' ').title()
            
            schedule_id = self.schedule_video(
                video_path=path,
                publish_time=pub_time,
                title=f"{series_name}: {title}",
                series_name=series_name,
                episode_number=i,
                privacy="private"  # Start as private, can make public later
            )
            
            if schedule_id:
                schedule_ids.append(schedule_id)
        
        self.logger.info(f"Scheduled {len(schedule_ids)} videos in series '{series_name}'")
        return schedule_ids
    
    async def _publish_video(self, video: ScheduledVideo) -> bool:
        """Publish a single video"""
        if not self.uploader:
            self.logger.error("No uploader available")
            return False
        
        try:
            self.logger.info(f"Publishing: {video.title[:40]}...")
            
            # Update status
            self.db.update_status(video.schedule_id, PublishStatus.PUBLISHING)
            
            # Authenticate if needed
            if not await self.uploader.authenticate():
                raise Exception("Failed to authenticate with YouTube")
            
            # Create project-like object for uploader
            class VideoProject:
                def __init__(self, v):
                    self.title = v.title
                    self.description = v.description
                    self.tags = v.tags
                    self.final_video_path = v.video_path
                    self.thumbnail_path = v.thumbnail_path
            
            project = VideoProject(video)
            
            # Upload
            youtube_id = await self.uploader.upload_video(project)
            
            if youtube_id:
                self.db.update_status(
                    video.schedule_id,
                    PublishStatus.PUBLISHED,
                    youtube_id=youtube_id
                )
                self.logger.info(f"Published! https://youtube.com/watch?v={youtube_id}")
                return True
            else:
                raise Exception("Upload returned no video ID")
                
        except Exception as e:
            self.logger.error(f"Publish failed: {e}")
            self.db.update_status(
                video.schedule_id,
                PublishStatus.FAILED,
                error=str(e)[:500]
            )
            return False
    
    def _check_and_publish(self):
        """Check for due videos and publish them"""
        pending = self.db.get_pending()
        
        if pending:
            self.logger.info(f"Found {len(pending)} videos due for publishing")
            
            for video in pending:
                # Run async publish
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    loop.run_until_complete(self._publish_video(video))
                finally:
                    loop.close()
    
    def start(self, check_interval_minutes: int = 5):
        """
        Start the scheduler daemon.
        
        Args:
            check_interval_minutes: How often to check for due videos
        """
        if self._running:
            self.logger.warning("Scheduler already running")
            return
        
        self._running = True
        
        def run_scheduler():
            self.logger.info(f"Scheduler started (checking every {check_interval_minutes} min)")
            
            while self._running:
                try:
                    self._check_and_publish()
                except Exception as e:
                    self.logger.error(f"Scheduler error: {e}")
                
                # Sleep until next check
                time.sleep(check_interval_minutes * 60)
        
        self._thread = threading.Thread(target=run_scheduler, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stop the scheduler"""
        self._running = False
        self.logger.info("Scheduler stopped")
    
    def get_schedule(self) -> List[Dict]:
        """Get full schedule"""
        return self.db.get_all_scheduled()
    
    def get_statistics(self) -> Dict:
        """Get schedule statistics"""
        return self.db.get_statistics()
    
    def cancel(self, schedule_id: str) -> bool:
        """Cancel a scheduled video"""
        self.db.update_status(schedule_id, PublishStatus.CANCELLED)
        self.logger.info(f"Cancelled: {schedule_id}")
        return True


# ============================================================
# CLI INTERFACE
# ============================================================

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='YouTube Auto-Scheduler')
    parser.add_argument('--schedule', type=str, help='Video path to schedule')
    parser.add_argument('--time', type=str, help='Publish time (YYYY-MM-DD HH:MM)')
    parser.add_argument('--title', type=str, help='Video title')
    parser.add_argument('--batch', type=str, help='Directory of videos to schedule')
    parser.add_argument('--series', type=str, default='Native American Stories',
                       help='Series name for batch')
    parser.add_argument('--list', action='store_true', help='List scheduled videos')
    parser.add_argument('--stats', action='store_true', help='Show statistics')
    parser.add_argument('--start', action='store_true', help='Start scheduler daemon')
    parser.add_argument('--optimal', type=int, help='Show N optimal times')
    
    args = parser.parse_args()
    
    print("╔" + "═" * 58 + "╗")
    print("║" + " YOUTUBE AUTO-SCHEDULER ".center(58) + "║")
    print("║" + " Native American / Western Stories ".center(58) + "║")
    print("╚" + "═" * 58 + "╝")
    print()
    
    scheduler = YouTubeScheduler()
    
    if args.schedule:
        pub_time = None
        if args.time:
            pub_time = datetime.strptime(args.time, '%Y-%m-%d %H:%M')
        
        schedule_id = scheduler.schedule_video(
            video_path=args.schedule,
            publish_time=pub_time,
            title=args.title or Path(args.schedule).stem
        )
        print(f"Scheduled with ID: {schedule_id}")
    
    elif args.batch:
        batch_dir = Path(args.batch)
        videos = list(batch_dir.glob('*.mp4'))
        
        if videos:
            ids = scheduler.schedule_batch(
                video_paths=[str(v) for v in videos],
                series_name=args.series
            )
            print(f"Scheduled {len(ids)} videos")
        else:
            print("No videos found in directory")
    
    elif args.list:
        videos = scheduler.get_schedule()
        print(f"\nScheduled Videos ({len(videos)}):")
        print("-" * 80)
        for v in videos:
            status = v['status']
            icon = {'scheduled': '⏰', 'published': '✓', 'failed': '✗'}.get(status, '?')
            print(f"  {icon} [{status:10}] {v['scheduled_time'][:16]} - {v['title'][:40]}...")
    
    elif args.stats:
        stats = scheduler.get_statistics()
        print("Schedule Statistics:")
        print(f"  Total: {stats['total']}")
        print(f"  Scheduled: {stats['scheduled']}")
        print(f"  Published: {stats['published']}")
        print(f"  Failed: {stats['failed']}")
        if stats['next_scheduled']:
            print(f"  Next: {stats['next_scheduled'][:16]}")
    
    elif args.optimal:
        times = scheduler.get_optimal_schedule(args.optimal)
        print(f"\nNext {args.optimal} optimal publishing times:")
        for i, t in enumerate(times, 1):
            day_name = t.strftime('%A')
            print(f"  {i}. {t:%Y-%m-%d %H:%M} ({day_name})")
    
    elif args.start:
        print("Starting scheduler daemon...")
        print("Press Ctrl+C to stop")
        scheduler.start()
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            scheduler.stop()
            print("\nScheduler stopped")
    
    else:
        stats = scheduler.get_statistics()
        print(f"Scheduled: {stats['scheduled']} videos")
        print(f"Published: {stats['published']} videos")
        print("\nUse --schedule <video> to add a video")
        print("Use --batch <directory> to schedule multiple videos")
        print("Use --start to run the scheduler daemon")


if __name__ == '__main__':
    main()
