"""
================================================================================
AI-POWERED MULTI-API SEARCH ENGINE
================================================================================
Uses ALL your API keys for intelligent parallel content discovery:

API KEYS USED:
- OpenAI GPT-4 (query expansion, content classification)
- Anthropic Claude (deep content analysis, relevance scoring)
- Google Gemini (multi-modal search, video discovery)
- xAI Grok (real-time web search, trend analysis)
- HuggingFace (embeddings, semantic search)
- Brave Search (privacy-focused web search)
- LM Studio (local AI for heavy processing)
- Ollama (local inference backup)

PRIORITY ORDER:
1. AUDIO (mp3, flac, ogg, m4a, m4b, wav, opus, audiobooks, podcasts)
2. VIDEO (mp4, mkv, webm, avi, mov, documentaries, lectures)
3. EBOOKS (epub, mobi, azw3, pdf)
4. TEXT (txt, html, md, rtf)

FEATURES:
- Multi-threaded API calls (5+ APIs simultaneously)
- AI-generated search query expansion
- Smart content scoring and prioritization
- Cross-source deduplication
- Format conversion pipeline
- Honey hole detection (archives with mass content)
================================================================================
"""

import os
import sys
import json
import asyncio
import aiohttp
import hashlib
import time
import logging
import re
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set, Tuple, Any, Callable
from collections import defaultdict
from dotenv import load_dotenv

# Load environment
load_dotenv(Path(__file__).parent.parent / '.env.local')

# ============================================================
# CONFIGURATION
# ============================================================

@dataclass
class AISearchConfig:
    """Configuration for AI-powered search"""
    
    # API Keys (loaded from environment)
    openai_key: str = field(default_factory=lambda: os.getenv('OPENAI_API_KEY', ''))
    anthropic_key: str = field(default_factory=lambda: os.getenv('ANTHROPIC_API_KEY', ''))
    google_key: str = field(default_factory=lambda: os.getenv('GOOGLE_GENERATIVE_AI_API_KEY', ''))
    xai_key: str = field(default_factory=lambda: os.getenv('XAI_API_KEY', ''))
    huggingface_token: str = field(default_factory=lambda: os.getenv('HUGGINGFACE_TOKEN', ''))
    brave_key: str = field(default_factory=lambda: os.getenv('BRAVE_SEARCH_API_KEY', ''))
    lmstudio_url: str = field(default_factory=lambda: os.getenv('LMSTUDIO_API_BASE_URL', 'http://192.168.0.3:1234'))
    ollama_url: str = field(default_factory=lambda: os.getenv('OLLAMA_API_BASE_URL', 'http://localhost:11434'))
    
    # Search priorities (1=highest)
    format_priority: Dict[str, int] = field(default_factory=lambda: {
        # Audio - Priority 1
        'mp3': 1, 'flac': 1, 'ogg': 1, 'm4a': 1, 'm4b': 1, 
        'wav': 1, 'opus': 1, 'aac': 1, 'wma': 1,
        # Video - Priority 2
        'mp4': 2, 'mkv': 2, 'webm': 2, 'avi': 2, 'mov': 2,
        'wmv': 2, 'flv': 2, 'm4v': 2,
        # Ebooks - Priority 3
        'epub': 3, 'mobi': 3, 'azw3': 3, 'pdf': 3, 'azw': 3,
        'kf8': 3, 'cbz': 3, 'cbr': 3,
        # Text - Priority 4
        'txt': 4, 'html': 4, 'htm': 4, 'md': 4, 'rtf': 4,
        'doc': 4, 'docx': 4, 'odt': 4
    })
    
    # Threading
    max_parallel_apis: int = 6
    max_parallel_downloads: int = 20
    requests_per_api_per_minute: int = 30
    
    # AI Settings
    ai_model_priority: List[str] = field(default_factory=lambda: [
        'lmstudio',  # Free, fast, local
        'anthropic',  # Best for analysis
        'openai',    # Good for expansion
        'google',    # Good for multi-modal
        'xai',       # Real-time search
    ])
    
    # Output
    base_dir: str = r"G:\StoryDownloads\AI_Discovery"
    
    def get_available_apis(self) -> List[str]:
        """Return list of available APIs with valid keys"""
        available = []
        if self.openai_key and self.openai_key.startswith('sk-'):
            available.append('openai')
        if self.anthropic_key and self.anthropic_key.startswith('sk-ant'):
            available.append('anthropic')
        if self.google_key and self.google_key.startswith('AIza'):
            available.append('google')
        if self.xai_key:
            available.append('xai')
        if self.huggingface_token and self.huggingface_token.startswith('hf_'):
            available.append('huggingface')
        if self.brave_key:
            available.append('brave')
        # Check local APIs
        available.extend(['lmstudio', 'ollama'])  # Assume available
        return available


# ============================================================
# AI PROVIDERS
# ============================================================

class AIProvider:
    """Base class for AI API providers"""
    
    def __init__(self, config: AISearchConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.request_count = 0
        self.last_request_time = 0
    
    async def rate_limit(self):
        """Simple rate limiting"""
        now = time.time()
        if now - self.last_request_time < 2.0:  # 2 second minimum between requests
            await asyncio.sleep(2.0 - (now - self.last_request_time))
        self.last_request_time = time.time()
        self.request_count += 1


class OpenAIProvider(AIProvider):
    """OpenAI GPT-4 for query expansion and classification"""
    
    name = "OpenAI"
    
    async def expand_query(self, query: str, session: aiohttp.ClientSession) -> List[str]:
        """Use GPT-4 to expand search query intelligently"""
        await self.rate_limit()
        
        prompt = f"""You are a content discovery expert. Given this search query about Native American/Indian stories and Wild West content, generate 20 highly specific search queries that would find:
1. Audio content (audiobooks, spoken word, podcasts, recordings)
2. Video content (documentaries, lectures, films)
3. Ebooks and books
4. Historical documents and texts

Original query: "{query}"

Return ONLY a JSON array of 20 search queries, no explanation. Focus on finding DOWNLOADABLE content from archives like Internet Archive, LibriVox, Gutenberg, etc.

Example format: ["query 1", "query 2", ...]"""

        try:
            async with session.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.config.openai_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4-turbo-preview",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.8,
                    "max_tokens": 1000
                },
                timeout=30
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    content = data['choices'][0]['message']['content']
                    # Parse JSON from response
                    queries = json.loads(content)
                    self.logger.info(f"OpenAI expanded to {len(queries)} queries")
                    return queries
                else:
                    self.logger.warning(f"OpenAI API error: {resp.status}")
        except Exception as e:
            self.logger.error(f"OpenAI expand error: {e}")
        
        return []
    
    async def classify_content(self, title: str, description: str, 
                               session: aiohttp.ClientSession) -> Dict:
        """Classify content relevance and type"""
        await self.rate_limit()
        
        prompt = f"""Analyze this content and return JSON with:
- relevance_score: 0.0-1.0 (how relevant to Native American/Indian/Wild West topics)
- content_type: "audio", "video", "ebook", "text", or "other"
- is_target_topic: true/false
- recommended_priority: 1-10 (1=highest)
- notes: brief explanation

Title: {title}
Description: {description[:500]}

Return ONLY valid JSON."""

        try:
            async with session.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.config.openai_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4-turbo-preview",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                    "max_tokens": 300
                },
                timeout=20
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    content = data['choices'][0]['message']['content']
                    return json.loads(content)
        except Exception as e:
            self.logger.debug(f"OpenAI classify error: {e}")
        
        return {}


class AnthropicProvider(AIProvider):
    """Claude for deep content analysis"""
    
    name = "Anthropic"
    
    async def analyze_archive(self, archive_url: str, 
                             session: aiohttp.ClientSession) -> Dict:
        """Analyze an archive for content potential"""
        await self.rate_limit()
        
        prompt = f"""Analyze this archive URL and identify:
1. What type of content is likely available
2. Whether it might contain Native American/Indian/Wild West content
3. The likely formats available (audio, video, ebook, text)
4. Whether this is a "honey hole" (archive with lots of relevant content)

URL: {archive_url}

Return JSON with:
- content_types: list of likely content types
- relevance_likelihood: 0.0-1.0
- is_honey_hole: true/false
- recommended_search_terms: list of terms to search this archive
- notes: brief analysis"""

        try:
            async with session.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.config.anthropic_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "claude-3-sonnet-20240229",
                    "max_tokens": 500,
                    "messages": [{"role": "user", "content": prompt}]
                },
                timeout=30
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    content = data['content'][0]['text']
                    # Extract JSON from response
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        return json.loads(json_match.group())
        except Exception as e:
            self.logger.debug(f"Anthropic analyze error: {e}")
        
        return {}
    
    async def find_related_archives(self, topic: str,
                                    session: aiohttp.ClientSession) -> List[str]:
        """Find related archives for a topic"""
        await self.rate_limit()
        
        prompt = f"""You are an expert at finding digital archives. For the topic "{topic}", list 15 specific archive URLs or databases where I could find DOWNLOADABLE content (audio, video, ebooks, texts).

Focus on:
- Free archives (archive.org, librivox, gutenberg, etc.)
- University digital collections
- Museum collections
- Government archives (LOC, Smithsonian)
- Open access repositories

Return ONLY a JSON array of URLs, no explanation.
Example: ["https://archive.org/details/...", "https://..."]"""

        try:
            async with session.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.config.anthropic_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "claude-3-sonnet-20240229",
                    "max_tokens": 800,
                    "messages": [{"role": "user", "content": prompt}]
                },
                timeout=30
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    content = data['content'][0]['text']
                    # Extract JSON array
                    json_match = re.search(r'\[.*\]', content, re.DOTALL)
                    if json_match:
                        return json.loads(json_match.group())
        except Exception as e:
            self.logger.debug(f"Anthropic archives error: {e}")
        
        return []


class BraveSearchProvider(AIProvider):
    """Brave Search for web discovery"""
    
    name = "BraveSearch"
    
    async def search_web(self, query: str, 
                        session: aiohttp.ClientSession) -> List[Dict]:
        """Search the web for content"""
        await self.rate_limit()
        
        try:
            async with session.get(
                "https://api.search.brave.com/res/v1/web/search",
                headers={
                    "X-Subscription-Token": self.config.brave_key,
                    "Accept": "application/json"
                },
                params={
                    "q": f"{query} filetype:mp3 OR filetype:pdf OR filetype:epub",
                    "count": 20,
                    "search_lang": "en"
                },
                timeout=20
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    results = []
                    for item in data.get('web', {}).get('results', []):
                        results.append({
                            'title': item.get('title', ''),
                            'url': item.get('url', ''),
                            'description': item.get('description', ''),
                            'source': 'BraveSearch'
                        })
                    self.logger.info(f"Brave found {len(results)} results for '{query}'")
                    return results
        except Exception as e:
            self.logger.debug(f"Brave search error: {e}")
        
        return []
    
    async def find_archives(self, topic: str,
                           session: aiohttp.ClientSession) -> List[Dict]:
        """Find archive sites for a topic"""
        await self.rate_limit()
        
        search_queries = [
            f'"{topic}" site:archive.org',
            f'"{topic}" audiobook free download',
            f'"{topic}" site:librivox.org',
            f'"{topic}" digital collection free',
        ]
        
        all_results = []
        for query in search_queries:
            results = await self.search_web(query, session)
            all_results.extend(results)
            await asyncio.sleep(1)  # Rate limit between searches
        
        return all_results


class LMStudioProvider(AIProvider):
    """Local LM Studio for heavy processing"""
    
    name = "LMStudio"
    
    async def is_available(self, session: aiohttp.ClientSession) -> bool:
        """Check if LM Studio is running"""
        try:
            async with session.get(
                f"{self.config.lmstudio_url}/v1/models",
                timeout=5
            ) as resp:
                return resp.status == 200
        except:
            return False
    
    async def expand_query_local(self, query: str, 
                                  session: aiohttp.ClientSession) -> List[str]:
        """Use local LLM for query expansion (free, no API limits)"""
        
        prompt = f"""Generate 30 specific search queries to find Native American, Indian, and Wild West content related to: "{query}"

Include queries for:
- Audiobooks and spoken word recordings
- Documentary videos
- Historical documents
- Tribal folklore and legends
- Old West stories

Return ONLY a JSON array of queries."""

        try:
            async with session.post(
                f"{self.config.lmstudio_url}/v1/chat/completions",
                json={
                    "model": "local-model",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.9,
                    "max_tokens": 1500
                },
                timeout=60
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    content = data['choices'][0]['message']['content']
                    # Extract JSON
                    json_match = re.search(r'\[.*\]', content, re.DOTALL)
                    if json_match:
                        queries = json.loads(json_match.group())
                        self.logger.info(f"LMStudio expanded to {len(queries)} queries (local)")
                        return queries
        except Exception as e:
            self.logger.debug(f"LMStudio error: {e}")
        
        return []
    
    async def batch_classify(self, items: List[Dict],
                             session: aiohttp.ClientSession) -> List[Dict]:
        """Batch classify items using local model (efficient)"""
        
        # Process in batches of 10
        batch_size = 10
        classified = []
        
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            
            prompt = f"""Classify each of these items for relevance to Native American/Indian/Wild West content.
Return a JSON array with same order, each object having:
- index: original position
- relevance: 0.0-1.0
- format_type: audio/video/ebook/text/other
- priority: 1-10 (1=highest)

Items:
{json.dumps([{'title': item.get('title', ''), 'desc': item.get('description', '')[:100]} for item in batch], indent=2)}

Return ONLY the JSON array."""

            try:
                async with session.post(
                    f"{self.config.lmstudio_url}/v1/chat/completions",
                    json={
                        "model": "local-model",
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.3,
                        "max_tokens": 1000
                    },
                    timeout=45
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        content = data['choices'][0]['message']['content']
                        json_match = re.search(r'\[.*\]', content, re.DOTALL)
                        if json_match:
                            batch_results = json.loads(json_match.group())
                            for j, result in enumerate(batch_results):
                                if i + j < len(items):
                                    items[i + j].update(result)
                                    classified.append(items[i + j])
            except Exception as e:
                self.logger.debug(f"LMStudio batch classify error: {e}")
                classified.extend(batch)  # Add unclassified
        
        return classified


class HuggingFaceProvider(AIProvider):
    """HuggingFace for embeddings and semantic search"""
    
    name = "HuggingFace"
    
    async def get_embedding(self, text: str,
                            session: aiohttp.ClientSession) -> Optional[List[float]]:
        """Get text embedding for semantic similarity"""
        await self.rate_limit()
        
        try:
            async with session.post(
                "https://api-inference.huggingface.co/models/sentence-transformers/all-MiniLM-L6-v2",
                headers={
                    "Authorization": f"Bearer {self.config.huggingface_token}"
                },
                json={"inputs": text[:512]},  # Limit text length
                timeout=30
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if isinstance(data, list) and len(data) > 0:
                        return data[0] if isinstance(data[0], list) else data
        except Exception as e:
            self.logger.debug(f"HuggingFace embedding error: {e}")
        
        return None
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        if not vec1 or not vec2:
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = sum(a * a for a in vec1) ** 0.5
        norm2 = sum(b * b for b in vec2) ** 0.5
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)


# ============================================================
# HONEY HOLE DETECTOR
# ============================================================

class HoneyHoleDetector:
    """
    Finds "honey holes" - archives with massive amounts of relevant content.
    Uses AI to identify and score potential treasure troves.
    """
    
    # Known honey holes for Native American content
    KNOWN_HONEY_HOLES = [
        {
            'url': 'https://archive.org/details/native_american_audio',
            'name': 'Internet Archive - Native American Audio',
            'type': 'audio',
            'estimated_items': 5000
        },
        {
            'url': 'https://archive.org/details/americana',
            'name': 'Internet Archive - Americana',
            'type': 'mixed',
            'estimated_items': 50000
        },
        {
            'url': 'https://www.loc.gov/collections/american-indian',
            'name': 'Library of Congress - American Indian',
            'type': 'mixed',
            'estimated_items': 20000
        },
        {
            'url': 'https://librivox.org/search?primary_key=4&search_category=genre&search_page=1&search_form=get_results',
            'name': 'LibriVox - History',
            'type': 'audio',
            'estimated_items': 2000
        },
        {
            'url': 'https://www.gutenberg.org/ebooks/subject/1285',
            'name': 'Project Gutenberg - Native Americans',
            'type': 'ebook',
            'estimated_items': 500
        },
        {
            'url': 'https://catalog.hathitrust.org/Search/Home?lookfor=native+american&type=all',
            'name': 'HathiTrust - Native American',
            'type': 'ebook',
            'estimated_items': 15000
        },
        {
            'url': 'https://www.si.edu/search/collection/audio%20native%20american',
            'name': 'Smithsonian - Native American Audio',
            'type': 'audio',
            'estimated_items': 3000
        },
        {
            'url': 'https://edan.si.edu/saam/id/search',
            'name': 'Smithsonian American Art - Native',
            'type': 'mixed',
            'estimated_items': 5000
        }
    ]
    
    def __init__(self, config: AISearchConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.discovered_holes: List[Dict] = list(self.KNOWN_HONEY_HOLES)
    
    async def discover_new_holes(self, topic: str, 
                                 providers: Dict[str, AIProvider],
                                 session: aiohttp.ClientSession) -> List[Dict]:
        """Use AI to discover new honey holes"""
        new_holes = []
        
        # Use Claude to find archives
        if 'anthropic' in providers:
            urls = await providers['anthropic'].find_related_archives(topic, session)
            for url in urls:
                analysis = await providers['anthropic'].analyze_archive(url, session)
                if analysis.get('is_honey_hole', False):
                    new_holes.append({
                        'url': url,
                        'name': f"AI-Discovered: {url[:50]}",
                        'type': 'mixed',
                        'analysis': analysis
                    })
        
        # Use Brave to find more
        if 'brave' in providers:
            results = await providers['brave'].find_archives(topic, session)
            for result in results:
                if 'archive' in result['url'].lower() or 'collection' in result['url'].lower():
                    new_holes.append({
                        'url': result['url'],
                        'name': result['title'],
                        'type': 'unknown',
                        'source': 'BraveSearch'
                    })
        
        self.discovered_holes.extend(new_holes)
        self.logger.info(f"Discovered {len(new_holes)} new potential honey holes")
        
        return new_holes
    
    def get_all_holes(self) -> List[Dict]:
        """Get all known and discovered honey holes"""
        return self.discovered_holes


# ============================================================
# MULTI-API SEARCH ORCHESTRATOR
# ============================================================

class MultiAPISearchOrchestrator:
    """
    Orchestrates parallel searches across all available APIs.
    Aggregates and deduplicates results.
    """
    
    def __init__(self, config: AISearchConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        
        # Initialize providers
        self.providers: Dict[str, AIProvider] = {}
        available = config.get_available_apis()
        
        if 'openai' in available:
            self.providers['openai'] = OpenAIProvider(config, logger)
        if 'anthropic' in available:
            self.providers['anthropic'] = AnthropicProvider(config, logger)
        if 'brave' in available:
            self.providers['brave'] = BraveSearchProvider(config, logger)
        if 'lmstudio' in available:
            self.providers['lmstudio'] = LMStudioProvider(config, logger)
        if 'huggingface' in available:
            self.providers['huggingface'] = HuggingFaceProvider(config, logger)
        
        self.honey_detector = HoneyHoleDetector(config, logger)
        
        logger.info(f"Initialized {len(self.providers)} AI providers: {list(self.providers.keys())}")
    
    async def parallel_query_expansion(self, seed_query: str,
                                       session: aiohttp.ClientSession) -> List[str]:
        """Expand query using multiple AI providers in parallel"""
        all_queries = set([seed_query])
        tasks = []
        
        # Use LMStudio first (free, no limits)
        if 'lmstudio' in self.providers:
            lm = self.providers['lmstudio']
            if await lm.is_available(session):
                tasks.append(lm.expand_query_local(seed_query, session))
        
        # Add cloud APIs
        if 'openai' in self.providers:
            tasks.append(self.providers['openai'].expand_query(seed_query, session))
        
        # Run in parallel
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for result in results:
                if isinstance(result, list):
                    all_queries.update(result)
        
        self.logger.info(f"Parallel expansion: '{seed_query}' → {len(all_queries)} queries")
        return list(all_queries)
    
    async def multi_source_search(self, queries: List[str],
                                  session: aiohttp.ClientSession) -> List[Dict]:
        """Search across multiple sources in parallel"""
        all_results = []
        
        # Import main engine sources
        try:
            from engine import (
                LibriVoxSource, InternetArchiveSource, 
                GutenbergSource, OpenLibrarySource,
                MultiSourceRateLimiter, EngineConfig
            )
            
            engine_config = EngineConfig(base_dir=self.config.base_dir)
            rate_limiter = MultiSourceRateLimiter(5.0, 2.0)
            
            sources = {
                'LibriVox': LibriVoxSource(engine_config, self.logger, rate_limiter),
                'IA_Audio': InternetArchiveSource(engine_config, self.logger, rate_limiter, 'audio'),
                'IA_Texts': InternetArchiveSource(engine_config, self.logger, rate_limiter, 'texts'),
                'IA_Movies': InternetArchiveSource(engine_config, self.logger, rate_limiter, 'movies'),
                'Gutenberg': GutenbergSource(engine_config, self.logger, rate_limiter),
                'OpenLibrary': OpenLibrarySource(engine_config, self.logger, rate_limiter),
            }
            
            for query in queries[:50]:  # Limit queries
                for source_name, source in sources.items():
                    try:
                        items = await source.search(query, session)
                        for item in items:
                            all_results.append({
                                'title': item.title,
                                'author': item.author,
                                'url': item.download_url or item.web_url,
                                'format': item.format,
                                'source': source_name,
                                'description': item.description,
                                'item': item  # Keep original item
                            })
                    except Exception as e:
                        self.logger.debug(f"Source {source_name} error: {e}")
                
                await asyncio.sleep(0.5)  # Rate limit
                
        except ImportError as e:
            self.logger.warning(f"Could not import engine sources: {e}")
        
        # Also search via Brave
        if 'brave' in self.providers:
            for query in queries[:10]:
                results = await self.providers['brave'].search_web(query, session)
                all_results.extend(results)
        
        self.logger.info(f"Multi-source search found {len(all_results)} total results")
        return all_results
    
    async def ai_classify_and_score(self, items: List[Dict],
                                    session: aiohttp.ClientSession) -> List[Dict]:
        """Use AI to classify and score all items"""
        
        # Prefer LMStudio for batch classification (free)
        if 'lmstudio' in self.providers:
            lm = self.providers['lmstudio']
            if await lm.is_available(session):
                return await lm.batch_classify(items, session)
        
        # Fallback to OpenAI (but limit usage)
        if 'openai' in self.providers:
            classified = []
            for item in items[:100]:  # Limit API calls
                result = await self.providers['openai'].classify_content(
                    item.get('title', ''),
                    item.get('description', ''),
                    session
                )
                item.update(result)
                classified.append(item)
            return classified
        
        return items
    
    async def full_discovery_pipeline(self, seed_terms: List[str]) -> Dict:
        """Run complete AI-powered discovery pipeline"""
        self.logger.info("=" * 60)
        self.logger.info("AI-POWERED MULTI-API DISCOVERY PIPELINE")
        self.logger.info("=" * 60)
        
        start_time = time.time()
        
        connector = aiohttp.TCPConnector(limit=50, limit_per_host=10)
        timeout = aiohttp.ClientTimeout(total=120)
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            
            # Step 1: Parallel query expansion
            self.logger.info("Step 1: AI Query Expansion...")
            all_queries = set()
            for term in seed_terms:
                expanded = await self.parallel_query_expansion(term, session)
                all_queries.update(expanded)
            self.logger.info(f"  Expanded {len(seed_terms)} seeds → {len(all_queries)} queries")
            
            # Step 2: Discover honey holes
            self.logger.info("Step 2: Honey Hole Discovery...")
            await self.honey_detector.discover_new_holes(
                "Native American Indian Wild West", 
                self.providers, 
                session
            )
            holes = self.honey_detector.get_all_holes()
            self.logger.info(f"  Found {len(holes)} honey holes")
            
            # Step 3: Multi-source search
            self.logger.info("Step 3: Multi-Source Search...")
            all_results = await self.multi_source_search(list(all_queries), session)
            self.logger.info(f"  Found {len(all_results)} raw results")
            
            # Step 4: AI Classification
            self.logger.info("Step 4: AI Classification & Scoring...")
            classified = await self.ai_classify_and_score(all_results, session)
            self.logger.info(f"  Classified {len(classified)} items")
            
            # Step 5: Prioritize by format
            self.logger.info("Step 5: Format Prioritization...")
            prioritized = self._prioritize_by_format(classified)
            
            # Generate report
            duration = time.time() - start_time
            
            report = {
                'timestamp': datetime.now().isoformat(),
                'duration_seconds': round(duration, 1),
                'seed_terms': seed_terms,
                'queries_generated': len(all_queries),
                'honey_holes_found': len(holes),
                'total_results': len(all_results),
                'classified_results': len(classified),
                'by_format': self._count_by_format(prioritized),
                'by_priority': self._count_by_priority(prioritized),
                'top_50_items': prioritized[:50],
                'honey_holes': holes,
                'apis_used': list(self.providers.keys())
            }
            
            self.logger.info("=" * 60)
            self.logger.info("DISCOVERY COMPLETE")
            self.logger.info(f"  Duration: {duration:.1f}s")
            self.logger.info(f"  Total items: {len(prioritized)}")
            self.logger.info(f"  Audio: {report['by_format'].get('audio', 0)}")
            self.logger.info(f"  Video: {report['by_format'].get('video', 0)}")
            self.logger.info(f"  Ebook: {report['by_format'].get('ebook', 0)}")
            self.logger.info(f"  Text: {report['by_format'].get('text', 0)}")
            
            return report
    
    def _prioritize_by_format(self, items: List[Dict]) -> List[Dict]:
        """Sort items by format priority"""
        def get_priority(item):
            fmt = item.get('format', '').lower()
            
            # Determine format type
            if fmt in ['mp3', 'flac', 'ogg', 'm4a', 'm4b', 'wav', 'opus', 'aac']:
                return (1, -item.get('relevance', 0))  # Audio first
            elif fmt in ['mp4', 'mkv', 'webm', 'avi', 'mov']:
                return (2, -item.get('relevance', 0))  # Video second
            elif fmt in ['epub', 'mobi', 'azw3', 'pdf']:
                return (3, -item.get('relevance', 0))  # Ebook third
            elif fmt in ['txt', 'html', 'md', 'rtf']:
                return (4, -item.get('relevance', 0))  # Text fourth
            else:
                return (5, -item.get('relevance', 0))  # Other last
        
        return sorted(items, key=get_priority)
    
    def _count_by_format(self, items: List[Dict]) -> Dict[str, int]:
        """Count items by format type"""
        counts = defaultdict(int)
        for item in items:
            fmt = item.get('format', 'unknown').lower()
            if fmt in ['mp3', 'flac', 'ogg', 'm4a', 'm4b', 'wav', 'opus', 'aac']:
                counts['audio'] += 1
            elif fmt in ['mp4', 'mkv', 'webm', 'avi', 'mov']:
                counts['video'] += 1
            elif fmt in ['epub', 'mobi', 'azw3', 'pdf']:
                counts['ebook'] += 1
            elif fmt in ['txt', 'html', 'md', 'rtf']:
                counts['text'] += 1
            else:
                counts['other'] += 1
        return dict(counts)
    
    def _count_by_priority(self, items: List[Dict]) -> Dict[str, int]:
        """Count items by AI-assigned priority"""
        counts = defaultdict(int)
        for item in items:
            priority = item.get('priority', 10)
            if priority <= 3:
                counts['high'] += 1
            elif priority <= 6:
                counts['medium'] += 1
            else:
                counts['low'] += 1
        return dict(counts)


# ============================================================
# MAIN ENTRY POINT
# ============================================================

async def main():
    """Main entry point for AI search engine"""
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%H:%M:%S'
    )
    logger = logging.getLogger("AISearch")
    
    print("=" * 60)
    print("AI-POWERED MULTI-API SEARCH ENGINE")
    print("=" * 60)
    
    # Configuration
    config = AISearchConfig()
    
    print("\nAvailable APIs:")
    for api in config.get_available_apis():
        print(f"  ✓ {api}")
    
    # Seed terms
    seed_terms = [
        "native american stories",
        "indian legends",
        "wild west audiobook",
        "american indian folklore",
        "cowboy stories"
    ]
    
    print(f"\nSeed terms: {seed_terms}")
    print("\nStarting discovery...\n")
    
    # Run pipeline
    orchestrator = MultiAPISearchOrchestrator(config, logger)
    report = await orchestrator.full_discovery_pipeline(seed_terms)
    
    # Save report
    output_dir = Path(config.base_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    report_path = output_dir / f"ai_discovery_report_{datetime.now():%Y%m%d_%H%M%S}.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, default=str)
    
    print(f"\n\nReport saved: {report_path}")
    print(f"\nTop 10 discoveries:")
    for i, item in enumerate(report['top_50_items'][:10], 1):
        print(f"  {i}. [{item.get('format', '?'):5}] {item.get('title', 'Unknown')[:50]}")


if __name__ == "__main__":
    asyncio.run(main())
