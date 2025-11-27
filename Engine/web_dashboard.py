"""
================================================================================
WEB DASHBOARD - REAL-TIME VIDEO PRODUCTION MONITOR
================================================================================

Beautiful web interface for monitoring and controlling video production.

FEATURES:
- Real-time progress tracking
- Video queue management
- Preview generated content
- Collection statistics
- One-click YouTube upload
- Dark theme optimized

USAGE:
    python web_dashboard.py
    # Open browser to http://localhost:5050

================================================================================
"""

import os
import sys
import json
import asyncio
import sqlite3
import threading
import time
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template_string, jsonify, request, send_file
from flask_socketio import SocketIO, emit
from flask_cors import CORS

# Load environment
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / '.env.local')

# Import our modules
try:
    from batch_video_producer import BatchVideoProducer, DEFAULT_NATIVE_AMERICAN_TOPICS
except ImportError:
    BatchVideoProducer = None
    DEFAULT_NATIVE_AMERICAN_TOPICS = []


# ============================================================
# FLASK APPLICATION
# ============================================================

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'native-american-stories-2024')
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Global state
producer = None
production_thread = None
is_producing = False


# ============================================================
# HTML TEMPLATES
# ============================================================

DASHBOARD_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Video Production Dashboard - Native American Stories</title>
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
            color: #e4e4e4;
            min-height: 100vh;
        }
        
        .header {
            background: rgba(0, 0, 0, 0.3);
            padding: 20px;
            text-align: center;
            border-bottom: 2px solid #e94560;
        }
        
        .header h1 {
            color: #e94560;
            font-size: 2rem;
            margin-bottom: 5px;
        }
        
        .header p {
            color: #888;
            font-size: 0.9rem;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: rgba(255, 255, 255, 0.05);
            border-radius: 15px;
            padding: 25px;
            text-align: center;
            border: 1px solid rgba(255, 255, 255, 0.1);
            transition: transform 0.3s, box-shadow 0.3s;
        }
        
        .stat-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(233, 69, 96, 0.2);
        }
        
        .stat-number {
            font-size: 3rem;
            font-weight: bold;
            color: #e94560;
        }
        
        .stat-label {
            color: #888;
            margin-top: 10px;
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .section {
            background: rgba(255, 255, 255, 0.05);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 20px;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        .section h2 {
            color: #e94560;
            margin-bottom: 20px;
            font-size: 1.3rem;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .controls {
            display: flex;
            gap: 15px;
            flex-wrap: wrap;
            margin-bottom: 20px;
        }
        
        .btn {
            padding: 12px 25px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 1rem;
            font-weight: 600;
            transition: all 0.3s;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .btn-primary {
            background: linear-gradient(135deg, #e94560, #c73e54);
            color: white;
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(233, 69, 96, 0.4);
        }
        
        .btn-secondary {
            background: rgba(255, 255, 255, 0.1);
            color: white;
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        .btn-secondary:hover {
            background: rgba(255, 255, 255, 0.2);
        }
        
        .btn-success {
            background: linear-gradient(135deg, #00b894, #00a085);
            color: white;
        }
        
        .btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        .job-list {
            max-height: 500px;
            overflow-y: auto;
        }
        
        .job-item {
            background: rgba(0, 0, 0, 0.2);
            border-radius: 10px;
            padding: 15px;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 15px;
            border-left: 4px solid #444;
            transition: all 0.3s;
        }
        
        .job-item.queued { border-left-color: #888; }
        .job-item.generating_script,
        .job-item.generating_images,
        .job-item.generating_audio,
        .job-item.rendering { border-left-color: #f39c12; }
        .job-item.completed { border-left-color: #00b894; }
        .job-item.failed { border-left-color: #e94560; }
        .job-item.uploaded { border-left-color: #3498db; }
        
        .job-status {
            width: 100px;
            text-align: center;
            padding: 5px 10px;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 600;
            text-transform: uppercase;
        }
        
        .status-queued { background: #444; }
        .status-generating_script,
        .status-generating_images,
        .status-generating_audio,
        .status-rendering { background: #f39c12; color: #000; }
        .status-completed { background: #00b894; }
        .status-failed { background: #e94560; }
        .status-uploaded { background: #3498db; }
        
        .job-title {
            flex: 1;
            font-weight: 500;
        }
        
        .job-progress {
            width: 100px;
            height: 8px;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 4px;
            overflow: hidden;
        }
        
        .job-progress-bar {
            height: 100%;
            background: linear-gradient(90deg, #e94560, #f39c12);
            transition: width 0.5s;
        }
        
        .topic-selector {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 10px;
            max-height: 400px;
            overflow-y: auto;
            padding: 10px;
        }
        
        .topic-item {
            background: rgba(0, 0, 0, 0.2);
            padding: 15px;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .topic-item:hover {
            background: rgba(233, 69, 96, 0.2);
        }
        
        .topic-item.selected {
            background: rgba(233, 69, 96, 0.3);
            border: 1px solid #e94560;
        }
        
        .topic-checkbox {
            width: 20px;
            height: 20px;
            accent-color: #e94560;
        }
        
        input[type="number"] {
            background: rgba(0, 0, 0, 0.3);
            border: 1px solid rgba(255, 255, 255, 0.2);
            color: white;
            padding: 10px 15px;
            border-radius: 8px;
            width: 100px;
            font-size: 1rem;
        }
        
        .log-viewer {
            background: #0d1117;
            border-radius: 10px;
            padding: 15px;
            font-family: 'Consolas', monospace;
            font-size: 0.85rem;
            max-height: 300px;
            overflow-y: auto;
        }
        
        .log-line {
            padding: 3px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
        }
        
        .log-time {
            color: #666;
            margin-right: 10px;
        }
        
        .log-info { color: #58a6ff; }
        .log-success { color: #3fb950; }
        .log-error { color: #f85149; }
        .log-warning { color: #d29922; }
        
        .youtube-icon { color: #ff0000; }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .producing .stat-number {
            animation: pulse 1.5s infinite;
        }
        
        /* Scrollbar styling */
        ::-webkit-scrollbar {
            width: 8px;
        }
        ::-webkit-scrollbar-track {
            background: rgba(0, 0, 0, 0.2);
        }
        ::-webkit-scrollbar-thumb {
            background: #e94560;
            border-radius: 4px;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎬 Video Production Dashboard</h1>
        <p>Native American / Western Story Videos - Automated Production System</p>
    </div>
    
    <div class="container">
        <!-- Statistics -->
        <div class="stats-grid" id="stats">
            <div class="stat-card">
                <div class="stat-number" id="stat-total">0</div>
                <div class="stat-label">Total Videos</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" id="stat-queued">0</div>
                <div class="stat-label">Queued</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" id="stat-progress">0</div>
                <div class="stat-label">In Progress</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" id="stat-completed">0</div>
                <div class="stat-label">Completed</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" id="stat-uploaded">0</div>
                <div class="stat-label">Uploaded</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" id="stat-failed">0</div>
                <div class="stat-label">Failed</div>
            </div>
        </div>
        
        <!-- Controls -->
        <div class="section">
            <h2>⚡ Quick Actions</h2>
            <div class="controls">
                <button class="btn btn-primary" onclick="queueDefault(10)">
                    📥 Queue 10 Videos
                </button>
                <button class="btn btn-primary" onclick="queueDefault(25)">
                    📥 Queue 25 Videos
                </button>
                <button class="btn btn-success" id="btn-start" onclick="startProduction()">
                    ▶️ Start Production
                </button>
                <button class="btn btn-secondary" onclick="stopProduction()">
                    ⏹️ Stop
                </button>
                <button class="btn btn-secondary" onclick="refreshStatus()">
                    🔄 Refresh
                </button>
            </div>
            
            <div class="controls">
                <label style="display: flex; align-items: center; gap: 10px;">
                    Custom count: 
                    <input type="number" id="custom-count" value="5" min="1" max="50">
                </label>
                <button class="btn btn-secondary" onclick="queueCustom()">
                    Queue Custom
                </button>
            </div>
        </div>
        
        <!-- Topic Selector -->
        <div class="section">
            <h2>📚 Available Topics</h2>
            <div class="topic-selector" id="topics">
                <!-- Topics loaded dynamically -->
            </div>
            <div class="controls" style="margin-top: 15px;">
                <button class="btn btn-primary" onclick="queueSelected()">
                    📥 Queue Selected Topics
                </button>
                <button class="btn btn-secondary" onclick="selectAll()">
                    Select All
                </button>
                <button class="btn btn-secondary" onclick="deselectAll()">
                    Deselect All
                </button>
            </div>
        </div>
        
        <!-- Job Queue -->
        <div class="section">
            <h2>📋 Production Queue</h2>
            <div class="job-list" id="job-list">
                <!-- Jobs loaded dynamically -->
            </div>
        </div>
        
        <!-- Log Viewer -->
        <div class="section">
            <h2>📜 Activity Log</h2>
            <div class="log-viewer" id="log-viewer">
                <div class="log-line">
                    <span class="log-time">--:--:--</span>
                    <span class="log-info">Dashboard initialized. Ready to produce videos.</span>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        const socket = io();
        let selectedTopics = new Set();
        
        // Socket events
        socket.on('connect', function() {
            addLog('Connected to server', 'success');
            refreshStatus();
            loadTopics();
        });
        
        socket.on('stats_update', function(data) {
            updateStats(data);
        });
        
        socket.on('job_update', function(data) {
            updateJobList(data);
        });
        
        socket.on('log_message', function(data) {
            addLog(data.message, data.level);
        });
        
        // Functions
        function updateStats(stats) {
            document.getElementById('stat-total').textContent = stats.total || 0;
            document.getElementById('stat-queued').textContent = stats.queued || 0;
            document.getElementById('stat-progress').textContent = stats.in_progress || 0;
            document.getElementById('stat-completed').textContent = stats.completed || 0;
            document.getElementById('stat-uploaded').textContent = stats.uploaded || 0;
            document.getElementById('stat-failed').textContent = stats.failed || 0;
        }
        
        function updateJobList(jobs) {
            const container = document.getElementById('job-list');
            container.innerHTML = '';
            
            jobs.slice(0, 50).forEach(job => {
                const div = document.createElement('div');
                div.className = `job-item ${job.status}`;
                div.innerHTML = `
                    <div class="job-status status-${job.status}">${job.status.replace('_', ' ')}</div>
                    <div class="job-title">${job.topic}</div>
                    <div class="job-progress">
                        <div class="job-progress-bar" style="width: ${job.progress_percent}%"></div>
                    </div>
                    <div>${job.progress_percent}%</div>
                `;
                container.appendChild(div);
            });
            
            if (jobs.length === 0) {
                container.innerHTML = '<p style="text-align: center; color: #666; padding: 40px;">No videos in queue. Add topics to get started!</p>';
            }
        }
        
        function loadTopics() {
            fetch('/api/topics')
                .then(r => r.json())
                .then(topics => {
                    const container = document.getElementById('topics');
                    container.innerHTML = '';
                    
                    topics.forEach((topic, i) => {
                        const div = document.createElement('div');
                        div.className = 'topic-item';
                        div.innerHTML = `
                            <input type="checkbox" class="topic-checkbox" id="topic-${i}" value="${topic}">
                            <label for="topic-${i}">${topic}</label>
                        `;
                        div.onclick = (e) => {
                            if (e.target.type !== 'checkbox') {
                                const cb = div.querySelector('input');
                                cb.checked = !cb.checked;
                            }
                            div.classList.toggle('selected', div.querySelector('input').checked);
                        };
                        container.appendChild(div);
                    });
                });
        }
        
        function queueDefault(count) {
            fetch('/api/queue/default', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({count: count})
            })
            .then(r => r.json())
            .then(data => {
                addLog(`Queued ${data.count} videos`, 'success');
                refreshStatus();
            });
        }
        
        function queueCustom() {
            const count = document.getElementById('custom-count').value;
            queueDefault(parseInt(count));
        }
        
        function queueSelected() {
            const checkboxes = document.querySelectorAll('.topic-checkbox:checked');
            const topics = Array.from(checkboxes).map(cb => cb.value);
            
            if (topics.length === 0) {
                addLog('No topics selected', 'warning');
                return;
            }
            
            fetch('/api/queue/topics', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({topics: topics})
            })
            .then(r => r.json())
            .then(data => {
                addLog(`Queued ${data.count} videos`, 'success');
                refreshStatus();
                deselectAll();
            });
        }
        
        function selectAll() {
            document.querySelectorAll('.topic-checkbox').forEach(cb => {
                cb.checked = true;
                cb.closest('.topic-item').classList.add('selected');
            });
        }
        
        function deselectAll() {
            document.querySelectorAll('.topic-checkbox').forEach(cb => {
                cb.checked = false;
                cb.closest('.topic-item').classList.remove('selected');
            });
        }
        
        function startProduction() {
            fetch('/api/production/start', {method: 'POST'})
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        addLog('Production started!', 'success');
                        document.getElementById('btn-start').disabled = true;
                        document.body.classList.add('producing');
                    } else {
                        addLog(data.error || 'Failed to start', 'error');
                    }
                });
        }
        
        function stopProduction() {
            fetch('/api/production/stop', {method: 'POST'})
                .then(r => r.json())
                .then(data => {
                    addLog('Production stopped', 'warning');
                    document.getElementById('btn-start').disabled = false;
                    document.body.classList.remove('producing');
                });
        }
        
        function refreshStatus() {
            fetch('/api/status')
                .then(r => r.json())
                .then(data => {
                    updateStats(data.stats);
                    updateJobList(data.jobs);
                });
        }
        
        function addLog(message, level = 'info') {
            const viewer = document.getElementById('log-viewer');
            const time = new Date().toLocaleTimeString();
            const div = document.createElement('div');
            div.className = 'log-line';
            div.innerHTML = `<span class="log-time">${time}</span><span class="log-${level}">${message}</span>`;
            viewer.appendChild(div);
            viewer.scrollTop = viewer.scrollHeight;
            
            // Limit log lines
            while (viewer.children.length > 100) {
                viewer.removeChild(viewer.firstChild);
            }
        }
        
        // Auto-refresh
        setInterval(refreshStatus, 5000);
    </script>
</body>
</html>
'''


# ============================================================
# API ROUTES
# ============================================================

@app.route('/')
def index():
    """Serve dashboard"""
    return render_template_string(DASHBOARD_HTML)


@app.route('/api/status')
def get_status():
    """Get current status"""
    global producer
    if not producer:
        producer = BatchVideoProducer()
    
    return jsonify({
        'stats': producer.get_status(),
        'jobs': producer.list_queue()[:50],
        'is_producing': is_producing
    })


@app.route('/api/topics')
def get_topics():
    """Get available topics"""
    return jsonify(DEFAULT_NATIVE_AMERICAN_TOPICS)


@app.route('/api/queue/default', methods=['POST'])
def queue_default():
    """Queue default topics"""
    global producer
    if not producer:
        producer = BatchVideoProducer()
    
    data = request.get_json() or {}
    count = data.get('count', 10)
    
    job_ids = producer.queue_default_topics(count)
    
    socketio.emit('stats_update', producer.get_status())
    socketio.emit('job_update', producer.list_queue()[:50])
    
    return jsonify({'success': True, 'count': len(job_ids)})


@app.route('/api/queue/topics', methods=['POST'])
def queue_topics():
    """Queue specific topics"""
    global producer
    if not producer:
        producer = BatchVideoProducer()
    
    data = request.get_json() or {}
    topics = data.get('topics', [])
    
    job_ids = producer.queue_topics(topics)
    
    socketio.emit('stats_update', producer.get_status())
    socketio.emit('job_update', producer.list_queue()[:50])
    
    return jsonify({'success': True, 'count': len(job_ids)})


@app.route('/api/production/start', methods=['POST'])
def start_production():
    """Start batch production"""
    global producer, production_thread, is_producing
    
    if is_producing:
        return jsonify({'success': False, 'error': 'Already producing'})
    
    if not producer:
        producer = BatchVideoProducer()
    
    def run_production():
        global is_producing
        is_producing = True
        
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Run with progress updates
            loop.run_until_complete(producer.run_batch())
            
        except Exception as e:
            socketio.emit('log_message', {'message': f'Error: {e}', 'level': 'error'})
        finally:
            is_producing = False
            socketio.emit('stats_update', producer.get_status())
            socketio.emit('job_update', producer.list_queue()[:50])
            socketio.emit('log_message', {'message': 'Production complete', 'level': 'success'})
    
    production_thread = threading.Thread(target=run_production)
    production_thread.start()
    
    return jsonify({'success': True})


@app.route('/api/production/stop', methods=['POST'])
def stop_production():
    """Stop production (note: graceful stop is complex, this is simplified)"""
    global is_producing
    is_producing = False
    return jsonify({'success': True})


# ============================================================
# MAIN
# ============================================================

def main():
    """Start dashboard server"""
    port = int(os.getenv('DASHBOARD_PORT', 5050))
    
    print("╔" + "═" * 58 + "╗")
    print("║" + " VIDEO PRODUCTION DASHBOARD ".center(58) + "║")
    print("║" + " Native American / Western Stories ".center(58) + "║")
    print("╚" + "═" * 58 + "╝")
    print()
    print(f"🌐 Dashboard: http://localhost:{port}")
    print(f"📁 Output: {os.getenv('DATA_DIR', 'G:/StoryDownloads')}/Batch_Videos")
    print()
    print("Press Ctrl+C to stop")
    print()
    
    socketio.run(app, host='0.0.0.0', port=port, debug=False)


if __name__ == '__main__':
    main()
