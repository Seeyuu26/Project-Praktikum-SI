from flask import Blueprint, render_template, session, redirect, url_for, flash, current_app
import mysql.connector
from algo_gdss import hitung_gap, get_bobot_gap, hitung_rata_rata_factor, hitung_nilai_total_aspek, hitung_nilai_akhir_gdss

laporan_bp = Blueprint('laporan', __name__, url_prefix='/laporan')

def get_db_connection():
    return mysql.connector.connect(
        host=current_app.config['DB_HOST'],
        user=current_app.config['DB_USER'],
        password=current_app.config['DB_PASSWORD'],
        database=current_app.config['DB_NAME']
    )

@laporan_bp.route('/ranking')
def hasil_ranking():
    # Proteksi: Hanya Pimpinan & Admin yang boleh lihat
    if session.get('role') not in ['Pimpinan', 'Admin']:
        flash('Akses ditolak.', 'danger')
        return redirect(url_for('dashboard'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # 1. AMBIL DATA REFERENSI (Bobot GAP & Sub Kriteria)
    # Ambil tabel bobot_gap untuk referensi konversi
    cursor.execute("SELECT * FROM bobot_gap")
    ref_gap_db = cursor.fetchall()
    # Ubah ke format dictionary biar gampang dicari: {0: 6.0, 1: 5.5, ...}
    ref_bobot = {item['selisih']: item['bobot_nilai'] for item in ref_gap_db}

    # Ambil target nilai & tipe factor (CF/SF) dari sub_kriteria
    cursor.execute("SELECT * FROM sub_kriteria")
    ref_sub = {item['id_sub']: item for item in cursor.fetchall()}

    # 2. AMBIL DATA KARYAWAN
    cursor.execute("SELECT * FROM karyawan")
    karyawan_list = cursor.fetchall()

    hasil_akhir = []

    # 3. LOOPING PROSES HITUNG (Per Karyawan)
    for k in karyawan_list:
        id_kary = k['id_karyawan']
        
        # Ambil semua nilai mentah untuk karyawan ini
        cursor.execute("SELECT * FROM penilaian WHERE id_karyawan = %s", (id_kary,))
        nilai_mentah = cursor.fetchall()

        if not nilai_mentah:
            continue # Skip jika belum dinilai sama sekali

        # Kelompokkan nilai berdasarkan Penilai (GM, HRD1, HRD2)
        # Struktur: skor_penilai[id_penilai][id_sub] = nilai_input
        skor_penilai = {} 
        for n in nilai_mentah:
            pid = n['id_penilai']
            sid = n['id_sub_kriteria']
            val = n['nilai_input']
            
            if pid not in skor_penilai: skor_penilai[pid] = {}
            skor_penilai[pid][sid] = val

        # Hitung Nilai Profil Matching per Penilai
        nilai_akhir_per_penilai = []

        for pid, skor_map in skor_penilai.items():
            # Tampung bobot hasil konversi GAP
            list_cf_sikap = []
            list_sf_sikap = []
            list_cf_intelektual = []
            list_sf_intelektual = []

            for sid, nilai_input in skor_map.items():
                target = ref_sub[sid]['nilai_standar']
                tipe = ref_sub[sid]['tipe_factor']
                id_kriteria = ref_sub[sid]['id_kriteria'] # 1=Sikap, 2=Intelektual

                # HITUNG GAP
                gap = hitung_gap(nilai_input, target)
                # KONVERSI KE BOBOT
                bobot = get_bobot_gap(gap, ref_bobot)

                # PISAHKAN CF / SF
                if id_kriteria == 1: # Sikap Kerja
                    if tipe == 'CF': list_cf_sikap.append(bobot)
                    else: list_sf_sikap.append(bobot)
                elif id_kriteria == 2: # Intelektual
                    if tipe == 'CF': list_cf_intelektual.append(bobot)
                    else: list_sf_intelektual.append(bobot)

            # Hitung Rata-rata CF & SF
            nci_sikap = hitung_rata_rata_factor(list_cf_sikap)
            nsi_sikap = hitung_rata_rata_factor(list_sf_sikap)
            nci_otak = hitung_rata_rata_factor(list_cf_intelektual)
            nsi_otak = hitung_rata_rata_factor(list_sf_intelektual)

            # Hitung Total Per Aspek
            total_sikap = hitung_nilai_total_aspek(nci_sikap, nsi_sikap)
            total_otak = hitung_nilai_total_aspek(nci_otak, nsi_otak)

            # Nilai Akhir Penilai Ini (Rata-rata Sikap & Otak)
            nilai_final_individu = (total_sikap + total_otak) / 2
            nilai_akhir_per_penilai.append(nilai_final_individu)

        # 4. HITUNG GDSS (Rata-rata dari 3 Penilai)
        if len(nilai_akhir_per_penilai) > 0:
            final_gdss = sum(nilai_akhir_per_penilai) / len(nilai_akhir_per_penilai)
        else:
            final_gdss = 0

        # Simpan ke list hasil
        k['nilai_akhir'] = round(final_gdss, 4)
        hasil_akhir.append(k)

    # 5. URUTKAN DARI TERBESAR (RANKING)
    hasil_akhir.sort(key=lambda x: x['nilai_akhir'], reverse=True)

    cursor.close()
    conn.close()

    return render_template('laporan/ranking.html', hasil=hasil_akhir)

@laporan_bp.route('/detail/<int:id_karyawan>')
def detail_perhitungan(id_karyawan):
    # Proteksi
    if session.get('role') not in ['Pimpinan', 'Admin']:
        return redirect(url_for('dashboard'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # 1. Ambil Data Karyawan
    cursor.execute("SELECT * FROM karyawan WHERE id_karyawan = %s", (id_karyawan,))
    karyawan = cursor.fetchone()

    # 2. Ambil Referensi (Bobot GAP & Sub Kriteria)
    cursor.execute("SELECT * FROM bobot_gap")
    ref_bobot = {item['selisih']: item['bobot_nilai'] for item in cursor.fetchall()}

    cursor.execute("SELECT * FROM sub_kriteria")
    # Simpan info lengkap sub kriteria
    ref_sub = {item['id_sub']: item for item in cursor.fetchall()}

    # 3. Ambil Nilai Mentah & Nama Penilai
    cursor.execute("""
        SELECT p.*, u.nama_lengkap as nama_penilai, u.role 
        FROM penilaian p
        JOIN users u ON p.id_penilai = u.id_user
        WHERE p.id_karyawan = %s
        ORDER BY u.role, p.id_sub_kriteria
    """, (id_karyawan,))
    nilai_raw = cursor.fetchall()

    # 4. Struktur Data untuk Tampilan
    # Kita kelompokkan berdasarkan Penilai -> Aspek (Sikap/Intelektual)
    detail_laporan = {}

    for row in nilai_raw:
        role = row['role'] # GM, HRD 1, atau HRD 2
        sid = row['id_sub_kriteria']
        val = row['nilai_input']
        
        target = ref_sub[sid]['nilai_standar']
        tipe = ref_sub[sid]['tipe_factor']
        aspek = ref_sub[sid]['id_kriteria'] # 1=Sikap, 2=Intelektual
        nama_sub = ref_sub[sid]['nama_sub']
        kode = ref_sub[sid]['kode_sub']

        # Hitung GAP & Bobot
        gap = hitung_gap(val, target)
        bobot = get_bobot_gap(gap, ref_bobot)

        # Siapkan wadah per penilai
        if role not in detail_laporan:
            detail_laporan[role] = {
                'nama_penilai': row['nama_penilai'],
                'sikap': [], 'intelektual': [],
                'nci_sikap': [], 'nsi_sikap': [],
                'nci_otak': [], 'nsi_otak': []
            }

        # Masukkan data baris per baris
        data_item = {
            'kode': kode, 'nama': nama_sub, 'target': target,
            'input': val, 'gap': gap, 'bobot': bobot, 'tipe': tipe
        }

        if aspek == 1:
            detail_laporan[role]['sikap'].append(data_item)
            if tipe == 'CF': detail_laporan[role]['nci_sikap'].append(bobot)
            else: detail_laporan[role]['nsi_sikap'].append(bobot)
        else:
            detail_laporan[role]['intelektual'].append(data_item)
            if tipe == 'CF': detail_laporan[role]['nci_otak'].append(bobot)
            else: detail_laporan[role]['nsi_otak'].append(bobot)

    # 5. Hitung Rekap Akhir per Penilai
    rekap_nilai = {}
    for role, data in detail_laporan.items():
        # Rata-rata CF & SF
        nci_s = hitung_rata_rata_factor(data['nci_sikap'])
        nsi_s = hitung_rata_rata_factor(data['nsi_sikap'])
        nci_o = hitung_rata_rata_factor(data['nci_otak'])
        nsi_o = hitung_rata_rata_factor(data['nsi_otak'])

        # Total Aspek
        total_sikap = hitung_nilai_total_aspek(nci_s, nsi_s)
        total_otak = hitung_nilai_total_aspek(nci_o, nsi_o)
        
        # Simpan hasil hitungan agar bisa ditampilkan
        rekap_nilai[role] = {
            'nci_sikap': round(nci_s, 2), 'nsi_sikap': round(nsi_s, 2),
            'total_sikap': round(total_sikap, 2),
            'nci_otak': round(nci_o, 2), 'nsi_otak': round(nsi_o, 2),
            'total_otak': round(total_otak, 2),
            'nilai_akhir': round((total_sikap + total_otak)/2, 2)
        }

    cursor.close()
    conn.close()

    return render_template('laporan/hasil_perhitungan.html', 
                           karyawan=karyawan, 
                           detail=detail_laporan, 
                           rekap=rekap_nilai)