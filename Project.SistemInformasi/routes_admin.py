from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
import mysql.connector

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def get_db_connection():
    return mysql.connector.connect(
        host=current_app.config['DB_HOST'],
        user=current_app.config['DB_USER'],
        password=current_app.config['DB_PASSWORD'],
        database=current_app.config['DB_NAME']
    )

def admin_required(f):
    """Decorator untuk memblokir akses selain Admin"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'Admin':
            flash('Akses ditolak! Halaman ini khusus Admin.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# --- ROUTES ---

@admin_bp.route('/dashboard')
@admin_required
def dashboard_admin():
    return render_template('admin/dashboard.html')

@admin_bp.route('/users', methods=['GET', 'POST'])
@admin_required
def kelola_user():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Logika Tambah User (POST)
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        nama = request.form['nama']
        role = request.form['role']
        
        try:
            cursor.execute("INSERT INTO users (username, password, nama_lengkap, role) VALUES (%s, %s, %s, %s)", 
                           (username, password, nama, role))
            conn.commit()
            flash('User berhasil ditambahkan!', 'success')
        except mysql.connector.Error as err:
            flash(f'Gagal menambah user: {err}', 'danger')

    # Ambil Data User untuk Ditampilkan (GET)
    cursor.execute("SELECT * FROM users ORDER BY id_user DESC")
    data_users = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/data_user.html', users=data_users)

@admin_bp.route('/users/delete/<int:id_user>')
@admin_required
def hapus_user(id_user):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM users WHERE id_user = %s", (id_user,))
    conn.commit()
    
    cursor.close()
    conn.close()
    
    flash('User berhasil dihapus.', 'warning')
    return redirect(url_for('admin.kelola_user'))

# --- TAMBAHKAN INI DI routes_admin.py ---

@admin_bp.route('/karyawan', methods=['GET', 'POST'])
@admin_required
def kelola_karyawan():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Logika Tambah Karyawan (POST)
    if request.method == 'POST':
        nik = request.form['nik']
        nama = request.form['nama']
        jabatan = request.form['jabatan']
        tgl_masuk = request.form['tgl_masuk']
        
        try:
            cursor.execute("""
                INSERT INTO karyawan (nik, nama_karyawan, jabatan_sekarang, tanggal_masuk) 
                VALUES (%s, %s, %s, %s)
            """, (nik, nama, jabatan, tgl_masuk))
            conn.commit()
            flash('Data Karyawan berhasil ditambahkan!', 'success')
        except mysql.connector.Error as err:
            flash(f'Gagal menambah karyawan: {err}', 'danger')

    # Ambil Data Karyawan untuk Ditampilkan (GET)
    cursor.execute("SELECT * FROM karyawan ORDER BY nama_karyawan ASC")
    data_karyawan = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    # Kita perlu buat file HTML baru untuk ini
    return render_template('admin/data_karyawan.html', karyawan=data_karyawan)

@admin_bp.route('/karyawan/delete/<int:id_karyawan>')
@admin_required
def hapus_karyawan(id_karyawan):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM karyawan WHERE id_karyawan = %s", (id_karyawan,))
    conn.commit()
    cursor.close()
    conn.close()
    
    flash('Data Karyawan berhasil dihapus.', 'warning')
    return redirect(url_for('admin.kelola_karyawan'))

@admin_bp.route('/users/edit/<int:id_user>', methods=['GET', 'POST'])
@admin_required
def edit_user(id_user):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        username = request.form['username']
        nama = request.form['nama']
        role = request.form['role']
        password_baru = request.form['password']

        # Logika Update: Cek apakah password diganti atau tidak
        if password_baru:
            query = "UPDATE users SET username=%s, nama_lengkap=%s, role=%s, password=%s WHERE id_user=%s"
            val = (username, nama, role, password_baru, id_user)
        else:
            query = "UPDATE users SET username=%s, nama_lengkap=%s, role=%s WHERE id_user=%s"
            val = (username, nama, role, id_user)
        
        try:
            cursor.execute(query, val)
            conn.commit()
            flash('Data User berhasil diperbarui!', 'success')
            return redirect(url_for('admin.kelola_user'))
        except mysql.connector.Error as err:
            flash(f'Gagal update: {err}', 'danger')

    # Ambil data user yang mau diedit
    cursor.execute("SELECT * FROM users WHERE id_user = %s", (id_user,))
    user = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/form_edit_user.html', user=user)

# --- RUTE KELOLA KRITERIA & SUB KRITERIA ---

@admin_bp.route('/kriteria')
@admin_required
def kelola_kriteria():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Ambil Kriteria Utama (K1, K2)
    cursor.execute("SELECT * FROM kriteria")
    kriteria = cursor.fetchall()
    
    # Ambil Sub Kriteria (SK11, dll) lengkap dengan nama induknya
    cursor.execute("""
        SELECT s.*, k.nama_kriteria 
        FROM sub_kriteria s
        JOIN kriteria k ON s.id_kriteria = k.id_kriteria
        ORDER BY s.kode_sub ASC
    """)
    sub_kriteria = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('admin/data_kriteria.html', kriteria=kriteria, sub_kriteria=sub_kriteria)

@admin_bp.route('/sub_kriteria/add', methods=['POST'])
@admin_required
def tambah_sub_kriteria():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    id_kriteria = request.form['id_kriteria']
    kode = request.form['kode']
    nama = request.form['nama']
    target = request.form['target']
    tipe = request.form['tipe']
    
    cursor.execute("""
        INSERT INTO sub_kriteria (id_kriteria, kode_sub, nama_sub, nilai_standar, tipe_factor)
        VALUES (%s, %s, %s, %s, %s)
    """, (id_kriteria, kode, nama, target, tipe))
    
    conn.commit()
    cursor.close()
    conn.close()
    flash('Sub Kriteria berhasil ditambahkan.', 'success')
    return redirect(url_for('admin.kelola_kriteria'))

@admin_bp.route('/sub_kriteria/delete/<int:id_sub>')
@admin_required
def hapus_sub_kriteria(id_sub):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sub_kriteria WHERE id_sub = %s", (id_sub,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Sub Kriteria dihapus.', 'warning')
    return redirect(url_for('admin.kelola_kriteria'))

@admin_bp.route('/bobot_gap', methods=['GET', 'POST'])
@admin_required
def kelola_bobot_gap():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Tambah Bobot Baru
    if request.method == 'POST':
        selisih = request.form['selisih']
        bobot = request.form['bobot']
        ket = request.form['keterangan']
        
        try:
            cursor.execute("INSERT INTO bobot_gap (selisih, bobot_nilai, keterangan) VALUES (%s, %s, %s)", 
                           (selisih, bobot, ket))
            conn.commit()
            flash('Bobot GAP ditambahkan.', 'success')
        except:
            flash('Gagal. Selisih mungkin sudah ada.', 'danger')

    # Ambil Data
    cursor.execute("SELECT * FROM bobot_gap ORDER BY selisih ASC")
    data_gap = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('admin/data_bobot_gap.html', gaps=data_gap)

@admin_bp.route('/bobot_gap/delete/<int:id_gap>')
@admin_required
def hapus_bobot_gap(id_gap):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM bobot_gap WHERE id_gap = %s", (id_gap,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Bobot GAP dihapus.', 'warning')
    return redirect(url_for('admin.kelola_bobot_gap'))