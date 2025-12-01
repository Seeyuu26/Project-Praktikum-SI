from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
import mysql.connector

# Membuat Blueprint untuk Auth
auth_bp = Blueprint('auth', __name__)

def get_db_connection():
    """Helper khusus untuk koneksi di dalam blueprint"""
    return mysql.connector.connect(
        host=current_app.config['DB_HOST'],
        user=current_app.config['DB_USER'],
        password=current_app.config['DB_PASSWORD'],
        database=current_app.config['DB_NAME']
    )

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    # Jika sudah login, lempar langsung ke dashboard (agar tidak login 2x)
    if 'user_id' in session:
        return redirect(url_for('dashboard')) # Kita akan buat rute dashboard nanti

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True) # dictionary=True agar hasil query berupa dict {'id': 1, ...}
        
        # Cari user berdasarkan username
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        
        cursor.close()
        conn.close()

        # Cek apakah user ada DAN password cocok
        # Catatan: Di project nyata, password harus di-hash (pake werkzeug.security). 
        # Di sini kita pakai plain text sesuai data dummy SQL sebelumnya ('12345').
        if user and user['password'] == password:
            # Simpan data penting ke SESSION (Browser)
            session['user_id'] = user['id_user']
            session['nama'] = user['nama_lengkap']
            session['role'] = user['role']
            
            flash('Login Berhasil!', 'success')
            return redirect(url_for('dashboard')) # Arahkan ke halaman utama
        else:
            flash('Username atau Password salah!', 'danger')
            
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    # Hapus semua data sesi
    session.clear()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('auth.login'))