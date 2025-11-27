"""
================================================================================
YOUTUBE STORY CREATOR - AI-POWERED VIDEO PRODUCTION PIPELINE
================================================================================

COMPLETE END-TO-END AUTOMATED YOUTUBE VIDEO CREATION SYSTEM

PHASE 1: CONTENT GATHERING
- Stories, legends, folklore (text)
- Audio (narration, audiobooks, podcasts)
- Background music & ambient sounds
- Stock video clips & B-roll
- Images, artwork, photographs

PHASE 2: AI-POWERED GENERATION
- DALL-E 3: Scene images, thumbnails, artwork
- Sora: Video generation from text prompts
- OpenAI TTS: Professional narration
- AI Music Generation: Background scores

PHASE 3: VIDEO ASSEMBLY
- Scene-by-scene construction
- Audio mixing (narration + music + effects)
- Visual transitions & effects
- Subtitles/captions generation
- GPU-accelerated encoding (NVENC)

PHASE 4: YOUTUBE UPLOAD
- Auto-upload to channel
- SEO-optimized titles & descriptions
- Auto-generated thumbnails
- Chapters & timestamps
- Tags & metadata

================================================================================
"""

import os
import sys
import json
import asyncio
import aiohttp
import aiofiles
import hashlib
import time
import logging
import re
import subprocess
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any, Tuple
from collections import defaultdict
from enum import Enum

# Environment loading
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / '.env.local')


# ============================================================
# CONFIGURATION
# ============================================================

@dataclass
class YouTubeStoryConfig:
    """Configuration for YouTube Story Creator"""
    
    # === API Keys ===
    openai_key: str = field(default_factory=lambda: os.getenv('OPENAI_API_KEY', ''))
    anthropic_key: str = field(default_factory=lambda: os.getenv('ANTHROPIC_API_KEY', ''))
    google_key: str = field(default_factory=lambda: os.getenv('GOOGLE_GENERATIVE_AI_API_KEY', ''))
    huggingface_token: str = field(default_factory=lambda: os.getenv('HUGGINGFACE_TOKEN', ''))
    elevenlabs_key: str = field(default_factory=lambda: os.getenv('ELEVENLABS_API_KEY', ''))
    lmstudio_url: str = field(default_factory=lambda: os.getenv('LMSTUDIO_API_BASE_URL', 'http://192.168.0.3:1234'))
    
    # === YouTube API ===
    youtube_channel_id: str = field(default_factory=lambda: os.getenv('YOUTUBE_CHANNEL_ID', ''))
    youtube_client_id: str = field(default_factory=lambda: os.getenv('YOUTUBE_CLIENT_ID', ''))
    youtube_client_secret: str = field(default_factory=lambda: os.getenv('YOUTUBE_CLIENT_SECRET', ''))
    youtube_client_secrets_file: str = field(default_factory=lambda: os.getenv('YOUTUBE_CLIENT_SECRETS_FILE', ''))
    
    # === Video Settings ===
    video_resolution: str = field(default_factory=lambda: os.getenv('VIDEO_RESOLUTION', '1920x1080'))
    video_framerate: int = field(default_factory=lambda: int(os.getenv('VIDEO_FRAMERATE', '30')))
    video_bitrate: str = field(default_factory=lambda: os.getenv('VIDEO_BITRATE', '5M'))
    video_codec: str = field(default_factory=lambda: os.getenv('VIDEO_CODEC', 'h264_nvenc'))
    
    # === Image Settings ===
    image_model: str = field(default_factory=lambda: os.getenv('IMAGE_MODEL', 'dall-e-3'))
    image_size: str = field(default_factory=lambda: os.getenv('IMAGE_SIZE', '1792x1024'))
    image_quality: str = field(default_factory=lambda: os.getenv('IMAGE_QUALITY', 'hd'))
    
    # === Audio Settings ===
    tts_voice: str = "onyx"  # OpenAI TTS voice
    audio_sample_rate: int = 44100
    
    # === Directories ===
    base_dir: str = field(default_factory=lambda: os.getenv('DATA_DIR', r'G:\StoryDownloads'))
    output_dir: str = field(default_factory=lambda: os.getenv('OUTPUT_DIR', r'G:\StoryDownloads\YouTube_Videos'))
    
    def __post_init__(self):
        # Create directories
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        Path(self.output_dir, 'renders').mkdir(exist_ok=True)
        Path(self.output_dir, 'thumbnails').mkdir(exist_ok=True)
        Path(self.output_dir, 'audio').mkdir(exist_ok=True)
        Path(self.output_dir, 'images').mkdir(exist_ok=True)
        Path(self.output_dir, 'temp').mkdir(exist_ok=True)


class ContentType(Enum):
    """Types of content for video creation"""
    STORY_TEXT = "story_text"
    NARRATION_AUDIO = "narration_audio"
    BACKGROUND_MUSIC = "background_music"
    SOUND_EFFECTS = "sound_effects"
    SCENE_IMAGE = "scene_image"
    VIDEO_CLIP = "video_clip"
    THUMBNAIL = "thumbnail"


@dataclass
class StoryScene:
    """Represents a single scene in the video"""
    scene_number: int
    text: str
    duration_seconds: float = 10.0
    image_prompt: str = ""
    image_path: Optional[str] = None
    video_path: Optional[str] = None
    narration_path: Optional[str] = None
    background_music: Optional[str] = None
    sound_effects: List[str] = field(default_factory=list)
    transition: str = "fade"


@dataclass 
class VideoProject:
    """Complete video project"""
    project_id: str
    title: str
    description: str
    story_text: str
    scenes: List[StoryScene] = field(default_factory=list)
    thumbnail_path: Optional[str] = None
    final_video_path: Optional[str] = None
    youtube_video_id: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    category: str = "Education"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict:
        return {
            'project_id': self.project_id,
            'title': self.title,
            'description': self.description,
            'scenes': len(self.scenes),
            'thumbnail': self.thumbnail_path,
            'final_video': self.final_video_path,
            'youtube_id': self.youtube_video_id,
            'tags': self.tags,
            'created_at': self.created_at
        }


# ============================================================
# AI CONTENT GENERATORS
# ============================================================

class AIContentGenerator:
    """Generates content using various AI APIs"""
    
    def __init__(self, config: YouTubeStoryConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
    
    async def generate_story_script(self, topic: str, style: str = "documentary",
                                    duration_minutes: int = 10) -> Dict:
        """Generate a complete story script using AI"""
        
        prompt = f"""Create a compelling {duration_minutes}-minute video script about: {topic}

Style: {style}
Format: Documentary/Educational YouTube video

Requirements:
1. Hook in first 30 seconds
2. Clear narrative structure
3. Emotional engagement
4. Educational value
5. Call to action at end

Output as JSON:
{{
    "title": "Engaging YouTube title",
    "description": "SEO-optimized description",
    "tags": ["tag1", "tag2", ...],
    "scenes": [
        {{
            "scene_number": 1,
            "text": "Narration text for this scene",
            "duration_seconds": 15,
            "image_prompt": "Detailed DALL-E prompt for visual",
            "mood": "dramatic/peaceful/exciting"
        }},
        ...
    ],
    "thumbnail_prompt": "Eye-catching thumbnail description"
}}"""

        # Try LM Studio first (local, unlimited)
        script = await self._call_lmstudio(prompt)
        
        if not script:
            # Fallback to OpenAI
            script = await self._call_openai_chat(prompt)
        
        if script:
            try:
                # Parse JSON from response
                json_match = re.search(r'\{[\s\S]*\}', script)
                if json_match:
                    return json.loads(json_match.group())
            except json.JSONDecodeError as e:
                self.logger.warning(f"Failed to parse script JSON: {e}")
        
        return {}
    
    async def _call_lmstudio(self, prompt: str) -> Optional[str]:
        """Call local LM Studio"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.config.lmstudio_url}/v1/chat/completions"
                payload = {
                    "model": "local-model",
                    "messages": [
                        {"role": "system", "content": "You are a professional video scriptwriter and storyteller."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 4000
                }
                
                async with session.post(url, json=payload, timeout=120) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content']
        except Exception as e:
            self.logger.debug(f"LM Studio error: {e}")
        return None
    
    async def _call_openai_chat(self, prompt: str) -> Optional[str]:
        """Call OpenAI Chat API"""
        if not self.config.openai_key:
            return None
        
        try:
            async with aiohttp.ClientSession() as session:
                url = "https://api.openai.com/v1/chat/completions"
                headers = {"Authorization": f"Bearer {self.config.openai_key}"}
                payload = {
                    "model": "gpt-4-turbo-preview",
                    "messages": [
                        {"role": "system", "content": "You are a professional video scriptwriter."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 4000
                }
                
                async with session.post(url, json=payload, headers=headers, timeout=120) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content']
        except Exception as e:
            self.logger.debug(f"OpenAI error: {e}")
        return None
    
    async def generate_image(self, prompt: str, 
                            size: str = "1792x1024",
                            style: str = "vivid") -> Optional[str]:
        """Generate image using DALL-E 3"""
        if not self.config.openai_key:
            self.logger.warning("No OpenAI key for image generation")
            return None
        
        try:
            async with aiohttp.ClientSession() as session:
                url = "https://api.openai.com/v1/images/generations"
                headers = {"Authorization": f"Bearer {self.config.openai_key}"}
                payload = {
                    "model": "dall-e-3",
                    "prompt": prompt,
                    "n": 1,
                    "size": size,
                    "quality": self.config.image_quality,
                    "style": style
                }
                
                async with session.post(url, json=payload, headers=headers, timeout=120) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        image_url = data['data'][0]['url']
                        
                        # Download image
                        async with session.get(image_url) as img_resp:
                            if img_resp.status == 200:
                                filename = f"scene_{hashlib.md5(prompt.encode()).hexdigest()[:8]}.png"
                                filepath = Path(self.config.output_dir) / 'images' / filename
                                
                                async with aiofiles.open(filepath, 'wb') as f:
                                    await f.write(await img_resp.read())
                                
                                self.logger.info(f"Generated image: {filename}")
                                return str(filepath)
                    else:
                        error = await resp.text()
                        self.logger.warning(f"DALL-E error: {error}")
        except Exception as e:
            self.logger.error(f"Image generation error: {e}")
        
        return None
    
    async def generate_narration(self, text: str, 
                                 voice: str = "onyx") -> Optional[str]:
        """Generate narration audio using OpenAI TTS"""
        if not self.config.openai_key:
            return None
        
        try:
            async with aiohttp.ClientSession() as session:
                url = "https://api.openai.com/v1/audio/speech"
                headers = {"Authorization": f"Bearer {self.config.openai_key}"}
                payload = {
                    "model": "tts-1-hd",
                    "input": text,
                    "voice": voice,
                    "response_format": "mp3"
                }
                
                async with session.post(url, json=payload, headers=headers, timeout=120) as resp:
                    if resp.status == 200:
                        filename = f"narration_{hashlib.md5(text[:50].encode()).hexdigest()[:8]}.mp3"
                        filepath = Path(self.config.output_dir) / 'audio' / filename
                        
                        async with aiofiles.open(filepath, 'wb') as f:
                            await f.write(await resp.read())
                        
                        self.logger.info(f"Generated narration: {filename}")
                        return str(filepath)
        except Exception as e:
            self.logger.error(f"TTS error: {e}")
        
        return None
    
    async def generate_video_sora(self, prompt: str,
                                  duration: int = 5) -> Optional[str]:
        """Generate video using Sora (when available)"""
        # Sora API not publicly available yet
        # Placeholder for future integration
        self.logger.info(f"Sora video generation requested: {prompt[:50]}...")
        return None


# ============================================================
# CONTENT GATHERER - FREE RESOURCES
# ============================================================

class ContentGatherer:
    """Gathers free-to-use content from various sources"""
    
    def __init__(self, config: YouTubeStoryConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        
        # Free music sources
        self.music_sources = [
            "https://freemusicarchive.org/api/search",
            "https://archive.org/advancedsearch.php"
        ]
    
    async def search_background_music(self, mood: str, 
                                       duration: int = 300) -> List[Dict]:
        """Search for royalty-free background music"""
        results = []
        
        # Map moods to search terms
        mood_keywords = {
            'dramatic': 'cinematic dramatic orchestral',
            'peaceful': 'ambient calm meditation',
            'exciting': 'action adventure epic',
            'mysterious': 'suspense mystery dark',
            'happy': 'upbeat cheerful positive',
            'sad': 'emotional melancholic piano',
            'native': 'native american flute tribal'
        }
        
        keywords = mood_keywords.get(mood.lower(), mood)
        
        try:
            async with aiohttp.ClientSession() as session:
                # Internet Archive music search
                url = (
                    f"https://archive.org/advancedsearch.php?"
                    f"q={keywords.replace(' ', '+')}+AND+mediatype:audio"
                    f"+AND+licenseurl:*creativecommons*"
                    f"&fl=identifier,title,creator,licenseurl"
                    f"&rows=20&output=json"
                )
                
                async with session.get(url, timeout=30) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for doc in data.get('response', {}).get('docs', []):
                            results.append({
                                'id': doc.get('identifier'),
                                'title': doc.get('title', 'Unknown'),
                                'creator': doc.get('creator', 'Unknown'),
                                'license': doc.get('licenseurl', ''),
                                'url': f"https://archive.org/download/{doc.get('identifier')}"
                            })
        except Exception as e:
            self.logger.debug(f"Music search error: {e}")
        
        return results
    
    async def search_sound_effects(self, category: str) -> List[Dict]:
        """Search for royalty-free sound effects"""
        results = []
        
        try:
            async with aiohttp.ClientSession() as session:
                # Freesound API (requires API key, but has free tier)
                # Using Internet Archive as fallback
                url = (
                    f"https://archive.org/advancedsearch.php?"
                    f"q={category}+sound+effect+AND+mediatype:audio"
                    f"&fl=identifier,title,creator&rows=10&output=json"
                )
                
                async with session.get(url, timeout=30) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for doc in data.get('response', {}).get('docs', []):
                            results.append({
                                'id': doc.get('identifier'),
                                'title': doc.get('title', 'Unknown'),
                                'url': f"https://archive.org/download/{doc.get('identifier')}"
                            })
        except Exception as e:
            self.logger.debug(f"SFX search error: {e}")
        
        return results
    
    async def search_stock_footage(self, keywords: str) -> List[Dict]:
        """Search for royalty-free stock footage"""
        results = []
        
        try:
            async with aiohttp.ClientSession() as session:
                # Internet Archive video collections
                url = (
                    f"https://archive.org/advancedsearch.php?"
                    f"q={keywords.replace(' ', '+')}+AND+mediatype:movies"
                    f"+AND+licenseurl:*creativecommons*"
                    f"&fl=identifier,title,creator,description"
                    f"&rows=20&output=json"
                )
                
                async with session.get(url, timeout=30) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for doc in data.get('response', {}).get('docs', []):
                            results.append({
                                'id': doc.get('identifier'),
                                'title': doc.get('title', 'Unknown'),
                                'description': doc.get('description', '')[:200] if doc.get('description') else '',
                                'url': f"https://archive.org/details/{doc.get('identifier')}"
                            })
        except Exception as e:
            self.logger.debug(f"Stock footage search error: {e}")
        
        return results
    
    async def download_content(self, url: str, 
                               output_path: str) -> bool:
        """Download content from URL"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=300) as resp:
                    if resp.status == 200:
                        async with aiofiles.open(output_path, 'wb') as f:
                            async for chunk in resp.content.iter_chunked(65536):
                                await f.write(chunk)
                        return True
        except Exception as e:
            self.logger.debug(f"Download error: {e}")
        return False


# ============================================================
# VIDEO ASSEMBLER - FFMPEG
# ============================================================

class VideoAssembler:
    """Assembles video from components using FFmpeg"""
    
    def __init__(self, config: YouTubeStoryConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.temp_dir = Path(config.output_dir) / 'temp'
    
    def _get_ffmpeg_path(self) -> str:
        """Get FFmpeg executable path"""
        # Check common locations
        paths = [
            'ffmpeg',  # System PATH
            r'C:\ffmpeg\bin\ffmpeg.exe',
            r'C:\Program Files\ffmpeg\bin\ffmpeg.exe',
        ]
        
        for path in paths:
            if shutil.which(path):
                return path
        
        return 'ffmpeg'  # Hope it's in PATH
    
    async def create_scene_video(self, scene: StoryScene,
                                  output_path: str) -> bool:
        """Create video for a single scene"""
        ffmpeg = self._get_ffmpeg_path()
        
        # Use image + narration to create scene video
        if not scene.image_path:
            self.logger.warning(f"Scene {scene.scene_number} has no image")
            return False
        
        try:
            # Build FFmpeg command
            cmd = [
                ffmpeg, '-y',
                '-loop', '1',
                '-i', scene.image_path,
                '-t', str(scene.duration_seconds),
            ]
            
            # Add narration if exists
            if scene.narration_path and Path(scene.narration_path).exists():
                cmd.extend(['-i', scene.narration_path])
            
            # Video encoding settings
            width, height = self.config.video_resolution.split('x')
            cmd.extend([
                '-vf', f'scale={width}:{height}:force_original_aspect_ratio=decrease,'
                       f'pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,format=yuv420p',
                '-c:v', self.config.video_codec,
                '-b:v', self.config.video_bitrate,
                '-r', str(self.config.video_framerate),
            ])
            
            # Audio settings
            if scene.narration_path:
                cmd.extend(['-c:a', 'aac', '-b:a', '192k'])
            
            cmd.append(output_path)
            
            # Run FFmpeg
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                self.logger.info(f"Created scene video: {output_path}")
                return True
            else:
                self.logger.error(f"FFmpeg error: {stderr.decode()[:500]}")
                return False
                
        except Exception as e:
            self.logger.error(f"Scene video creation error: {e}")
            return False
    
    async def concatenate_scenes(self, scene_videos: List[str],
                                  output_path: str,
                                  background_music: Optional[str] = None) -> bool:
        """Concatenate scene videos into final video"""
        if not scene_videos:
            self.logger.error("No scene videos to concatenate")
            return False
        
        ffmpeg = self._get_ffmpeg_path()
        
        try:
            # Create concat file
            concat_file = self.temp_dir / 'concat_list.txt'
            with open(concat_file, 'w') as f:
                for video in scene_videos:
                    f.write(f"file '{video}'\n")
            
            # Build FFmpeg command
            cmd = [
                ffmpeg, '-y',
                '-f', 'concat',
                '-safe', '0',
                '-i', str(concat_file),
            ]
            
            # Add background music if provided
            if background_music and Path(background_music).exists():
                cmd.extend([
                    '-i', background_music,
                    '-filter_complex', '[0:a][1:a]amix=inputs=2:duration=first:dropout_transition=3[a]',
                    '-map', '0:v',
                    '-map', '[a]'
                ])
            else:
                cmd.extend(['-c', 'copy'])
            
            cmd.append(output_path)
            
            # Run FFmpeg
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                self.logger.info(f"Created final video: {output_path}")
                return True
            else:
                self.logger.error(f"Concat error: {stderr.decode()[:500]}")
                return False
                
        except Exception as e:
            self.logger.error(f"Concatenation error: {e}")
            return False
    
    async def add_subtitles(self, video_path: str,
                            subtitles: List[Tuple[float, float, str]],
                            output_path: str) -> bool:
        """Add subtitles to video"""
        # Create SRT file
        srt_path = self.temp_dir / 'subtitles.srt'
        
        with open(srt_path, 'w', encoding='utf-8') as f:
            for i, (start, end, text) in enumerate(subtitles, 1):
                start_str = self._seconds_to_srt_time(start)
                end_str = self._seconds_to_srt_time(end)
                f.write(f"{i}\n{start_str} --> {end_str}\n{text}\n\n")
        
        ffmpeg = self._get_ffmpeg_path()
        
        try:
            cmd = [
                ffmpeg, '-y',
                '-i', video_path,
                '-vf', f"subtitles='{srt_path}'",
                '-c:a', 'copy',
                output_path
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            await process.communicate()
            return process.returncode == 0
            
        except Exception as e:
            self.logger.error(f"Subtitle error: {e}")
            return False
    
    def _seconds_to_srt_time(self, seconds: float) -> str:
        """Convert seconds to SRT timestamp format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


# ============================================================
# YOUTUBE UPLOADER
# ============================================================

class YouTubeUploader:
    """Handles YouTube video uploads"""
    
    def __init__(self, config: YouTubeStoryConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.credentials_file = Path(__file__).parent.parent / config.youtube_client_secrets_file
        self.token_file = Path(__file__).parent.parent / 'youtube_token.json'
    
    async def authenticate(self) -> bool:
        """Authenticate with YouTube API"""
        try:
            # Check if google-auth libraries are available
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            
            SCOPES = ['https://www.googleapis.com/auth/youtube.upload']
            
            creds = None
            
            # Load existing token
            if self.token_file.exists():
                creds = Credentials.from_authorized_user_file(str(self.token_file), SCOPES)
            
            # Refresh or get new credentials
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not self.credentials_file.exists():
                        self.logger.error(f"Client secrets file not found: {self.credentials_file}")
                        return False
                    
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(self.credentials_file), SCOPES
                    )
                    creds = flow.run_local_server(port=0)
                
                # Save credentials
                with open(self.token_file, 'w') as token:
                    token.write(creds.to_json())
            
            self._credentials = creds
            self.logger.info("YouTube authentication successful")
            return True
            
        except ImportError:
            self.logger.error("Google API libraries not installed. Run: pip install google-auth-oauthlib google-api-python-client")
            return False
        except Exception as e:
            self.logger.error(f"Authentication error: {e}")
            return False
    
    async def upload_video(self, project: VideoProject) -> Optional[str]:
        """Upload video to YouTube"""
        if not project.final_video_path or not Path(project.final_video_path).exists():
            self.logger.error("No video file to upload")
            return None
        
        try:
            from googleapiclient.discovery import build
            from googleapiclient.http import MediaFileUpload
            
            if not hasattr(self, '_credentials'):
                if not await self.authenticate():
                    return None
            
            # Build YouTube service
            youtube = build('youtube', 'v3', credentials=self._credentials)
            
            # Prepare video metadata
            body = {
                'snippet': {
                    'title': project.title[:100],  # Max 100 chars
                    'description': project.description[:5000],  # Max 5000 chars
                    'tags': project.tags[:500],  # Max 500 chars total
                    'categoryId': '27',  # Education
                    'defaultLanguage': 'en',
                    'defaultAudioLanguage': 'en'
                },
                'status': {
                    'privacyStatus': 'private',  # Start as private for review
                    'selfDeclaredMadeForKids': False
                }
            }
            
            # Create media upload
            media = MediaFileUpload(
                project.final_video_path,
                mimetype='video/mp4',
                resumable=True,
                chunksize=256*1024
            )
            
            # Upload
            request = youtube.videos().insert(
                part='snippet,status',
                body=body,
                media_body=media
            )
            
            response = None
            self.logger.info(f"Starting upload: {project.title}")
            
            while response is None:
                status, response = request.next_chunk()
                if status:
                    self.logger.info(f"Upload progress: {int(status.progress() * 100)}%")
            
            video_id = response['id']
            self.logger.info(f"Upload complete! Video ID: {video_id}")
            self.logger.info(f"URL: https://youtube.com/watch?v={video_id}")
            
            # Upload thumbnail if available
            if project.thumbnail_path and Path(project.thumbnail_path).exists():
                await self._upload_thumbnail(youtube, video_id, project.thumbnail_path)
            
            return video_id
            
        except Exception as e:
            self.logger.error(f"Upload error: {e}")
            return None
    
    async def _upload_thumbnail(self, youtube, video_id: str, 
                                thumbnail_path: str) -> bool:
        """Upload custom thumbnail"""
        try:
            from googleapiclient.http import MediaFileUpload
            
            media = MediaFileUpload(thumbnail_path, mimetype='image/png')
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=media
            ).execute()
            
            self.logger.info(f"Thumbnail uploaded for video: {video_id}")
            return True
        except Exception as e:
            self.logger.warning(f"Thumbnail upload error: {e}")
            return False


# ============================================================
# MAIN PIPELINE ORCHESTRATOR
# ============================================================

class YouTubeStoryPipeline:
    """
    Complete end-to-end pipeline for YouTube video story creation.
    
    Usage:
        pipeline = YouTubeStoryPipeline()
        video_id = await pipeline.create_story_video(
            topic="Apache Warriors: Legends of the Southwest",
            style="documentary"
        )
    """
    
    def __init__(self, config: Optional[YouTubeStoryConfig] = None):
        self.config = config or YouTubeStoryConfig()
        self.logger = self._setup_logging()
        
        # Initialize components
        self.ai_generator = AIContentGenerator(self.config, self.logger)
        self.content_gatherer = ContentGatherer(self.config, self.logger)
        self.video_assembler = VideoAssembler(self.config, self.logger)
        self.youtube_uploader = YouTubeUploader(self.config, self.logger)
        
        self.logger.info("=" * 60)
        self.logger.info("YOUTUBE STORY CREATOR PIPELINE INITIALIZED")
        self.logger.info("=" * 60)
    
    def _setup_logging(self) -> logging.Logger:
        """Configure logging"""
        log_dir = Path(self.config.output_dir) / 'logs'
        log_dir.mkdir(parents=True, exist_ok=True)
        
        logger = logging.getLogger("YouTubeStoryPipeline")
        logger.setLevel(logging.DEBUG)
        
        if not logger.handlers:
            # File handler
            fh = logging.FileHandler(
                log_dir / f"pipeline_{datetime.now():%Y%m%d_%H%M%S}.log",
                encoding='utf-8'
            )
            fh.setLevel(logging.DEBUG)
            fh.setFormatter(logging.Formatter('%(asctime)s | %(levelname)-8s | %(message)s'))
            
            # Console handler
            ch = logging.StreamHandler()
            ch.setLevel(logging.INFO)
            ch.setFormatter(logging.Formatter('%(asctime)s | %(levelname)-8s | %(message)s', '%H:%M:%S'))
            
            logger.addHandler(fh)
            logger.addHandler(ch)
        
        return logger
    
    async def create_story_video(self, topic: str,
                                  style: str = "documentary",
                                  duration_minutes: int = 10,
                                  auto_upload: bool = False) -> Optional[str]:
        """
        Create a complete YouTube video from a topic.
        
        Args:
            topic: Story topic (e.g., "Cherokee Trail of Tears")
            style: Video style (documentary, storytelling, educational)
            duration_minutes: Target video length
            auto_upload: Whether to upload to YouTube automatically
            
        Returns:
            YouTube video ID if uploaded, or local file path
        """
        
        project_id = f"story_{hashlib.md5(topic.encode()).hexdigest()[:8]}_{int(time.time())}"
        
        self.logger.info("=" * 60)
        self.logger.info(f"CREATING VIDEO: {topic}")
        self.logger.info(f"Style: {style} | Duration: {duration_minutes} min")
        self.logger.info("=" * 60)
        
        # === PHASE 1: SCRIPT GENERATION ===
        self.logger.info("\n[PHASE 1] Generating script with AI...")
        
        script = await self.ai_generator.generate_story_script(
            topic=topic,
            style=style,
            duration_minutes=duration_minutes
        )
        
        if not script or 'scenes' not in script:
            self.logger.error("Failed to generate script")
            return None
        
        self.logger.info(f"  Title: {script.get('title', 'Untitled')}")
        self.logger.info(f"  Scenes: {len(script.get('scenes', []))}")
        
        # Create project
        project = VideoProject(
            project_id=project_id,
            title=script.get('title', topic),
            description=script.get('description', ''),
            story_text=topic,
            tags=script.get('tags', []),
            scenes=[]
        )
        
        # === PHASE 2: CONTENT GENERATION ===
        self.logger.info("\n[PHASE 2] Generating content...")
        
        for scene_data in script.get('scenes', []):
            scene = StoryScene(
                scene_number=scene_data.get('scene_number', 0),
                text=scene_data.get('text', ''),
                duration_seconds=scene_data.get('duration_seconds', 15),
                image_prompt=scene_data.get('image_prompt', '')
            )
            
            # Generate image for scene
            self.logger.info(f"  Scene {scene.scene_number}: Generating image...")
            scene.image_path = await self.ai_generator.generate_image(
                prompt=scene.image_prompt or f"Cinematic scene: {scene.text[:100]}",
                size="1792x1024"
            )
            
            # Generate narration
            self.logger.info(f"  Scene {scene.scene_number}: Generating narration...")
            scene.narration_path = await self.ai_generator.generate_narration(
                text=scene.text,
                voice=self.config.tts_voice
            )
            
            # Get actual audio duration
            if scene.narration_path:
                try:
                    import mutagen.mp3
                    audio = mutagen.mp3.MP3(scene.narration_path)
                    scene.duration_seconds = audio.info.length + 1  # Add 1s buffer
                except:
                    pass
            
            project.scenes.append(scene)
            
            # Rate limiting
            await asyncio.sleep(1)
        
        # Generate thumbnail
        self.logger.info("  Generating thumbnail...")
        thumbnail_prompt = script.get('thumbnail_prompt', f"Eye-catching YouTube thumbnail for: {topic}")
        project.thumbnail_path = await self.ai_generator.generate_image(
            prompt=thumbnail_prompt,
            size="1792x1024",
            style="vivid"
        )
        
        # === PHASE 3: GATHER BACKGROUND CONTENT ===
        self.logger.info("\n[PHASE 3] Gathering background music...")
        
        music_results = await self.content_gatherer.search_background_music(
            mood=script.get('scenes', [{}])[0].get('mood', 'dramatic'),
            duration=duration_minutes * 60
        )
        
        if music_results:
            self.logger.info(f"  Found {len(music_results)} music tracks")
            # Download first suitable track
            music_url = music_results[0].get('url')
            if music_url:
                music_path = Path(self.config.output_dir) / 'audio' / f'bg_music_{project_id}.mp3'
                # Note: Would need to resolve actual audio file URL from archive.org
        
        # === PHASE 4: VIDEO ASSEMBLY ===
        self.logger.info("\n[PHASE 4] Assembling video...")
        
        scene_videos = []
        for i, scene in enumerate(project.scenes):
            scene_video_path = str(Path(self.config.output_dir) / 'temp' / f'{project_id}_scene_{i}.mp4')
            
            success = await self.video_assembler.create_scene_video(
                scene=scene,
                output_path=scene_video_path
            )
            
            if success:
                scene_videos.append(scene_video_path)
        
        if not scene_videos:
            self.logger.error("No scene videos created")
            return None
        
        # Concatenate all scenes
        final_path = str(Path(self.config.output_dir) / 'renders' / f'{project_id}_final.mp4')
        
        success = await self.video_assembler.concatenate_scenes(
            scene_videos=scene_videos,
            output_path=final_path
        )
        
        if not success:
            self.logger.error("Failed to create final video")
            return None
        
        project.final_video_path = final_path
        
        # === PHASE 5: YOUTUBE UPLOAD ===
        if auto_upload:
            self.logger.info("\n[PHASE 5] Uploading to YouTube...")
            
            video_id = await self.youtube_uploader.upload_video(project)
            
            if video_id:
                project.youtube_video_id = video_id
                self.logger.info(f"  SUCCESS! Video uploaded: https://youtube.com/watch?v={video_id}")
        
        # === SAVE PROJECT METADATA ===
        metadata_path = Path(self.config.output_dir) / 'renders' / f'{project_id}_metadata.json'
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(project.to_dict(), f, indent=2)
        
        # === CLEANUP TEMP FILES ===
        for video in scene_videos:
            try:
                Path(video).unlink()
            except:
                pass
        
        self.logger.info("\n" + "=" * 60)
        self.logger.info("PIPELINE COMPLETE!")
        self.logger.info(f"  Final video: {project.final_video_path}")
        if project.youtube_video_id:
            self.logger.info(f"  YouTube URL: https://youtube.com/watch?v={project.youtube_video_id}")
        self.logger.info("=" * 60)
        
        return project.youtube_video_id or project.final_video_path


# ============================================================
# CLI ENTRY POINT
# ============================================================

async def main():
    """Main entry point"""
    
    print("╔" + "═" * 58 + "╗")
    print("║" + " YOUTUBE STORY CREATOR ".center(58) + "║")
    print("║" + " AI-Powered Video Production Pipeline ".center(58) + "║")
    print("║" + " Default Theme: Native American / Western ".center(58) + "║")
    print("╚" + "═" * 58 + "╝")
    print()
    
    # Load defaults from environment
    default_topic = os.getenv(
        'DEFAULT_DEMO_TOPIC',
        'The Legend of the Cherokee Rose: A Story of the Trail of Tears'
    )
    default_style = os.getenv('DEFAULT_VIDEO_STYLE', 'documentary')
    
    # Example Native American / Western story topics
    native_american_topics = [
        "The Legend of the Cherokee Rose: A Story of the Trail of Tears",
        "Apache Warriors: Guardians of the Southwest",
        "Sitting Bull and the Battle of Little Bighorn",
        "Navajo Code Talkers: Heroes of World War II",
        "The Ghost Dance: A Movement of Hope",
        "Sacagawea: Guide of the Lewis and Clark Expedition",
        "Geronimo: The Last Apache Warrior",
        "The Trail Where They Cried: Cherokee Removal",
        "Buffalo Soldiers and the Wild West",
        "Crazy Horse: Lakota War Leader"
    ]
    
    print("Available Native American / Western Topics:")
    for i, topic in enumerate(native_american_topics, 1):
        print(f"  {i}. {topic}")
    print()
    
    # Use default topic
    topic = default_topic
    print(f"Creating video: {topic}")
    print(f"Style: {default_style}")
    print()
    
    # Create pipeline
    pipeline = YouTubeStoryPipeline()
    
    result = await pipeline.create_story_video(
        topic=topic,
        style=default_style,
        duration_minutes=5,
        auto_upload=False  # Set to True to auto-upload
    )
    
    if result:
        print(f"\n✓ Video created: {result}")
    else:
        print("\n✗ Video creation failed")


if __name__ == "__main__":
    asyncio.run(main())
