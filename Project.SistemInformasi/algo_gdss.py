def hitung_gap(nilai_input, nilai_target):
    """
    Menghitung selisih antara Input Penilai dengan Standar Jabatan.
    Rumus: Profil Karyawan - Profil Jabatan
    Sumber: Paper Persamaan (1) 
    """
    return nilai_input - nilai_target

def get_bobot_gap(nilai_gap, referensi_bobot):
    """
    Mengkonversi nilai GAP menjadi Bobot Nilai berdasarkan tabel referensi.
    Contoh: Gap 0 -> Bobot 6, Gap 1 -> Bobot 5.5
    Sumber: Paper Tabel 1 
    
    :param nilai_gap: Integer (misal: -1, 0, 1)
    :param referensi_bobot: Dictionary {selisih: bobot}, misal {0: 6.0, 1: 5.5}
    """
    # Jika gap ada di tabel referensi, ambil bobotnya
    if nilai_gap in referensi_bobot:
        return referensi_bobot[nilai_gap]
    
    # Fallback: Jika gap terlalu besar/kecil (di luar tabel), beri nilai terkecil
    return 1.0

def hitung_rata_rata_factor(list_bobot):
    """
    Menghitung NCI (Rata-rata Core Factor) atau NSI (Rata-rata Secondary Factor).
    Rumus: Sum(Bobot) / Jumlah Item
    Sumber: Paper Persamaan (2) dan (3) [cite: 236, 248]
    """
    if not list_bobot:
        return 0
    return sum(list_bobot) / len(list_bobot)

def hitung_nilai_total_aspek(nci, nsi):
    """
    Menghitung Nilai Total untuk satu aspek (Sikap Kerja atau Intelektual).
    Rumus: (60% * NCI) + (40% * NSI)
    Sumber: Paper Persamaan (4) 
    """
    return (0.6 * nci) + (0.4 * nsi)

def hitung_nilai_akhir_gdss(nilai_gm, nilai_hrd1, nilai_hrd2):
    """
    Menggabungkan nilai dari 3 penilai (Group Decision).
    Metode: Rata-rata Aritmatika.
    Sumber: Konsep GDSS melibatkan kolaborasi penilai 
    """
    # Pastikan tidak ada nilai None (jika belum dinilai, anggap 0)
    gm = nilai_gm or 0
    hrd1 = nilai_hrd1 or 0
    hrd2 = nilai_hrd2 or 0
    
    # Hitung rata-rata
    return (gm + hrd1 + hrd2) / 3