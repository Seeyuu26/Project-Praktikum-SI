from flask import Flask, render_template, session, g, redirect, url_for 
import mysql.connector
from config import Config
from threading import Timer
import webbrowser
from routes_auth import auth_bp       
from routes_admin import admin_bp     
from routes_penilaian import penilaian_bp 
from routes_laporan import laporan_bp
import os

# Inisialisasi Aplikasi Flask
app = Flask(__name__)
app.config.from_object(Config)

# --- REGISTRASI BLUEPRINT ---
app.register_blueprint(auth_bp)       
app.register_blueprint(admin_bp)
app.register_blueprint(penilaian_bp)
app.register_blueprint(laporan_bp)

# --- KONFIGURASI DATABASE GLOBAL ---

def get_db():
    if 'db' not in g:
        g.db = mysql.connector.connect(
            host=app.config['DB_HOST'],
            user=app.config['DB_USER'],
            password=app.config['DB_PASSWORD'],
            database=app.config['DB_NAME']
        )
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()

# --- RUTE UTAMA ---

@app.route('/')
def index():
    # PERBAIKAN: Jangan tampilkan tes koneksi lagi.
    # Langsung arahkan (redirect) ke halaman login.
    return redirect(url_for('auth.login')) 

@app.route('/dashboard')
def dashboard():
    # Proteksi: Jika belum login, tendang ke halaman login
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    # Jika Admin, arahkan ke Dashboard khusus Admin
    if session['role'] == 'Admin':
        return redirect(url_for('admin.dashboard_admin'))
    
    # Jika Penilai/Lainnya, tampilkan dashboard umum
    return render_template('dashboard.html') 

# --- MENJALANKAN APLIKASI ---

def open_browser():
    # 2. LOGIKA BARU:
    # Cek apakah environment variable WERKZEUG_RUN_MAIN tidak ada.
    # Jika tidak ada, berarti ini adalah 'Main Process' (Proses Utama).
    # Maka, buka browser.
    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        webbrowser.open_new("http://127.0.0.1:5000")

if __name__ == '__main__':
    # Timer tetap sama
    Timer(1, open_browser).start()
    app.run(debug=True)