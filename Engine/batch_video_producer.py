"""
================================================================================
BATCH VIDEO PRODUCTION SYSTEM
================================================================================

Create 10-50 Native American / Western story videos automatically overnight.

FEATURES:
- Queue multiple topics
- Auto-generate scripts, images, audio
- Parallel rendering (uses both GPUs)
- Progress tracking & resume
- Ready for upload in morning

USAGE:
    python batch_video_producer.py --count 10
    python batch_video_producer.py --topics topics.txt
    python batch_video_producer.py --auto  # Uses default Native American topics

================================================================================
"""

import os
import sys
import json
import asyncio
import sqlite3
import time
import logging
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum
from concurrent.futures import ThreadPoolExecutor
import threading

# Load environment
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / '.env.local')

# Import our YouTube creator
from youtube_story_creator import YouTubeStoryPipeline, YouTubeStoryConfig


# ============================================================
# CONFIGURATION
# ============================================================

class VideoStatus(Enum):
    QUEUED = "queued"
    GENERATING_SCRIPT = "generating_script"
    GENERATING_IMAGES = "generating_images"
    GENERATING_AUDIO = "generating_audio"
    RENDERING = "rendering"
    COMPLETED = "completed"
    FAILED = "failed"
    UPLOADED = "uploaded"


@dataclass
class VideoJob:
    """Represents a video production job"""
    job_id: str
    topic: str
    style: str = "documentary"
    duration_minutes: int = 5
    status: VideoStatus = VideoStatus.QUEUED
    progress_percent: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    video_path: Optional[str] = None
    thumbnail_path: Optional[str] = None
    youtube_id: Optional[str] = None
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            'job_id': self.job_id,
            'topic': self.topic,
            'style': self.style,
            'duration_minutes': self.duration_minutes,
            'status': self.status.value,
            'progress_percent': self.progress_percent,
            'created_at': self.created_at,
            'started_at': self.started_at,
            'completed_at': self.completed_at,
            'video_path': self.video_path,
            'thumbnail_path': self.thumbnail_path,
            'youtube_id': self.youtube_id,
            'error_message': self.error_message
        }


# ============================================================
# DEFAULT NATIVE AMERICAN TOPICS
# ============================================================

DEFAULT_NATIVE_AMERICAN_TOPICS = [
    # Cherokee
    "The Legend of the Cherokee Rose: A Story of the Trail of Tears",
    "The Cherokee Nation: Rise and Resilience",
    "Sequoyah: The Man Who Gave Cherokee a Written Language",
    
    # Apache
    "Geronimo: The Last Apache Warrior",
    "Apache Warriors: Guardians of the Southwest",
    "Cochise: Apache Chief and Peacemaker",
    
    # Sioux / Lakota
    "Sitting Bull and the Battle of Little Bighorn",
    "Crazy Horse: Lakota War Leader and Legend",
    "The Ghost Dance: A Movement of Hope and Tragedy",
    "Red Cloud's War: The Only War America Lost",
    
    # Navajo
    "Navajo Code Talkers: Heroes of World War II",
    "The Long Walk: Navajo Tragedy and Survival",
    "Navajo Creation Story: The Four Worlds",
    
    # Other Tribes
    "Sacagawea: Guide of the Lewis and Clark Expedition",
    "Tecumseh: The Shawnee Warrior Who United Nations",
    "Chief Joseph and the Nez Perce Flight for Freedom",
    "Pocahontas: The True Story Beyond the Legend",
    "Squanto: The Native Who Saved the Pilgrims",
    
    # Wild West
    "Buffalo Soldiers: African American Heroes of the West",
    "The Real Cowboys: Life on the Frontier",
    "Outlaws of the Wild West: Jesse James to Billy the Kid",
    "The Oregon Trail: Journey to a New Life",
    "Gold Rush: How the West Was Won and Lost",
    
    # Cultural Stories
    "Native American Medicine: Healing Traditions",
    "The Buffalo: Sacred Animal of the Plains",
    "Totem Poles: Stories Carved in Wood",
    "Native American Star Knowledge: Astronomy of the Ancients",
    "The Pow Wow: Celebration of Native Culture",
    
    # Historical Events
    "Wounded Knee: The End of the Indian Wars",
    "The Sand Creek Massacre: A Dark Chapter",
    "The Indian Removal Act: Forced Migration",
    "Custer's Last Stand: Multiple Perspectives",
    "Native Americans in the Civil War",
]


# ============================================================
# BATCH PRODUCER DATABASE
# ============================================================

class BatchDatabase:
    """SQLite database for batch job management"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS video_jobs (
                job_id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                style TEXT DEFAULT 'documentary',
                duration_minutes INTEGER DEFAULT 5,
                status TEXT DEFAULT 'queued',
                progress_percent INTEGER DEFAULT 0,
                created_at TEXT,
                started_at TEXT,
                completed_at TEXT,
                video_path TEXT,
                thumbnail_path TEXT,
                youtube_id TEXT,
                error_message TEXT,
                metadata TEXT
            )
        ''')
        
        conn.execute('''
            CREATE TABLE IF NOT EXISTS batch_runs (
                run_id TEXT PRIMARY KEY,
                started_at TEXT,
                completed_at TEXT,
                total_jobs INTEGER,
                completed_jobs INTEGER,
                failed_jobs INTEGER,
                status TEXT
            )
        ''')
        
        conn.execute('CREATE INDEX IF NOT EXISTS idx_jobs_status ON video_jobs(status)')
        conn.commit()
        conn.close()
    
    def add_job(self, job: VideoJob) -> bool:
        """Add a new job to the queue"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute('''
                INSERT INTO video_jobs 
                (job_id, topic, style, duration_minutes, status, progress_percent, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                job.job_id, job.topic, job.style, job.duration_minutes,
                job.status.value, job.progress_percent, job.created_at
            ))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error adding job: {e}")
            return False
    
    def update_job(self, job: VideoJob):
        """Update job status"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('''
            UPDATE video_jobs SET
                status = ?,
                progress_percent = ?,
                started_at = ?,
                completed_at = ?,
                video_path = ?,
                thumbnail_path = ?,
                youtube_id = ?,
                error_message = ?
            WHERE job_id = ?
        ''', (
            job.status.value, job.progress_percent, job.started_at,
            job.completed_at, job.video_path, job.thumbnail_path,
            job.youtube_id, job.error_message, job.job_id
        ))
        conn.commit()
        conn.close()
    
    def get_queued_jobs(self, limit: int = 10) -> List[VideoJob]:
        """Get pending jobs"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute('''
            SELECT * FROM video_jobs 
            WHERE status = 'queued'
            ORDER BY created_at ASC
            LIMIT ?
        ''', (limit,))
        
        jobs = []
        for row in cursor.fetchall():
            jobs.append(VideoJob(
                job_id=row['job_id'],
                topic=row['topic'],
                style=row['style'],
                duration_minutes=row['duration_minutes'],
                status=VideoStatus(row['status']),
                progress_percent=row['progress_percent'],
                created_at=row['created_at'],
                started_at=row['started_at'],
                completed_at=row['completed_at'],
                video_path=row['video_path'],
                thumbnail_path=row['thumbnail_path'],
                youtube_id=row['youtube_id'],
                error_message=row['error_message']
            ))
        
        conn.close()
        return jobs
    
    def get_all_jobs(self) -> List[Dict]:
        """Get all jobs with status"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute('SELECT * FROM video_jobs ORDER BY created_at DESC')
        jobs = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jobs
    
    def get_statistics(self) -> Dict:
        """Get batch statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {
            'total': cursor.execute('SELECT COUNT(*) FROM video_jobs').fetchone()[0],
            'queued': cursor.execute("SELECT COUNT(*) FROM video_jobs WHERE status='queued'").fetchone()[0],
            'completed': cursor.execute("SELECT COUNT(*) FROM video_jobs WHERE status='completed'").fetchone()[0],
            'failed': cursor.execute("SELECT COUNT(*) FROM video_jobs WHERE status='failed'").fetchone()[0],
            'uploaded': cursor.execute("SELECT COUNT(*) FROM video_jobs WHERE status='uploaded'").fetchone()[0],
            'in_progress': cursor.execute(
                "SELECT COUNT(*) FROM video_jobs WHERE status NOT IN ('queued', 'completed', 'failed', 'uploaded')"
            ).fetchone()[0]
        }
        
        conn.close()
        return stats


# ============================================================
# BATCH VIDEO PRODUCER
# ============================================================

class BatchVideoProducer:
    """
    Automated batch video production system.
    
    Creates multiple videos overnight using parallel processing.
    """
    
    def __init__(self, output_dir: str = None):
        self.output_dir = Path(output_dir or os.getenv('DATA_DIR', r'G:\StoryDownloads')) / 'Batch_Videos'
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.db = BatchDatabase(str(self.output_dir / 'batch_jobs.db'))
        self.logger = self._setup_logging()
        
        # Production settings
        self.max_concurrent = int(os.getenv('MAX_CONCURRENT_VIDEOS', '2'))  # 2 videos at a time
        self.auto_upload = False
        
        self.logger.info("=" * 60)
        self.logger.info("BATCH VIDEO PRODUCER INITIALIZED")
        self.logger.info(f"Output directory: {self.output_dir}")
        self.logger.info(f"Max concurrent: {self.max_concurrent}")
        self.logger.info("=" * 60)
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging"""
        log_dir = self.output_dir / 'logs'
        log_dir.mkdir(exist_ok=True)
        
        logger = logging.getLogger("BatchProducer")
        logger.setLevel(logging.DEBUG)
        
        if not logger.handlers:
            fh = logging.FileHandler(
                log_dir / f"batch_{datetime.now():%Y%m%d_%H%M%S}.log",
                encoding='utf-8'
            )
            fh.setFormatter(logging.Formatter('%(asctime)s | %(levelname)-8s | %(message)s'))
            
            ch = logging.StreamHandler()
            ch.setLevel(logging.INFO)
            ch.setFormatter(logging.Formatter('%(asctime)s | %(message)s', '%H:%M:%S'))
            
            logger.addHandler(fh)
            logger.addHandler(ch)
        
        return logger
    
    def queue_topics(self, topics: List[str], style: str = "documentary",
                    duration: int = 5) -> List[str]:
        """Add multiple topics to the production queue"""
        job_ids = []
        
        for topic in topics:
            job_id = f"vid_{int(time.time()*1000)}_{len(job_ids)}"
            job = VideoJob(
                job_id=job_id,
                topic=topic,
                style=style,
                duration_minutes=duration
            )
            
            if self.db.add_job(job):
                job_ids.append(job_id)
                self.logger.info(f"Queued: {topic[:50]}...")
        
        self.logger.info(f"Added {len(job_ids)} videos to queue")
        return job_ids
    
    def queue_default_topics(self, count: int = 10) -> List[str]:
        """Queue default Native American topics"""
        topics = DEFAULT_NATIVE_AMERICAN_TOPICS[:count]
        return self.queue_topics(topics)
    
    async def _produce_single_video(self, job: VideoJob) -> bool:
        """Produce a single video"""
        try:
            # Update status
            job.status = VideoStatus.GENERATING_SCRIPT
            job.started_at = datetime.now().isoformat()
            job.progress_percent = 10
            self.db.update_job(job)
            
            self.logger.info(f"[{job.job_id}] Starting: {job.topic[:40]}...")
            
            # Create pipeline
            config = YouTubeStoryConfig()
            config.output_dir = str(self.output_dir / 'renders')
            pipeline = YouTubeStoryPipeline(config)
            
            # Track progress through pipeline phases
            job.status = VideoStatus.GENERATING_IMAGES
            job.progress_percent = 30
            self.db.update_job(job)
            
            # Run pipeline
            result = await pipeline.create_story_video(
                topic=job.topic,
                style=job.style,
                duration_minutes=job.duration_minutes,
                auto_upload=self.auto_upload
            )
            
            if result:
                job.status = VideoStatus.COMPLETED
                job.progress_percent = 100
                job.completed_at = datetime.now().isoformat()
                job.video_path = result if not result.startswith('http') else None
                job.youtube_id = result if result.startswith('http') or len(result) == 11 else None
                self.db.update_job(job)
                
                self.logger.info(f"[{job.job_id}] ✓ Completed: {job.topic[:40]}...")
                return True
            else:
                raise Exception("Pipeline returned no result")
                
        except Exception as e:
            job.status = VideoStatus.FAILED
            job.error_message = str(e)[:500]
            job.completed_at = datetime.now().isoformat()
            self.db.update_job(job)
            
            self.logger.error(f"[{job.job_id}] ✗ Failed: {e}")
            return False
    
    async def run_batch(self, max_videos: int = None) -> Dict:
        """
        Run batch video production.
        
        Args:
            max_videos: Maximum videos to produce (None = all queued)
            
        Returns:
            Production statistics
        """
        start_time = time.time()
        
        self.logger.info("=" * 60)
        self.logger.info("BATCH PRODUCTION STARTED")
        self.logger.info(f"Time: {datetime.now():%Y-%m-%d %H:%M:%S}")
        self.logger.info("=" * 60)
        
        # Get queued jobs
        jobs = self.db.get_queued_jobs(limit=max_videos or 1000)
        
        if not jobs:
            self.logger.info("No videos in queue")
            return {'completed': 0, 'failed': 0}
        
        self.logger.info(f"Processing {len(jobs)} videos...")
        
        completed = 0
        failed = 0
        
        # Process in batches based on concurrency
        for i in range(0, len(jobs), self.max_concurrent):
            batch = jobs[i:i + self.max_concurrent]
            
            self.logger.info(f"\n--- Batch {i//self.max_concurrent + 1} ({len(batch)} videos) ---")
            
            # Run concurrent production
            tasks = [self._produce_single_video(job) for job in batch]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in results:
                if result is True:
                    completed += 1
                else:
                    failed += 1
            
            # Brief pause between batches
            if i + self.max_concurrent < len(jobs):
                self.logger.info("Cooling down before next batch...")
                await asyncio.sleep(5)
        
        # Final statistics
        duration = time.time() - start_time
        
        stats = {
            'total_processed': len(jobs),
            'completed': completed,
            'failed': failed,
            'duration_seconds': round(duration, 1),
            'duration_formatted': str(timedelta(seconds=int(duration))),
            'average_per_video': round(duration / len(jobs), 1) if jobs else 0
        }
        
        self.logger.info("\n" + "=" * 60)
        self.logger.info("BATCH PRODUCTION COMPLETE")
        self.logger.info(f"Total: {stats['total_processed']} | Completed: {completed} | Failed: {failed}")
        self.logger.info(f"Duration: {stats['duration_formatted']}")
        self.logger.info(f"Average: {stats['average_per_video']}s per video")
        self.logger.info("=" * 60)
        
        # Save report
        report_path = self.output_dir / f"batch_report_{datetime.now():%Y%m%d_%H%M%S}.json"
        with open(report_path, 'w') as f:
            json.dump({
                'stats': stats,
                'jobs': self.db.get_all_jobs()
            }, f, indent=2)
        
        return stats
    
    def get_status(self) -> Dict:
        """Get current batch status"""
        return self.db.get_statistics()
    
    def list_queue(self) -> List[Dict]:
        """List all jobs in queue"""
        return self.db.get_all_jobs()


# ============================================================
# CLI INTERFACE
# ============================================================

async def main():
    """Main entry point"""
    
    parser = argparse.ArgumentParser(
        description='Batch Video Production System - Native American / Western Stories'
    )
    parser.add_argument('--count', type=int, default=10,
                       help='Number of videos to create (default: 10)')
    parser.add_argument('--topics', type=str,
                       help='Path to text file with topics (one per line)')
    parser.add_argument('--auto', action='store_true',
                       help='Use default Native American topics')
    parser.add_argument('--status', action='store_true',
                       help='Show queue status')
    parser.add_argument('--list', action='store_true',
                       help='List all jobs')
    parser.add_argument('--run', action='store_true',
                       help='Start batch production')
    parser.add_argument('--upload', action='store_true',
                       help='Auto-upload to YouTube')
    
    args = parser.parse_args()
    
    print("╔" + "═" * 58 + "╗")
    print("║" + " BATCH VIDEO PRODUCTION SYSTEM ".center(58) + "║")
    print("║" + " Native American / Western Stories ".center(58) + "║")
    print("╚" + "═" * 58 + "╝")
    print()
    
    producer = BatchVideoProducer()
    
    if args.upload:
        producer.auto_upload = True
    
    # Show status
    if args.status:
        stats = producer.get_status()
        print("Queue Status:")
        print(f"  Total:       {stats['total']}")
        print(f"  Queued:      {stats['queued']}")
        print(f"  In Progress: {stats['in_progress']}")
        print(f"  Completed:   {stats['completed']}")
        print(f"  Failed:      {stats['failed']}")
        print(f"  Uploaded:    {stats['uploaded']}")
        return
    
    # List jobs
    if args.list:
        jobs = producer.list_queue()
        print(f"\nAll Jobs ({len(jobs)}):")
        print("-" * 80)
        for job in jobs[:20]:  # Show first 20
            status_icon = {
                'queued': '⏳',
                'completed': '✓',
                'failed': '✗',
                'uploaded': '📤'
            }.get(job['status'], '🔄')
            print(f"  {status_icon} [{job['status']:12}] {job['topic'][:50]}...")
        if len(jobs) > 20:
            print(f"  ... and {len(jobs) - 20} more")
        return
    
    # Queue topics
    if args.topics:
        # Load from file
        with open(args.topics, 'r') as f:
            topics = [line.strip() for line in f if line.strip()]
        producer.queue_topics(topics)
    elif args.auto or args.count:
        # Use default topics
        producer.queue_default_topics(args.count)
    
    # Run production
    if args.run or args.auto:
        stats = await producer.run_batch()
        print(f"\n✓ Batch complete: {stats['completed']} videos created")
    else:
        stats = producer.get_status()
        print(f"\nVideos queued: {stats['queued']}")
        print("Run with --run to start production")


if __name__ == "__main__":
    asyncio.run(main())
