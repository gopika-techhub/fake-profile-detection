import os
import sqlite3
import pandas as pd
import numpy as np
import joblib
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'fake_prof_secret'
DB_NAME = "fake_profiles.db"
MODEL_PATH = "models/fake_profile_model.pkl"
SCALER_PATH = "models/scaler.pkl"
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Ensure directories
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Load Model
model = None
scaler = None
if os.path.exists(MODEL_PATH) and os.path.exists(SCALER_PATH):
    model = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
else:
    print("Warning: Model or Scaler not found.")

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

@app.route('/')
def index():
    conn = get_db_connection()
    # Dashboard Stats
    total = conn.execute("SELECT COUNT(*) FROM detection_results").fetchone()[0]
    fakes = conn.execute("SELECT COUNT(*) FROM detection_results WHERE predicted_label = 'Fake'").fetchone()[0]
    recent = conn.execute("""
        SELECT u.username, r.predicted_label, r.probability_score, r.detected_on 
        FROM detection_results r
        JOIN users u ON r.user_id = u.user_id
        ORDER BY r.detected_on DESC LIMIT 5
    """).fetchall()
    conn.close()
    return render_template('index.html', total=total, fakes=fakes, recent=recent)

@app.route('/detect', methods=['GET', 'POST'])
def detect():
    if request.method == 'POST':
        try:
            # Check for Profile Fetch simulation (TC5)
            username_fetch = request.form.get('fetch_username')
            if username_fetch:
                # Simulate API fetch
                # For demo, just pre-fill based on known seed data or random
                conn = get_db_connection()
                existing = conn.execute("SELECT * FROM users u JOIN profile_features f ON u.user_id = f.user_id WHERE u.username=?", (username_fetch,)).fetchone()
                conn.close()
                if existing:
                    return render_template('detect.html', prefill=existing, msg="Profile data fetched successfully!")
                else:
                    flash("User not found in social graph.", 'warning')

            # Prediction Logic
            username = request.form.get('username', 'Unknown')
            bio_len = int(request.form['bio_length'])
            n_posts = int(request.form['num_posts'])
            avg_len = float(request.form['avg_post_length'])
            n_friends = int(request.form['num_friends'])
            act_freq = float(request.form['activity_freq'])
            ling_score = float(request.form['linguistic_score'])
            net_dens = float(request.form['network_density'])
            
            # Prepare Vector
            features = np.array([[bio_len, n_posts, avg_len, n_friends, act_freq, ling_score, net_dens]])
            if scaler and model:
                features_scaled = scaler.transform(features)
                prob = model.predict_proba(features_scaled)[0][1] # Prob of Class 1 (Fake)
                pred = "Fake" if prob > 0.5 else "Genuine"
                prob_score = round(prob if pred == "Fake" else 1-prob, 4)
            else:
                pred = "Error"
                prob_score = 0.0
            
            # Save to DB
            conn = get_db_connection()
            cur = conn.cursor()
            
            # Upsert User
            cur.execute("SELECT user_id FROM users WHERE username = ?", (username,))
            row = cur.fetchone()
            if row:
                uid = row['user_id']
            else:
                cur.execute("INSERT INTO users (username, account_type) VALUES (?, ?)", (username, 'Unknown'))
                uid = cur.lastrowid
            
            # Save Profile Features for future analysis
            cur.execute("""
                INSERT INTO profile_features (user_id, bio_length, num_posts, avg_post_length, num_friends, activity_freq, linguistic_score, network_density, last_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (uid, bio_len, n_posts, avg_len, n_friends, act_freq, ling_score, net_dens, datetime.now().date()))

            # Save Detection Result
            cur.execute("INSERT INTO detection_results (user_id, predicted_label, probability_score, detected_on) VALUES (?, ?, ?, ?)",
                        (uid, pred, float(prob_score), datetime.now()))
            
            conn.commit()
            conn.close()
            
            flash(f"Profile analyzed: {pred} ({int(prob_score*100)}%)", 'danger' if pred == 'Fake' else 'success')
            return render_template('result.html', username=username, label=pred, score=prob_score, data=request.form)
            
        except Exception as e:
            flash(f"Error: {e}", 'danger')
            
    return render_template('detect.html')

@app.route('/upload_batch', methods=['POST'])
def upload_batch():
    if 'file' not in request.files:
        flash('No file part', 'danger')
        return redirect(url_for('detect'))
    file = request.files['file']
    if file.filename == '':
        flash('No selected file', 'danger')
        return redirect(url_for('detect'))
        
    if file:
        filename = secure_filename(file.filename)
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(path)
        
        try:
            df = pd.read_csv(path)
            results = []
            conn = get_db_connection()
            cur = conn.cursor()
            
            for index, row in df.iterrows():
                # Expected CSV cols: username, bio_length, num_posts, avg_post_length, num_friends, activity_freq, linguistic_score, network_density
                uname = row.get('username', f'user_{index}')
                feats = np.array([[
                    row['bio_length'], row['num_posts'], row['avg_post_length'],
                    row['num_friends'], row['activity_freq'], row['linguistic_score'], row['network_density']
                ]])
                
                if scaler and model:
                    f_scaled = scaler.transform(feats)
                    prob = model.predict_proba(f_scaled)[0][1]
                    lbl = "Fake" if prob > 0.5 else "Genuine"
                    score = prob if lbl == "Fake" else 1-prob
                else:
                    lbl = "Error"
                    score = 0
                
                # Save
                cur.execute("SELECT user_id FROM users WHERE username = ?", (uname,))
                u_row = cur.fetchone()
                if u_row:
                    uid = u_row['user_id']
                else:
                    cur.execute("INSERT INTO users (username) VALUES (?)", (uname,))
                    uid = cur.lastrowid
                
                cur.execute("INSERT INTO detection_results (user_id, predicted_label, probability_score, detected_on) VALUES (?, ?, ?, ?)",
                            (uid, lbl, float(score), datetime.now()))
                
                results.append({'username': uname, 'label': lbl, 'score': round(score, 2)})
            
            conn.commit()
            conn.close()
            return render_template('batch_result.html', results=results)
            
        except Exception as e:
            flash(f"Error processing CSV: {e}", 'danger')
            return redirect(url_for('detect'))

    return redirect(url_for('detect'))

@app.route('/analysis')
def analysis():
    conn = get_db_connection()
    # Get distribution stats
    dist = conn.execute("SELECT predicted_label, COUNT(*) as count FROM detection_results GROUP BY predicted_label").fetchall()
    
    # Get daily detection trends
    trends = conn.execute("""
        SELECT strftime('%Y-%m-%d', detected_on) as day, COUNT(*) as count 
        FROM detection_results 
        GROUP BY day 
        ORDER BY day DESC LIMIT 7
    """).fetchall()
    
    # Get feature averages for Fakes vs Genuine (Advanced Feature)
    avg_features = conn.execute("""
        SELECT r.predicted_label, 
               AVG(f.bio_length) as avg_bio, 
               AVG(f.num_posts) as avg_posts,
               AVG(f.num_friends) as avg_friends,
               AVG(f.activity_freq) as avg_freq
        FROM detection_results r
        JOIN profile_features f ON r.user_id = f.user_id
        GROUP BY r.predicted_label
    """).fetchall()
    
    # Get Role Distribution (Prompt 1)
    try:
        roles = conn.execute("SELECT role, COUNT(*) as count FROM users GROUP BY role").fetchall()
        role_dist = {row['role']: row['count'] for row in roles}
    except sqlite3.OperationalError:
        role_dist = {}
    
    # Ensure all required roles are present
    for r in ['Admin', 'Employee', 'Manager', 'Customer', 'Guest']:
        if r not in role_dist:
            role_dist[r] = 0

    # Get Risk Levels (Prompt 2)
    # Aggregate probability_score into Low, Medium, High, Critical
    risk_data = conn.execute("""
        SELECT 
            CASE 
                WHEN probability_score < 0.25 THEN 'Low Risk'
                WHEN probability_score < 0.50 THEN 'Medium Risk'
                WHEN probability_score < 0.75 THEN 'High Risk'
                ELSE 'Critical Risk'
            END as risk_level,
            COUNT(*) as count
        FROM detection_results
        GROUP BY risk_level
    """).fetchall()
    
    risk_dist = {row['risk_level']: row['count'] for row in risk_data}
    # Ensure all risk levels are present
    for lvl in ['Low Risk', 'Medium Risk', 'High Risk', 'Critical Risk']:
        if lvl not in risk_dist:
            risk_dist[lvl] = 0
    
    conn.close()
    
    # Create a base dict with default zeros/empty dicts
    dist_dict = {'Genuine': 0, 'Fake': 0}
    for row in dist:
        dist_dict[row['predicted_label']] = row['count']

    avgs_dict = {
        'Genuine': {'avg_bio': 0, 'avg_posts': 0, 'avg_friends': 0, 'avg_freq': 0},
        'Fake': {'avg_bio': 0, 'avg_posts': 0, 'avg_friends': 0, 'avg_freq': 0}
    }
    for row in avg_features:
        avgs_dict[row['predicted_label']] = dict(row)
    
    # Convert to dict for easier template access
    stats = {
        'dist': dist_dict,
        'trends': [{'day': row['day'], 'count': row['count']} for row in trends][::-1],
        'avgs': avgs_dict,
        'role_dist': role_dist,
        'risk_dist': risk_dist
    }
    
    return render_template('analysis.html', stats=stats)

@app.route('/how-it-works')
def how_it_works():
    return render_template('how_it_works.html')

@app.route('/history')
def history():
    conn = get_db_connection()
    all_results = conn.execute("""
        SELECT u.username, r.predicted_label, r.probability_score, r.detected_on 
        FROM detection_results r
        JOIN users u ON r.user_id = u.user_id
        ORDER BY r.detected_on DESC
    """).fetchall()
    conn.close()
    return render_template('history.html', results=all_results)

if __name__ == '__main__':
    app.run(debug=True, port=5001)
