@echo off
setlocal EnableDelayedExpansion

echo ============================================================
echo  ULTIMATE CONTENT DISCOVERY ENGINE v3.0
echo  AI-Powered Multi-API Search System
echo ============================================================
echo.

cd /d "%~dp0"

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+
    pause
    exit /b 1
)

echo [INFO] Python found: 
python --version
echo.

REM Menu
echo ============ VIDEO PRODUCTION ============
echo   1. YOUTUBE STORY CREATOR (Single video)
echo   2. BATCH VIDEO PRODUCER (10-50 videos overnight)
echo   3. WEB DASHBOARD (Real-time monitoring)
echo   4. YOUTUBE SCHEDULER (Auto-publish)
echo.
echo ============ CLOUD AI FEATURES ===========
echo   5. CLOUD VIDEO GENERATOR (Sora 2 + Veo 3.1)
echo   6. TRIBAL VOICE STUDIO (Chief/Elder voices)
echo   7. REALTIME VOICE SESSION (Live storytelling)
echo.
echo ============ CONTENT DISCOVERY ===========
echo   8. AI SEARCH ENGINE (Multi-API search)
echo   9. STANDARD ENGINE (Local sources)
echo   A. MASTER ORCHESTRATOR (All combined)
echo.
echo ============ UTILITIES ===================
echo   B. ASSET LIBRARY (Manage media files)
echo   C. INSTALL DEPENDENCIES
echo   0. EXIT
echo.
set /p choice="Enter choice (0-9,A-C): "

if "%choice%"=="1" goto youtube
if "%choice%"=="2" goto batch
if "%choice%"=="3" goto dashboard
if "%choice%"=="4" goto scheduler
if "%choice%"=="5" goto cloud_video
if "%choice%"=="6" goto tribal_voice
if "%choice%"=="7" goto realtime_voice
if "%choice%"=="8" goto ai_search
if "%choice%"=="9" goto standard
if /i "%choice%"=="A" goto master
if /i "%choice%"=="B" goto assets
if /i "%choice%"=="C" goto install
if "%choice%"=="0" goto end
goto end

:youtube
echo.
echo ============================================================
echo  YOUTUBE STORY CREATOR - AI VIDEO PRODUCTION
echo  Theme: NATIVE AMERICAN / WESTERN (Default)
echo ============================================================
echo.
echo  This creates complete YouTube videos automatically:
echo.
echo    PHASE 1: AI Script Generation (GPT-4/LM Studio)
echo    PHASE 2: Image Generation (DALL-E 3)
echo    PHASE 3: Narration (OpenAI TTS)
echo    PHASE 4: Background Music (Free sources)
echo    PHASE 5: Video Assembly (FFmpeg + GPU)
echo    PHASE 6: YouTube Upload (OAuth 2.0)
echo.
echo  Example Topics:
echo    - Cherokee Rose: Trail of Tears
echo    - Apache Warriors of the Southwest
echo    - Sitting Bull and Little Bighorn
echo    - Geronimo: Last Apache Warrior
echo    - Wild West Cowboys and Outlaws
echo.
echo  Required: OpenAI API key, FFmpeg installed
echo.
set /p topic="Enter story topic (or press Enter for Cherokee Rose): "
if "%topic%"=="" set topic=The Legend of the Cherokee Rose: A Story of the Trail of Tears

echo.
echo  Creating video about: %topic%
echo  Starting in 3 seconds...
timeout /t 3 /nobreak >nul

python youtube_story_creator.py

echo.
echo [COMPLETE] YouTube video creation finished.
pause
goto end

:batch
echo.
echo ============================================================
echo  BATCH VIDEO PRODUCER - OVERNIGHT PRODUCTION
echo  Theme: NATIVE AMERICAN / WESTERN (Default)
echo ============================================================
echo.
echo  Creates 10-50 videos automatically overnight!
echo  Uses parallel processing with your RTX 3090 Ti + RTX 3060
echo.
echo  Options:
echo    1. Queue 10 videos (quick run)
echo    2. Queue 25 videos (medium)
echo    3. Queue 50 videos (full overnight)
echo    4. View queue status
echo.
set /p batch_choice="Enter choice (1-4): "

if "%batch_choice%"=="1" python batch_video_producer.py --count 10 --auto --run
if "%batch_choice%"=="2" python batch_video_producer.py --count 25 --auto --run
if "%batch_choice%"=="3" python batch_video_producer.py --count 50 --auto --run
if "%batch_choice%"=="4" python batch_video_producer.py --status

echo.
pause
goto end

:dashboard
echo.
echo ============================================================
echo  WEB DASHBOARD - REAL-TIME MONITORING
echo ============================================================
echo.
echo  Beautiful web interface for:
echo    - Video production progress
echo    - Queue management
echo    - Collection statistics
echo    - One-click YouTube upload
echo.
echo  Opening dashboard at: http://localhost:5050
echo  Press Ctrl+C to stop the server
echo.

python web_dashboard.py

pause
goto end

:scheduler
echo.
echo ============================================================
echo  YOUTUBE AUTO-SCHEDULER
echo ============================================================
echo.
echo  Options:
echo    1. Show optimal publishing times
echo    2. List scheduled videos
echo    3. Schedule batch of videos
echo    4. Start scheduler daemon
echo    5. Show statistics
echo.
set /p sched_choice="Enter choice (1-5): "

if "%sched_choice%"=="1" python youtube_scheduler.py --optimal 10
if "%sched_choice%"=="2" python youtube_scheduler.py --list
if "%sched_choice%"=="3" (
    set /p vid_dir="Enter video directory path: "
    python youtube_scheduler.py --batch "%vid_dir%" --series "Native American Stories"
)
if "%sched_choice%"=="4" python youtube_scheduler.py --start
if "%sched_choice%"=="5" python youtube_scheduler.py --stats

echo.
pause
goto end

:cloud_video
echo.
echo ============================================================
echo  CLOUD AI VIDEO GENERATOR - SORA 2 + VEO 3.1
echo  Theme: NATIVE AMERICAN / WESTERN (Deep Chief Voices)
echo ============================================================
echo.
echo  OpenAI Sora 2 Features:
echo    - Text-to-video generation (up to 20 seconds)
echo    - Image-to-video animation
echo    - Video extension/continuation
echo    - Native audio generation
echo.
echo  Google Veo 3.1 Features:
echo    - Reference image guidance (up to 3 images)
echo    - Scene extension for longer videos (1+ minutes)
echo    - First/last frame control
echo    - Character consistency across shots
echo.
echo  Options:
echo    1. Generate video with Sora 2
echo    2. Generate video with Veo 3.1
echo    3. Extend existing video
echo    4. Create with reference images
echo    5. Generate transition between frames
echo.
set /p cloud_choice="Enter choice (1-5): "

if "%cloud_choice%"=="1" (
    set /p scene_prompt="Describe the scene: "
    python -c "import asyncio; from cloud_ai_features import SoraVideoGenerator; asyncio.run(SoraVideoGenerator().generate_video('%scene_prompt%'))"
)
if "%cloud_choice%"=="2" (
    set /p scene_prompt="Describe the scene: "
    python -c "import asyncio; from cloud_ai_features import VeoVideoGenerator; asyncio.run(VeoVideoGenerator().generate_video('%scene_prompt%'))"
)
if "%cloud_choice%"=="3" (
    set /p vid_path="Path to video to extend: "
    set /p cont_prompt="Describe the continuation: "
    python -c "import asyncio; from cloud_ai_features import VeoVideoGenerator; asyncio.run(VeoVideoGenerator().extend_scene('%vid_path%', '%cont_prompt%'))"
)
if "%cloud_choice%"=="4" (
    set /p ref_images="Reference image paths (comma separated): "
    set /p scene_prompt="Describe the scene: "
    python -c "import asyncio; from cloud_ai_features import VeoVideoGenerator; asyncio.run(VeoVideoGenerator().generate_with_ingredients('%scene_prompt%', '%ref_images%'.split(',')))"
)
if "%cloud_choice%"=="5" (
    set /p first_frame="Path to first frame: "
    set /p last_frame="Path to last frame: "
    set /p trans_prompt="Describe the transition: "
    python -c "import asyncio; from cloud_ai_features import VeoVideoGenerator; asyncio.run(VeoVideoGenerator().generate_transition('%first_frame%', '%last_frame%', '%trans_prompt%'))"
)

echo.
pause
goto end

:tribal_voice
echo.
echo ============================================================
echo  TRIBAL VOICE STUDIO - NATIVE AMERICAN NARRATION
echo  Authentic Chief/Elder Voices with Tribal Accents
echo ============================================================
echo.
echo  Voice Profiles Available:
echo    CHIEFS/ELDERS:
echo      1. Chief Elder     - Deep baritone, slow cadence
echo      2. Medicine Man    - Mystical, reverent tone
echo      3. War Chief       - Strong, commanding
echo      4. Tribal Elder    - Wise, measured speech
echo.
echo    WARRIORS:
echo      5. Apache Warrior  - Fierce, determined
echo      6. Sioux Brave     - Proud, dignified
echo      7. Comanche Scout  - Quiet, observant
echo.
echo    STORYTELLERS:
echo      8. Cherokee Storyteller - Warm, engaging
echo      9. Navajo Narrator     - Rhythmic, poetic
echo     10. Lakota Historian    - Reverent, historical
echo.
echo    FEMALE VOICES:
echo     11. Wise Grandmother    - Gentle, knowing
echo     12. Medicine Woman      - Spiritual, calming
echo.
set /p voice_choice="Select voice profile (1-12): "
set /p tribe_choice="Select tribe (cherokee/sioux/apache/navajo/lakota/comanche): "
set /p story_text="Enter text to narrate (or 'demo' for example): "

if "%story_text%"=="demo" set story_text=Long ago, before the white man came to these lands, our people lived in harmony with the mountains and rivers. The elders would gather around the sacred fire to share the wisdom of our ancestors.

python -c "
import asyncio
from cloud_ai_features import TribalVoiceSynthesizer, TribalVoiceConfig, VoiceProfile

profiles = {
    '1': VoiceProfile.CHIEF_ELDER, '2': VoiceProfile.MEDICINE_MAN,
    '3': VoiceProfile.WAR_CHIEF, '4': VoiceProfile.TRIBAL_ELDER,
    '5': VoiceProfile.APACHE_WARRIOR, '6': VoiceProfile.SIOUX_BRAVE,
    '7': VoiceProfile.COMANCHE_SCOUT, '8': VoiceProfile.CHEROKEE_STORYTELLER,
    '9': VoiceProfile.NAVAJO_NARRATOR, '10': VoiceProfile.LAKOTA_HISTORIAN,
    '11': VoiceProfile.WISE_GRANDMOTHER, '12': VoiceProfile.MEDICINE_WOMAN
}

config = TribalVoiceConfig(
    profile=profiles.get('%voice_choice%', VoiceProfile.CHIEF_ELDER),
    tribe='%tribe_choice%',
    dialect_strength=0.7,
    speech_pace=0.85,
    broken_english_level=0.4
)

synth = TribalVoiceSynthesizer()
result = asyncio.run(synth.synthesize('%story_text%', config, 'G:/output/audio/tribal_narration.mp3'))
print(f'Audio saved to: {result}')
"

echo.
pause
goto end

:realtime_voice
echo.
echo ============================================================
echo  REALTIME VOICE SESSION - LIVE STORYTELLING
echo  Interactive AI Storytelling with Tribal Elder
echo ============================================================
echo.
echo  Start a live voice session with a tribal elder AI.
echo  You can speak and the elder will respond in real-time.
echo.
echo  Requirements:
echo    - Microphone connected
echo    - OpenAI API key with Realtime API access
echo.
echo  Select tribal elder to converse with:
echo    1. Cherokee Elder
echo    2. Sioux Elder  
echo    3. Apache Elder
echo    4. Navajo Elder
echo.
set /p elder_choice="Select elder (1-4): "

echo.
echo  Starting realtime session...
echo  Press Ctrl+C to end the session.
echo.

python -c "
import asyncio
from cloud_ai_features import RealtimeVoiceSession, TribalVoiceConfig, VoiceProfile

tribes = {'1': 'Cherokee', '2': 'Sioux', '3': 'Apache', '4': 'Navajo'}
tribe = tribes.get('%elder_choice%', 'Cherokee')

config = TribalVoiceConfig(
    profile=VoiceProfile.TRIBAL_ELDER,
    tribe=tribe.lower()
)

async def main():
    session = RealtimeVoiceSession()
    await session.start_session(config)
    print(f'Connected to {tribe} Elder. Speak to begin...')
    # Session runs until Ctrl+C
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        await session.close()
        print('Session ended.')

asyncio.run(main())
"

echo.
pause
goto end

:assets
echo.
echo ============================================================
echo  ASSET LIBRARY MANAGER
echo ============================================================
echo.
echo  Options:
echo    1. Scan all directories for assets
echo    2. Show library statistics
echo    3. Search for assets
echo    4. Find duplicate files
echo.
set /p asset_choice="Enter choice (1-4): "

if "%asset_choice%"=="1" python asset_library.py --scan
if "%asset_choice%"=="2" python asset_library.py --stats
if "%asset_choice%"=="3" (
    set /p search_query="Enter search query: "
    python asset_library.py --search "%search_query%"
)
if "%asset_choice%"=="4" python asset_library.py --duplicates

echo.
pause
goto end

:install
echo.
echo [INFO] Installing all dependencies...
echo [INFO] This may take a few minutes on first run.
echo.
pip install --upgrade pip
pip install -r requirements.txt
echo.
echo [SUCCESS] Dependencies installed!
echo.
pause
goto end

:ai_search
echo.
echo ============================================================
echo  AI-POWERED MULTI-API SEARCH ENGINE
echo ============================================================
echo.
echo  APIs Used:
echo    - OpenAI GPT-4 (query expansion)
echo    - Anthropic Claude (content analysis)
echo    - Brave Search (web discovery)
echo    - LM Studio (local, unlimited)
echo    - HuggingFace (embeddings)
echo.
echo  Priority: AUDIO ^> VIDEO ^> EBOOK ^> TEXT
echo.
echo  Starting in 3 seconds...
timeout /t 3 /nobreak >nul

python ai_search_engine.py

echo.
echo [COMPLETE] AI search finished.
pause
goto end

:standard
echo.
echo ============================================================
echo  STANDARD CONTENT DISCOVERY ENGINE
echo ============================================================
echo.
echo  Sources: LibriVox, Internet Archive, Gutenberg, OpenLibrary
echo  Target: 10GB Native American / Wild West Content
echo.
echo  Starting in 3 seconds...
timeout /t 3 /nobreak >nul

python engine.py

echo.
echo [COMPLETE] Standard engine finished.
pause
goto end

:master
echo.
echo ============================================================
echo  MASTER ORCHESTRATOR - ALL ENGINES COMBINED
echo ============================================================
echo.
echo  This runs the complete pipeline:
echo    1. AI-powered query expansion
echo    2. Multi-source discovery
echo    3. Video + Audio + Ebook search
echo    4. Prioritized downloads (Audio ^> Video ^> Ebook ^> Text)
echo    5. Integrity verification
echo.
echo  Target: 10GB Native American / Wild West Content
echo.
echo  Starting in 3 seconds...
timeout /t 3 /nobreak >nul

python master_orchestrator.py

echo.
echo [COMPLETE] Master orchestrator finished.
pause
goto end

:advanced
echo.
echo ============================================================
echo  ADVANCED FEATURES TEST
echo ============================================================
echo.
echo  Testing:
echo    - Collection Integrity Scanner
echo    - Content Fingerprinting
echo    - Format Converter Status
echo    - Torrent Support Check
echo.

python -c "from advanced_features import AdvancedFeatures; import logging; logging.basicConfig(level=logging.INFO); class C: base_dir='G:\\StoryDownloads\\Ultimate_Collection'; af = AdvancedFeatures(C(), logging.getLogger('test')); import json; print(json.dumps(af.get_status(), indent=2))"

echo.
pause
goto end

:status
echo.
echo ============================================================
echo  COLLECTION STATUS
echo ============================================================
echo.

python -c "
import sqlite3
import json
from pathlib import Path

db_path = Path('G:/StoryDownloads/Ultimate_Collection/master_collection.db')
if not db_path.exists():
    print('  No collection found yet. Run Master Orchestrator first.')
else:
    conn = sqlite3.connect(str(db_path))
    c = conn.cursor()
    
    total = c.execute('SELECT COUNT(*) FROM content').fetchone()[0]
    downloaded = c.execute('SELECT COUNT(*) FROM content WHERE is_downloaded=1').fetchone()[0]
    
    print(f'  Total discovered: {total}')
    print(f'  Downloaded: {downloaded}')
    print()
    print('  By Content Type:')
    for row in c.execute('SELECT content_type, COUNT(*) FROM content GROUP BY content_type'):
        if row[0]: print(f'    {row[0]}: {row[1]}')
    print()
    print('  By Source:')
    for row in c.execute('SELECT source, COUNT(*) FROM content GROUP BY source ORDER BY COUNT(*) DESC LIMIT 10'):
        if row[0]: print(f'    {row[0]}: {row[1]}')
    
    conn.close()
"

echo.
pause
goto end

:end
echo.
echo Goodbye!
endlocal
