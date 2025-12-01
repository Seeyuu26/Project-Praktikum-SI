from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
import mysql.connector

penilaian_bp = Blueprint('penilaian', __name__, url_prefix='/penilaian')

def get_db_connection():
    return mysql.connector.connect(
        host=current_app.config['DB_HOST'],
        user=current_app.config['DB_USER'],
        password=current_app.config['DB_PASSWORD'],
        database=current_app.config['DB_NAME']
    )

# --- ROUTES ---

@penilaian_bp.route('/')
def list_kandidat():
    # Proteksi
    if session.get('role') not in ['General Manager', 'HRD 1', 'HRD 2']:
        flash('Akses ditolak.', 'danger')
        return redirect(url_for('dashboard'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    id_penilai = session['user_id']

    # Ambil semua karyawan
    cursor.execute("SELECT * FROM karyawan ORDER BY nama_karyawan ASC")
    karyawan_list = cursor.fetchall()

    # Cek status penilaian untuk setiap karyawan
    for k in karyawan_list:
        # Cek apakah penilai ini sudah pernah input nilai untuk karyawan ini
        cursor.execute("""
            SELECT COUNT(*) as jumlah 
            FROM penilaian 
            WHERE id_karyawan = %s AND id_penilai = %s
        """, (k['id_karyawan'], id_penilai))
        
        hasil = cursor.fetchone()
        
        # Jika jumlah > 0, berarti sudah dinilai. Kita buat properti baru 'sudah_dinilai'
        k['sudah_dinilai'] = hasil['jumlah'] > 0
    
    cursor.close()
    conn.close()
    
    return render_template('penilaian/list_kandidat.html', karyawan=karyawan_list)

@penilaian_bp.route('/input/<int:id_karyawan>', methods=['GET', 'POST'])
def input_nilai(id_karyawan):
    # Proteksi Role
    if session.get('role') not in ['General Manager', 'HRD 1', 'HRD 2']:
        return redirect(url_for('dashboard'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    id_penilai = session['user_id'] # Ambil ID Penilai yang sedang login

    # 1. Ambil Data Karyawan
    cursor.execute("SELECT * FROM karyawan WHERE id_karyawan = %s", (id_karyawan,))
    karyawan = cursor.fetchone()

    # 2. Ambil Daftar Kriteria & Sub-Kriteria
    cursor.execute("""
        SELECT s.*, k.nama_kriteria 
        FROM sub_kriteria s
        JOIN kriteria k ON s.id_kriteria = k.id_kriteria
        ORDER BY k.id_kriteria ASC, s.id_sub ASC
    """)
    sub_kriteria = cursor.fetchall()

    # --- [BARU] 3. AMBIL NILAI LAMA (JIKA ADA) ---
    cursor.execute("""
        SELECT id_sub_kriteria, nilai_input 
        FROM penilaian 
        WHERE id_karyawan = %s AND id_penilai = %s
    """, (id_karyawan, id_penilai))
    data_nilai = cursor.fetchall()

    # Ubah format list ke dictionary agar mudah dipanggil di HTML
    # Contoh hasil: {1: 4, 2: 5, 3: 3} -> {id_sub: nilai}
    nilai_lama = {item['id_sub_kriteria']: item['nilai_input'] for item in data_nilai}

    # --- PROSES SIMPAN NILAI (POST) ---
    if request.method == 'POST':
        try:
            for item in sub_kriteria:
                id_sub = item['id_sub']
                nilai_input = request.form.get(f'nilai_{id_sub}')
                
                if nilai_input:
                    # Hapus nilai lama lalu insert baru (Cara paling aman)
                    cursor.execute("""
                        DELETE FROM penilaian 
                        WHERE id_karyawan=%s AND id_penilai=%s AND id_sub_kriteria=%s
                    """, (id_karyawan, id_penilai, id_sub))
                    
                    cursor.execute("""
                        INSERT INTO penilaian (id_karyawan, id_penilai, id_sub_kriteria, nilai_input)
                        VALUES (%s, %s, %s, %s)
                    """, (id_karyawan, id_penilai, id_sub, nilai_input))
            
            conn.commit()
            flash(f'Penilaian untuk {karyawan["nama_karyawan"]} berhasil disimpan!', 'success')
            return redirect(url_for('penilaian.list_kandidat'))
            
        except mysql.connector.Error as err:
            conn.rollback()
            flash(f'Terjadi Error: {err}', 'danger')

    cursor.close()
    conn.close()

    # Jangan lupa kirim 'nilai_lama' ke template
    return render_template('penilaian/form_input.html', 
                           karyawan=karyawan, 
                           sub_kriteria=sub_kriteria, 
                           nilai_lama=nilai_lama)