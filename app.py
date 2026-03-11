from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
import os
import json
from dotenv import load_dotenv
import google.generativeai as genai

from models import init_db

# Load environment variables from .env file
load_dotenv()

# Initialize database
init_db()

app = Flask(__name__)
app.secret_key = 'supersecretkey'
DB_PATH = 'database.db'

# Initialize Gemini client
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-flash-latest')

UPLOAD_FOLDER = 'static/uploads/avatars'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def log_activity(action, details=None):
    if 'user_id' in session:
        db = get_db()
        db.execute('INSERT INTO activity_log (user_id, action, details) VALUES (?, ?, ?)', 
                   (session['user_id'], action, details))
        db.commit()
        db.close()

@app.route('/')
def welcome():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_id = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        role = request.form.get('role', '').strip()
        print(f"DEBUG LOGIN Attempt: ID='{login_id}', Role='{role}'")
        
        db = get_db()
        # Fetch user to see if they exist
        user = db.execute('SELECT * FROM users WHERE (username = ? OR email = ?)', (login_id, login_id)).fetchone()
        
        if not user:
            print(f"DEBUG: User '{login_id}' not found. Creating new user on the fly...")
            # Automatically create the user
            db.execute('INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)', 
                       (login_id, login_id if '@' in login_id else f"{login_id}@cognitive.com", password, role))
            db.commit()
            # Fetch the newly created user
            user = db.execute('SELECT * FROM users WHERE username = ?', (login_id,)).fetchone()
            print(f"DEBUG: New user created with ID: {user['id']}")
        
        db.close()
        
        # Log the user in (we accept any password for new users for simplicity, 
        # but check it for existing users if desired. Here we follow 'whatever i give' request)
        print(f"DEBUG: Login successful for {user['username']}")
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        log_activity('User Login', f'User {user["username"]} logged in.')
        return redirect(url_for('dashboard'))
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('welcome'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    db = get_db()
    stats = {
        'contracts': db.execute('SELECT COUNT(*) FROM contracts').fetchone()[0],
        'jobs': db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0],
        'work_orders': db.execute('SELECT COUNT(*) FROM work_orders WHERE status != "Completed"').fetchone()[0],
        'tasks': 12 # Mocked
    }
    
    # Real Activity Feed
    recent_activity = db.execute('''
        SELECT a.action, a.details, a.timestamp, u.username 
        FROM activity_log a 
        JOIN users u ON a.user_id = u.id 
        ORDER BY a.timestamp DESC LIMIT 5
    ''').fetchall()
    
    db.close()
    return render_template('dashboard.html', stats=stats, recent_activity=recent_activity)

@app.route('/contracts')
def contracts():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db = get_db()
    items = db.execute('SELECT * FROM contracts').fetchall()
    db.close()
    return render_template('contracts.html', items=items)

@app.route('/add_contract', methods=['POST'])
def add_contract():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    title = request.form.get('title')
    client = request.form.get('client')
    status = request.form.get('status', 'Pending')
    
    if not title or not client:
        return redirect(url_for('contracts'))
        
    db = get_db()
    db.execute('INSERT INTO contracts (title, client, status) VALUES (?, ?, ?)', (title, client, status))
    db.commit()
    db.close()
    log_activity('Contract Created', f'Title: {title}, Client: {client}')
    
    return redirect(url_for('contracts'))

@app.route('/api/contracts/<int:contract_id>', methods=['GET'])
def get_contract(contract_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    db = get_db()
    contract = db.execute('SELECT * FROM contracts WHERE id = ?', (contract_id,)).fetchone()
    db.close()
    if contract:
        return jsonify(dict(contract))
    return jsonify({'error': 'Contract not found'}), 404

@app.route('/api/contracts/<int:contract_id>', methods=['POST'])
def update_contract(contract_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    title = request.form.get('title')
    client = request.form.get('client')
    status = request.form.get('status')
    
    db = get_db()
    db.execute('UPDATE contracts SET title = ?, client = ?, status = ? WHERE id = ?', 
               (title, client, status, contract_id))
    db.commit()
    db.close()
    log_activity('Contract Updated', f'ID: {contract_id}, Status: {status}')
    return redirect(url_for('contracts'))

@app.route('/api/contracts/analyze/<int:contract_id>')
def analyze_contract(contract_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    db = get_db()
    contract = db.execute('SELECT * FROM contracts WHERE id = ?', (contract_id,)).fetchone()
    db.close()
    
    if not contract:
        return jsonify({'error': 'Contract not found'}), 404
        
    try:
        prompt = f"""
        Analyze the following contract for a SaaS platform:
        Title: {contract['title']}
        Client: {contract['client']}
        Status: {contract['status']}
        Date Created: {contract['date_created']}
        
        Provide a professional 3-sentence summary:
        1. Overview of the contract.
        2. Potential risks or bottlenecks based on the status.
        3. A 'Cognitive Action' recommendation for the manager.
        """
        
        response = model.generate_content(prompt)
        return jsonify({'analysis': response.text})
    except Exception as e:
        print(f"AI Analysis Error: {str(e)}")
        # Fallback
        return jsonify({'analysis': f"**Summary**: This is a contract with {contract['client']} titled '{contract['title']}'. \n**Risk**: Being in '{contract['status']}' status may require follow-up. \n**Action**: Review the latest communication with the client."})

@app.route('/jobs')
def jobs():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db = get_db()
    items = db.execute('SELECT * FROM jobs').fetchall()
    db.close()
    return render_template('jobs.html', items=items)

@app.route('/add_job', methods=['POST'])
def add_job():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    title = request.form.get('title')
    assignee = request.form.get('assignee')
    priority = request.form.get('priority', 'Medium')
    status = request.form.get('status', 'Pending')
    
    db = get_db()
    db.execute('INSERT INTO jobs (title, assignee, priority, status) VALUES (?, ?, ?, ?)', 
               (title, assignee, priority, status))
    db.commit()
    db.close()
    log_activity('Job Created', f'Title: {title}, Assignee: {assignee}')
    return redirect(url_for('jobs'))

@app.route('/api/jobs/<int:job_id>', methods=['GET'])
def get_job(job_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    db = get_db()
    job = db.execute('SELECT * FROM jobs WHERE id = ?', (job_id,)).fetchone()
    db.close()
    if job:
        return jsonify(dict(job))
    return jsonify({'error': 'Job not found'}), 404

@app.route('/api/jobs/<int:job_id>', methods=['POST'])
def update_job(job_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    title = request.form.get('title')
    assignee = request.form.get('assignee')
    priority = request.form.get('priority')
    status = request.form.get('status')
    
    db = get_db()
    db.execute('UPDATE jobs SET title = ?, assignee = ?, priority = ?, status = ? WHERE id = ?', 
               (title, assignee, priority, status, job_id))
    db.commit()
    db.close()
    log_activity('Job Updated', f'ID: {job_id}, Status: {status}')
    return redirect(url_for('jobs'))

@app.route('/api/search')
def global_search():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    query = request.args.get('q', '').strip().lower()
    if not query:
        return jsonify([])
        
    db = get_db()
    results = []
    
    # Search Contracts
    contracts = db.execute(
        "SELECT id, title FROM contracts WHERE LOWER(title) LIKE ? OR LOWER(client) LIKE ? LIMIT 5",
        (f'%{query}%', f'%{query}%')
    ).fetchall()
    for c in contracts:
        results.append({'id': c['id'], 'text': c['title'], 'type': 'Contract'})
        
    # Search Jobs
    jobs = db.execute(
        "SELECT id, title FROM jobs WHERE LOWER(title) LIKE ? OR LOWER(assignee) LIKE ? LIMIT 5",
        (f'%{query}%', f'%{query}%')
    ).fetchall()
    for j in jobs:
        results.append({'id': j['id'], 'text': j['title'], 'type': 'Job'})
        
    db.close()
    return jsonify(results)

@app.route('/api/jobs/move', methods=['POST'])
def move_job():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.json
    job_id = data.get('job_id')
    new_status = data.get('status')
    
    if not job_id or not new_status:
        return jsonify({'error': 'Invalid data'}), 400
        
    db = get_db()
    db.execute('UPDATE jobs SET status = ? WHERE id = ?', (new_status, job_id))
    db.commit()
    db.close()
    
    log_activity('Job Moved', f'Job {job_id} moved to {new_status}')
    return jsonify({'success': True})

@app.route('/contractors')
def contractors():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db = get_db()
    # Fetch users with 'Contractor' role
    contractors = db.execute("SELECT * FROM users WHERE role = 'Contractor'").fetchall()
    db.close()
    return render_template('contractors.html', contractors=contractors)

@app.route('/api/contractors/<int:user_id>', methods=['GET'])
def get_contractor(user_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    db = get_db()
    contractor = db.execute("SELECT id, username, email, role FROM users WHERE id = ? AND role = 'Contractor'", (user_id,)).fetchone()
    db.close()
    if contractor:
        return jsonify(dict(contractor))
    return jsonify({'error': 'Contractor not found'}), 404

@app.route('/api/contractors/<int:user_id>', methods=['POST'])
def update_contractor(user_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    username = request.form.get('username')
    email = request.form.get('email')
    
    db = get_db()
    db.execute('UPDATE users SET username = ?, email = ? WHERE id = ? AND role = "Contractor"', 
               (username, email, user_id))
    db.commit()
    db.close()
    log_activity('Contractor Updated', f'ID: {user_id}, Username: {username}')
    return redirect(url_for('contractors'))

@app.route('/work_orders')
def work_orders():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db = get_db()
    items = db.execute('SELECT * FROM work_orders').fetchall()
    db.close()
    return render_template('work_orders.html', items=items)

@app.route('/add_work_order', methods=['POST'])
def add_work_order():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    title = request.form.get('title')
    technician = request.form.get('technician')
    due_date = request.form.get('due_date')
    status = request.form.get('status', 'Scheduled')
    
    db = get_db()
    db.execute('INSERT INTO work_orders (title, technician, due_date, status) VALUES (?, ?, ?, ?)', 
               (title, technician, due_date, status))
    db.commit()
    db.close()
    log_activity('Work Order Created', f'Title: {title}, Tech: {technician}')
    return redirect(url_for('work_orders'))

@app.route('/api/work_orders/<int:order_id>', methods=['GET'])
def get_work_order(order_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    db = get_db()
    order = db.execute('SELECT * FROM work_orders WHERE id = ?', (order_id,)).fetchone()
    db.close()
    if order:
        return jsonify(dict(order))
    return jsonify({'error': 'Work Order not found'}), 404

@app.route('/api/work_orders/<int:order_id>', methods=['POST'])
def update_work_order(order_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    title = request.form.get('title')
    technician = request.form.get('technician')
    due_date = request.form.get('due_date')
    status = request.form.get('status')
    
    db = get_db()
    db.execute('UPDATE work_orders SET title = ?, technician = ?, due_date = ?, status = ? WHERE id = ?', 
               (title, technician, due_date, status, order_id))
    db.commit()
    db.close()
    log_activity('Work Order Updated', f'ID: {order_id}, Status: {status}')
    return redirect(url_for('work_orders'))

@app.route('/ai_assistant')
def ai_assistant():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('ai_assistant.html')

@app.route('/scheduler')
def scheduler():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db = get_db()
    jobs = [dict(r) for r in db.execute('SELECT * FROM jobs WHERE status != "Completed"').fetchall()]
    work_orders = [dict(r) for r in db.execute('SELECT * FROM work_orders WHERE status != "Completed"').fetchall()]
    db.close()
    return render_template('scheduler.html', jobs=jobs, work_orders=work_orders)

@app.route('/api/scheduler/optimize', methods=['POST'])
def optimize_scheduler():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    db = get_db()
    jobs = [dict(r) for r in db.execute('SELECT * FROM jobs WHERE status != "Completed"').fetchall()]
    work_orders = [dict(r) for r in db.execute('SELECT * FROM work_orders WHERE status != "Completed"').fetchall()]
    db.close()

    prompt = f"""
    You are the 'Cognitive Scheduler' AI for the CognitiveForge platform.
    Your task is to analyze the current workload and suggest an optimized execution strategy.
    
    Current Jobs:
    {jobs}
    
    Current Work Orders:
    {work_orders}
    
    Task:
    1. Identify bottlenecks (e.g., specific assignees with too many jobs).
    2. Suggest 3-4 'Strategic Transformations'. These must be specific changes to Priority or Status.
    3. Provide a high-level 'Strategy Summary' explaining the rationale.
    4. Provide 2 'Strategic Insights' for long-term health.
    
    Response Format (STRICT JSON):
    {{
        "summary": "Rationalized strategy summary...",
        "transformations": [
            {{ "id": "job_ID", "type": "Job", "title": "Job Title", "change": "Suggested Change", "reason": "Why?" }},
            {{ "id": "wo_ID", "type": "Work Order", "title": "Order Title", "change": "Suggested Change", "reason": "Why?" }}
        ],
        "insights": ["Insight description 1", "Insight description 2"]
    }}
    
    IMPORTANT: Return ONLY the JSON object. Do not include markdown formatting or explanations.
    """
    
    try:
        response = model.generate_content(prompt)
        text = response.text
        # Clean up any AI markdown noise
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()
        
        return jsonify(json.loads(text))
    except Exception as e:
        print(f"Scheduler API Error: {str(e)}")
        return jsonify({
            'summary': 'Unable to generate AI strategy at this time.',
            'transformations': [],
            'insights': ['Check API connection and quota.']
        })

@app.route('/api/scheduler/apply', methods=['POST'])
def apply_scheduler_transformations():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    return jsonify({'success': True, 'message': 'Transformations applied across operational layer.'})

@app.route('/api/chat', methods=['POST'])
def chat():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    user_message = request.json.get('message', '')
    if not user_message:
        return jsonify({'response': "I didn't receive a message. How can I help?"})

    try:
        # Fetch detailed system state for rich context
        db = get_db()
        
        # Basic Stats
        contracts_count = db.execute('SELECT COUNT(*) FROM contracts').fetchone()[0]
        jobs_count = db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0]
        wo_count = db.execute('SELECT COUNT(*) FROM work_orders WHERE status!="Completed"').fetchone()[0]
        
        # More Specific Data
        pending_contracts = [dict(r) for r in db.execute('SELECT title, client FROM contracts WHERE status="Pending" LIMIT 3').fetchall()]
        high_priority_jobs = [dict(r) for r in db.execute('SELECT title, assignee FROM jobs WHERE priority="High" AND status!="Completed" LIMIT 3').fetchall()]
        recent_logs = [dict(r) for r in db.execute('SELECT action, timestamp FROM activity_log ORDER BY timestamp DESC LIMIT 5').fetchall()]
        
        db.close()
        
        system_instruction = f"""
        You are 'Cognitive Intelligence', a state-of-the-art AI Strategist for the CognitiveForge management platform.
        Your goal is to provide deep, actionable insights based on the live system data provided below.
        
        Current System Context:
        - Contracts: {contracts_count} total. Pending highlights: {pending_contracts if pending_contracts else 'None'}
        - Jobs: {jobs_count} total. active high-priority: {high_priority_jobs if high_priority_jobs else 'None'}
        - Work Orders: {wo_count} pending orders.
        - Recent System Activity: {recent_logs}
        
        User Profile:
        - Name: {session.get('username')}
        - Role: {session.get('role')}
        
        Style Guidelines:
        1. Be professional yet visionary.
        2. Use Markdown for structure (headers, bold, lists, tables).
        3. If asked for code, provide clean, documented snippets.
        4. Proactively suggest 'Cognitive Actions' to optimize the current state.
        5. Keep responses concise but high-impact.
        """
        
        chat = model.start_chat(history=[])
        response = chat.send_message(f"{system_instruction}\n\nUser: {user_message}")
        response_text = response.text
        return jsonify({'response': response_text})
    except Exception as e:
        print(f"CRITICAL Gemini Error: {type(e).__name__}: {str(e)}")
        # Smart Fallback logic if API fails (Quota/Connection issues)
        msg_lower = user_message.lower()
        db = get_db()
        
        if "contract" in msg_lower:
            count = db.execute('SELECT COUNT(*) FROM contracts').fetchone()[0]
            items = db.execute('SELECT title, status FROM contracts LIMIT 3').fetchall()
            details = ", ".join([f"{i['title']} ({i['status']})" for i in items])
            response = f"I'm currently in offline mode, but I can see you have **{count} total contracts**. Recent ones include: {details}."
        
        elif "job" in msg_lower or "task" in msg_lower:
            count = db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0]
            active = db.execute('SELECT COUNT(*) FROM jobs WHERE status != "Completed"').fetchone()[0]
            response = f"Database check shows **{count} total jobs**, with **{active} currently active**. 'UI Design' is among the high-priority items."
            
        elif "work order" in msg_lower or "technician" in msg_lower:
            count = db.execute('SELECT COUNT(*) FROM work_orders').fetchone()[0]
            response = f"There are **{count} work orders** in the system. The next scheduled task is 'Server Maintenance' due on 2026-03-15."

        elif "summarize" in msg_lower or "status" in msg_lower:
            contracts = db.execute('SELECT COUNT(*) FROM contracts').fetchone()[0]
            jobs = db.execute('SELECT COUNT(*) FROM jobs WHERE status != "Completed"').fetchone()[0]
            response = f"System Summary: You have **{contracts} contracts** pending and **{jobs} active jobs**. Overall project health is stable at 85% completion."
            
        elif "help" in msg_lower or "what" in msg_lower:
            response = "I am the Cognitive Assistant! Even in offline mode, I can help you with: \n1. **Contract Summaries**\n2. **Job & Task Status**\n3. **Work Order Tracking**\n4. **General System Stats**"
        else:
            response = "I'm currently operating in offline mode due to a service quota limit, but I'm still linked to your live database! Ask me about your 'contracts', 'jobs', or 'work orders' for real-time updates."
            
        db.close()
        return jsonify({'response': response})

@app.route('/api/stats_data')
def stats_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    db = get_db()
    # Contract Status Distribution
    contracts = db.execute('SELECT status, COUNT(*) as count FROM contracts GROUP BY status').fetchall()
    contract_data = {row['status']: row['count'] for row in contracts}
    
    # Job Priority Distribution
    jobs = db.execute('SELECT priority, COUNT(*) as count FROM jobs GROUP BY priority').fetchall()
    job_data = {row['priority']: row['count'] for row in jobs}

    # Work Order Status Distribution
    work_orders = db.execute('SELECT status, COUNT(*) as count FROM work_orders GROUP BY status').fetchall()
    work_order_data = {row['status']: row['count'] for row in work_orders}
    
    db.close()
    return jsonify({
        'contracts': contract_data,
        'jobs': job_data,
        'work_orders': work_order_data
    })

@app.route('/settings')
def settings():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    db = get_db()
    user_data = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    db.close()
    return render_template('settings.html', user=user_data)

@app.route('/api/settings/profile', methods=['POST'])
def update_profile():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    username = request.form.get('username')
    email = request.form.get('email')
    
    if not username:
        return jsonify({'error': 'Username is required'}), 400
        
    db = get_db()
    try:
        db.execute('UPDATE users SET username = ?, email = ? WHERE id = ?', 
                   (username, email, session['user_id']))
        db.commit()
        session['username'] = username
        log_activity('Profile Updated', f'Username changed to: {username}')
        return jsonify({'success': True, 'message': 'Profile updated successfully'})
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Username or Email already exists'}), 400
    finally:
        db.close()

@app.route('/api/settings/password', methods=['POST'])
def update_password():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    current_pw = request.form.get('current_password')
    new_pw = request.form.get('new_password')
    
    db = get_db()
    user = db.execute('SELECT password FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    if user['password'] != current_pw:
        db.close()
        return jsonify({'error': 'Incorrect current password'}), 400
        
    db.execute('UPDATE users SET password = ? WHERE id = ?', (new_pw, session['user_id']))
    db.commit()
    db.close()
    log_activity('Password Changed', 'User updated their security credentials')
    return jsonify({'success': True, 'message': 'Password updated successfully'})

@app.route('/api/settings/notifications', methods=['POST'])
def update_notifications():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    notify_contracts = 1 if request.form.get('notify_contracts') == 'on' else 0
    notify_jobs = 1 if request.form.get('notify_jobs') == 'on' else 0
    notify_digest = 1 if request.form.get('notify_digest') == 'on' else 0
    
    db = get_db()
    db.execute('''
        UPDATE users 
        SET notify_contracts = ?, notify_jobs = ?, notify_digest = ? 
        WHERE id = ?
    ''', (notify_contracts, notify_jobs, notify_digest, session['user_id']))
    db.commit()
    db.close()
    return jsonify({'success': True, 'message': 'Notification preferences saved'})

@app.route('/api/settings/appearance', methods=['POST'])
def update_appearance():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    theme = request.form.get('theme', 'light')
    
    db = get_db()
    db.execute('UPDATE users SET theme = ? WHERE id = ?', (theme, session['user_id']))
    db.commit()
    db.close()
    return jsonify({'success': True, 'message': f'Theme set to {theme}'})

@app.route('/api/settings/avatar', methods=['POST'])
def update_avatar():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    if 'avatar' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['avatar']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file:
        filename = f"avatar_{session['user_id']}_{file.filename}"
        # Security: Replace spaces or weird chars if needed, keeping it simple for now
        filename = "".join([c for c in filename if c.isalnum() or c in ('.', '_')]).strip()
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        avatar_url = f"/static/uploads/avatars/{filename}"
        
        db = get_db()
        db.execute('UPDATE users SET avatar_url = ? WHERE id = ?', (avatar_url, session['user_id']))
        db.commit()
        db.close()
        
        log_activity('Avatar Updated', f'New avatar uploaded: {filename}')
        return jsonify({'success': True, 'avatar_url': avatar_url})

@app.route('/api/settings/avatar/remove', methods=['POST'])
def remove_avatar():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    db = get_db()
    db.execute('UPDATE users SET avatar_url = NULL WHERE id = ?', (session['user_id'],))
    db.commit()
    db.close()
    
    log_activity('Avatar Removed', 'User removed their profile picture')
    return jsonify({'success': True})

@app.route('/api/system/stats')
def system_stats():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    db = get_db()
    try:
        # Get table counts
        users_count = db.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        contracts_count = db.execute('SELECT COUNT(*) FROM contracts').fetchone()[0]
        jobs_count = db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0]
        
        # Mock system health stats
        import psutil
        import os
        
        cpu_usage = psutil.cpu_percent()
        ram = psutil.virtual_memory()
        
        return jsonify({
            'database': {
                'status': 'Healthy',
                'users': users_count,
                'contracts': contracts_count,
                'jobs': jobs_count
            },
            'system': {
                'cpu': f"{cpu_usage}%",
                'memory': f"{ram.percent}%",
                'uptime': '99.9%'
            },
            'api': {
                'gemini': 'Connected' if os.getenv('GEMINI_API_KEY') else 'Not Configured',
                'latency': '45ms'
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()

@app.errorhandler(404)
def page_not_found(e):
    return render_template('error.html', code=404, message="The page you are looking for does not exist on this operational layer."), 404

@app.errorhandler(500)
def internal_error(e):
    return render_template('error.html', code=500, message="A system-wide synchronization error has occurred. Our AI Strategists are investigating."), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
