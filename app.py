from flask import Flask, request, render_template_string, redirect, url_for, jsonify, session
from functools import wraps
import requests
import time
import threading
import random
import string
import json
import os
import uuid
from datetime import datetime, timedelta
from collections import defaultdict
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

# Data storage paths
TASKS_FILE = 'tasks_data.json'
UPTIME_FILE = 'uptime_data.json'
START_TIME = datetime.now()

# Global task management
active_tasks = {}
task_lock = threading.Lock()

# User-specific task tracking
user_tasks = defaultdict(list)

headers = {
    'Connection': 'keep-alive',
    'Cache-Control': 'max-age=0',
    'Upgrade-Insecure-Requests': '1',
    'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/56.0.2924.76 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    'Accept-Encoding': 'gzip, deflate',
    'Accept-Language': 'en-US,en;q=0.9,fr;q=0.8',
    'referer': 'www.google.com'
}

def get_user_session():
    """Get or create user session ID"""
    if 'user_id' not in session:
        session['user_id'] = str(uuid.uuid4())
    return session['user_id']

def generate_task_id():
    """Generate 5-digit random task ID"""
    return ''.join(random.choices(string.digits, k=5))

class MessageSenderTask:
    """Class to handle message sending tasks"""
    
    def __init__(self, task_id, user_id, thread_id, hater_name, speed, tokens, messages):
        self.task_id = task_id
        self.user_id = user_id
        self.thread_id = thread_id
        self.hater_name = hater_name
        self.speed = speed
        self.tokens = tokens
        self.messages = messages
        self.running = True
        self.paused = False
        self.start_time = datetime.now()
        self.total_sent = 0
        self.total_failed = 0
        self.logs = []
        self.current_message_index = 0
        
    def add_log(self, message, status='info'):
        """Add log entry"""
        log_entry = {
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'message': message,
            'status': status
        }
        self.logs.append(log_entry)
        if len(self.logs) > 1000:
            self.logs = self.logs[-1000:]
    
    def get_status(self):
        """Get current task status"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        return {
            'task_id': self.task_id,
            'user_id': self.user_id,
            'thread_id': self.thread_id,
            'hater_name': self.hater_name,
            'running': self.running,
            'paused': self.paused,
            'total_sent': self.total_sent,
            'total_failed': self.total_failed,
            'uptime_seconds': int(elapsed),
            'uptime_formatted': str(timedelta(seconds=int(elapsed))),
            'current_message_index': self.current_message_index,
            'logs': self.logs[-50:]
        }
    
    def run(self):
        """Main task execution loop"""
        post_url = f'https://graph.facebook.com/v15.0/t_{self.thread_id}/'
        num_messages = len(self.messages)
        max_tokens = len(self.tokens)
        
        while self.running:
            if self.paused:
                time.sleep(1)
                continue
                
            try:
                token_index = self.current_message_index % max_tokens
                access_token = self.tokens[token_index].strip()
                message = self.messages[self.current_message_index % num_messages].strip()
                
                full_message = f"{self.hater_name} {message}"
                parameters = {
                    'access_token': access_token,
                    'message': full_message
                }
                
                response = requests.post(post_url, json=parameters, headers=headers, timeout=30)
                
                if response.ok:
                    self.total_sent += 1
                    self.add_log(f"✅ SENT [#{self.total_sent}]: {full_message[:50]}...", 'success')
                else:
                    self.total_failed += 1
                    self.add_log(f"❌ FAILED: {full_message[:50]}... | Status: {response.status_code}", 'error')
                
                self.current_message_index += 1
                time.sleep(self.speed)
                
            except Exception as e:
                self.total_failed += 1
                self.add_log(f"⚠️ ERROR: {str(e)[:80]}", 'error')
                time.sleep(5)

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>⚜️ 9MAN-x-YAMDHUD | Facebook Messenger Bot</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            margin: 0;
            overflow-x: hidden;
            background: #000000;
            font-family: 'Courier New', 'Segoe UI', monospace;
            min-height: 100vh;
        }
        
        /* Neon Rain Effect */
        .rain-container {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: 0;
            overflow: hidden;
        }
        
        .drop {
            position: absolute;
            bottom: 100%;
            width: 2px;
            height: 80px;
            background: linear-gradient(to bottom, #00ffcc, transparent);
            animation: fall linear infinite;
            opacity: 0.6;
        }
        
        @keyframes fall {
            0% {
                transform: translateY(0);
            }
            100% {
                transform: translateY(100vh);
            }
        }
        
        /* Grass Glow Effect */
        .grass-glow {
            position: fixed;
            bottom: 0;
            left: 0;
            width: 100%;
            height: 30%;
            background: radial-gradient(ellipse at center, #00ff8844 0%, #001a0f 90%);
            filter: blur(20px);
            pointer-events: none;
            z-index: 0;
        }
        
        /* Main Container */
        .container {
            position: relative;
            max-width: 900px;
            margin: 20px auto;
            padding: 25px;
            background: rgba(0, 0, 0, 0.85);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            border: 1px solid #00ff88;
            box-shadow: 0 0 30px rgba(0, 255, 136, 0.2);
            z-index: 1;
        }
        
        /* Headers */
        .glow-text {
            text-align: center;
            color: #00ff88;
            text-shadow: 0 0 10px #00ff88;
            animation: pulse 2s ease-in-out infinite;
        }
        
        @keyframes pulse {
            0%, 100% { text-shadow: 0 0 5px #00ff88; opacity: 1; }
            50% { text-shadow: 0 0 20px #00ff88; opacity: 0.9; }
        }
        
        h1 {
            font-size: 28px;
            margin-bottom: 5px;
        }
        
        h3 {
            text-align: center;
            color: #00ff88;
            font-size: 14px;
            margin-bottom: 20px;
            opacity: 0.8;
        }
        
        /* Stats Bar */
        .stats-bar {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-bottom: 25px;
        }
        
        .stat-card {
            background: rgba(0, 255, 136, 0.1);
            border: 1px solid #00ff88;
            border-radius: 10px;
            padding: 15px;
            text-align: center;
        }
        
        .stat-value {
            font-size: 32px;
            font-weight: bold;
            color: #00ff88;
        }
        
        .stat-label {
            font-size: 12px;
            color: #ffffffaa;
            margin-top: 5px;
        }
        
        /* Form Elements */
        .form-group {
            margin-bottom: 15px;
        }
        
        label {
            display: block;
            color: #00ff88;
            margin-bottom: 5px;
            font-size: 14px;
        }
        
        .form-control {
            width: 100%;
            padding: 12px;
            background: rgba(0, 0, 0, 0.7);
            border: 1px solid #00ff88;
            border-radius: 8px;
            color: #ffffff;
            font-size: 14px;
            transition: all 0.3s;
        }
        
        .form-control:focus {
            outline: none;
            box-shadow: 0 0 10px #00ff88;
        }
        
        input[type="file"] {
            padding: 8px;
            cursor: pointer;
        }
        
        input[type="file"]::file-selector-button {
            background: #00ff88;
            border: none;
            padding: 8px 15px;
            border-radius: 5px;
            cursor: pointer;
            font-weight: bold;
        }
        
        .btn-submit {
            width: 100%;
            padding: 14px;
            background: linear-gradient(135deg, #00ff88, #00cc66);
            border: none;
            border-radius: 10px;
            font-size: 18px;
            font-weight: bold;
            color: #000000;
            cursor: pointer;
            transition: all 0.3s;
            margin-top: 10px;
        }
        
        .btn-submit:hover {
            transform: scale(1.02);
            box-shadow: 0 0 20px #00ff88;
        }
        
        /* Tasks Section */
        .tasks-section {
            margin-top: 30px;
        }
        
        .section-title {
            color: #00ff88;
            margin-bottom: 15px;
            font-size: 20px;
            border-left: 3px solid #00ff88;
            padding-left: 10px;
        }
        
        .task-card {
            background: rgba(0, 0, 0, 0.6);
            border: 1px solid #00ff88;
            border-radius: 12px;
            padding: 15px;
            margin-bottom: 15px;
        }
        
        .task-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            flex-wrap: wrap;
            gap: 10px;
        }
        
        .task-id {
            color: #ff6600;
            font-weight: bold;
            font-size: 18px;
        }
        
        .task-status {
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
        }
        
        .status-running {
            background: #00ff88;
            color: #000000;
        }
        
        .status-stopped {
            background: #ff4444;
            color: #ffffff;
        }
        
        .status-paused {
            background: #ffaa00;
            color: #000000;
        }
        
        .task-details {
            display: flex;
            flex-wrap: wrap;
            gap: 15px;
            margin: 10px 0;
            font-size: 12px;
            color: #cccccc;
        }
        
        .task-stats {
            display: flex;
            gap: 20px;
            margin: 10px 0;
            padding: 10px;
            background: rgba(0, 255, 136, 0.05);
            border-radius: 8px;
        }
        
        .task-actions {
            display: flex;
            gap: 10px;
            margin: 10px 0;
            flex-wrap: wrap;
        }
        
        .task-btn {
            padding: 6px 15px;
            border: none;
            border-radius: 6px;
            cursor: pointer;
            font-size: 12px;
            font-weight: bold;
            transition: all 0.2s;
        }
        
        .task-btn:hover {
            transform: scale(1.05);
        }
        
        .btn-stop {
            background: #ff4444;
            color: white;
        }
        
        .btn-pause {
            background: #ffaa00;
            color: black;
        }
        
        .btn-resume {
            background: #00ff88;
            color: black;
        }
        
        .task-logs {
            margin-top: 12px;
            max-height: 200px;
            overflow-y: auto;
            background: rgba(0, 0, 0, 0.5);
            border-radius: 8px;
            padding: 10px;
            font-size: 11px;
            font-family: monospace;
        }
        
        .log-entry {
            margin: 3px 0;
            padding: 2px 5px;
            border-left: 2px solid;
        }
        
        .log-success {
            color: #00ff88;
            border-left-color: #00ff88;
        }
        
        .log-error {
            color: #ff4444;
            border-left-color: #ff4444;
        }
        
        .log-info {
            color: #ffaa00;
            border-left-color: #ffaa00;
        }
        
        /* Scrollbar */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        
        ::-webkit-scrollbar-track {
            background: #111111;
        }
        
        ::-webkit-scrollbar-thumb {
            background: #00ff88;
            border-radius: 4px;
        }
        
        /* No Tasks Message */
        .no-tasks {
            text-align: center;
            color: #666666;
            padding: 40px;
        }
        
        /* Responsive */
        @media (max-width: 768px) {
            .container {
                margin: 10px;
                padding: 15px;
            }
            
            .stats-bar {
                grid-template-columns: 1fr;
            }
            
            .stat-value {
                font-size: 24px;
            }
        }
        
        /* Footer */
        .footer {
            text-align: center;
            color: #00ff8844;
            margin-top: 20px;
            font-size: 11px;
        }
    </style>
</head>
<body>
    <div class="rain-container" id="rainContainer"></div>
    <div class="grass-glow"></div>
    
    <div class="container">
        <h1 class="glow-text">⚜️ 9MAN-x-YAMDHUD ⚜️</h1>
        <h3>Neon Rain Facebook Messenger Bot | Auto Message Sender</h3>
        
        <div class="stats-bar">
            <div class="stat-card">
                <div class="stat-value">{{ uptime_days }}</div>
                <div class="stat-label">Days Running</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="activeTasks">0</div>
                <div class="stat-label">Active Tasks</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="totalSent">0</div>
                <div class="stat-label">Messages Sent</div>
            </div>
        </div>
        
        <form action="/start_task" method="post" enctype="multipart/form-data">
            <div class="form-group">
                <label>🎯 Conversation ID / Thread ID</label>
                <input type="text" class="form-control" name="threadId" placeholder="Enter thread/conversation ID" required>
            </div>
            
            <div class="form-group">
                <label>📁 Tokens File (.txt)</label>
                <input type="file" class="form-control" name="txtFile" accept=".txt" required>
            </div>
            
            <div class="form-group">
                <label>💬 Messages File (.txt)</label>
                <input type="file" class="form-control" name="messagesFile" accept=".txt" required>
            </div>
            
            <div class="form-group">
                <label>👤 Hater Name / Prefix</label>
                <input type="text" class="form-control" name="kidx" placeholder="Enter name or prefix" required>
            </div>
            
            <div class="form-group">
                <label>⏱️ Speed (seconds between messages)</label>
                <input type="number" class="form-control" name="time" value="60" required>
            </div>
            
            <button type="submit" class="btn-submit">🚀 START MESSAGE BOT</button>
        </form>
        
        <div class="tasks-section">
            <div class="section-title">📋 Your Active Tasks</div>
            <div id="tasksList">
                <div class="no-tasks">No active tasks. Start one above!</div>
            </div>
        </div>
        
        <div class="footer">
            Made with ⚡ by 9MAN-x-YAMDHUD | Auto-refresh: 3s
        </div>
    </div>
    
    <script>
        // Generate neon rain drops
        function createRain() {
            const container = document.getElementById('rainContainer');
            const dropCount = window.innerWidth < 768 ? 50 : 100;
            
            for (let i = 0; i < dropCount; i++) {
                const drop = document.createElement('div');
                drop.className = 'drop';
                drop.style.left = Math.random() * 100 + '%';
                drop.style.animationDuration = (0.8 + Math.random() * 1.5) + 's';
                drop.style.animationDelay = Math.random() * 5 + 's';
                drop.style.height = (40 + Math.random() * 60) + 'px';
                drop.style.opacity = 0.3 + Math.random() * 0.5;
                container.appendChild(drop);
            }
        }
        
        // Load and display tasks
        function loadTasks() {
            fetch('/get_my_tasks')
                .then(response => response.json())
                .then(data => {
                    const tasksDiv = document.getElementById('tasksList');
                    const activeCount = data.tasks.filter(t => t.running && !t.paused).length;
                    let totalSentCount = 0;
                    
                    document.getElementById('activeTasks').innerText = activeCount;
                    
                    if (data.tasks.length === 0) {
                        tasksDiv.innerHTML = '<div class="no-tasks">✨ No active tasks. Start one above!</div>';
                        document.getElementById('totalSent').innerText = '0';
                        return;
                    }
                    
                    let html = '';
                    data.tasks.forEach(task => {
                        totalSentCount += task.total_sent;
                        
                        let statusClass = 'status-running';
                        let statusText = 'RUNNING';
                        if (!task.running) {
                            statusClass = 'status-stopped';
                            statusText = 'STOPPED';
                        } else if (task.paused) {
                            statusClass = 'status-paused';
                            statusText = 'PAUSED';
                        }
                        
                        // Generate logs HTML
                        let logsHtml = '';
                        task.logs.slice().reverse().forEach(log => {
                            let logClass = 'log-info';
                            if (log.status === 'success') logClass = 'log-success';
                            if (log.status === 'error') logClass = 'log-error';
                            logsHtml += `<div class="log-entry ${logClass}">[${log.timestamp}] ${log.message}</div>`;
                        });
                        
                        html += `
                            <div class="task-card" id="task-${task.task_id}">
                                <div class="task-header">
                                    <span class="task-id">🎯 TASK #${task.task_id}</span>
                                    <span class="task-status ${statusClass}">${statusText}</span>
                                </div>
                                <div class="task-details">
                                    <span>📱 Thread: ${task.thread_id}</span>
                                    <span>👤 Hater: ${task.hater_name}</span>
                                </div>
                                <div class="task-stats">
                                    <span>📤 Sent: <strong style="color:#00ff88">${task.total_sent}</strong></span>
                                    <span>❌ Failed: <strong style="color:#ff4444">${task.total_failed}</strong></span>
                                    <span>⏱️ Uptime: <strong>${task.uptime_formatted}</strong></span>
                                </div>
                                <div class="task-actions">
                                    ${task.running && !task.paused ? `<button class="task-btn btn-pause" onclick="controlTask('${task.task_id}', 'pause')">⏸️ PAUSE</button>` : ''}
                                    ${task.running && task.paused ? `<button class="task-btn btn-resume" onclick="controlTask('${task.task_id}', 'resume')">▶️ RESUME</button>` : ''}
                                    ${task.running ? `<button class="task-btn btn-stop" onclick="controlTask('${task.task_id}', 'stop')">⏹️ STOP</button>` : ''}
                                </div>
                                <div class="task-logs">
                                    ${logsHtml || '<div style="color:#666">No logs yet...</div>'}
                                </div>
                            </div>
                        `;
                    });
                    
                    tasksDiv.innerHTML = html;
                    document.getElementById('totalSent').innerText = totalSentCount;
                })
                .catch(error => {
                    console.error('Error loading tasks:', error);
                });
        }
        
        // Control task (stop/pause/resume)
        function controlTask(taskId, action) {
            fetch(`/control_task/${taskId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({action: action})
            })
            .then(response => response.json())
            .then(() => {
                loadTasks();
            })
            .catch(error => {
                console.error('Error controlling task:', error);
            });
        }
        
        // Initialize
        createRain();
        loadTasks();
        setInterval(loadTasks, 3000);
        
        // Adjust rain on resize
        window.addEventListener('resize', () => {
            document.getElementById('rainContainer').innerHTML = '';
            createRain();
        });
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    """Main page with neon rain background"""
    uptime_seconds = int((datetime.now() - START_TIME).total_seconds())
    uptime_days = uptime_seconds // 86400
    
    return render_template_string(HTML_TEMPLATE, uptime_days=uptime_days)

@app.route('/start_task', methods=['POST'])
def start_task():
    """Start a new message sending task"""
    user_id = get_user_session()
    thread_id = request.form.get('threadId')
    hater_name = request.form.get('kidx')
    speed = int(request.form.get('time'))
    
    txt_file = request.files['txtFile']
    tokens = txt_file.read().decode().splitlines()
    
    messages_file = request.files['messagesFile']
    messages = messages_file.read().decode().splitlines()
    
    # Filter out empty lines
    tokens = [t.strip() for t in tokens if t.strip()]
    messages = [m.strip() for m in messages if m.strip()]
    
    if not tokens or not messages:
        return "Error: Files cannot be empty!", 400
    
    # Generate unique task ID
    task_id = generate_task_id()
    
    # Create and start task
    task = MessageSenderTask(task_id, user_id, thread_id, hater_name, speed, tokens, messages)
    
    with task_lock:
        active_tasks[task_id] = task
        user_tasks[user_id].append(task_id)
    
    # Start task in background thread
    thread = threading.Thread(target=task.run, args=())
    thread.daemon = True
    thread.start()
    
    return redirect(url_for('index'))

@app.route('/get_my_tasks')
def get_my_tasks():
    """Get all tasks for current user"""
    user_id = get_user_session()
    tasks = []
    
    with task_lock:
        for task_id in user_tasks.get(user_id, []):
            if task_id in active_tasks:
                tasks.append(active_tasks[task_id].get_status())
    
    return jsonify({'tasks': tasks})

@app.route('/control_task/<task_id>', methods=['POST'])
def control_task(task_id):
    """Control a task (stop, pause, resume)"""
    user_id = get_user_session()
    action = request.json.get('action')
    
    with task_lock:
        if task_id in active_tasks:
            task = active_tasks[task_id]
            if task.user_id == user_id:
                if action == 'stop':
                    task.running = False
                    task.add_log('🛑 Task stopped by user', 'info')
                    del active_tasks[task_id]
                    if task_id in user_tasks[user_id]:
                        user_tasks[user_id].remove(task_id)
                    return jsonify({'status': 'stopped'})
                elif action == 'pause':
                    task.paused = True
                    task.add_log('⏸️ Task paused', 'info')
                    return jsonify({'status': 'paused'})
                elif action == 'resume':
                    task.paused = False
                    task.add_log('▶️ Task resumed', 'info')
                    return jsonify({'status': 'resumed'})
    
    return jsonify({'status': 'error', 'message': 'Task not found or access denied'})

@app.route('/get_uptime')
def get_uptime():
    """Get server uptime"""
    uptime_seconds = int((datetime.now() - START_TIME).total_seconds())
    return jsonify({
        'uptime_seconds': uptime_seconds,
        'uptime_days': uptime_seconds // 86400,
        'uptime_formatted': str(timedelta(seconds=uptime_seconds))
    })

@app.route('/get_stats')
def get_stats():
    """Get global statistics"""
    total_sent = 0
    active_count = 0
    
    with task_lock:
        for task in active_tasks.values():
            total_sent += task.total_sent
            if task.running and not task.paused:
                active_count += 1
    
    return jsonify({
        'total_sent': total_sent,
        'active_tasks': active_count,
        'total_tasks': len(active_tasks)
    })

if __name__ == '__main__':
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║     ⚜️  9MAN-x-YAMDHUD FB MESSENGER BOT  ⚜️              ║
    ║                                                          ║
    ║     ✅ Server Started Successfully!                      ║
    ║     🌧️  Neon Rain Theme Active                          ║
    ║     🎯 Task Management System Ready                     ║
    ║     🔒 User Isolation Enabled                           ║
    ║     📝 Live Logs Active                                 ║
    ║     ⏱️  Uptime Tracking: 365+ Days Capable              ║
    ║                                                          ║
    ║     🌐 Server running on: http://0.0.0.0:5000          ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
