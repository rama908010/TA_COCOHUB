# =====================================================================
# COCOHUB : System Penilaian Mutu dan Jual Beli Kakao
# =====================================================================
import os
import time
import hashlib
import psycopg2
from datetime import datetime

DB_HOST = "localhost"
DB_PORT = 5432
DB_NAMA = "COCOHUB"
DB_USER = "postgres"
DB_PASSWORD = "25smart25"

# ---------------------------------------------------------------------
# DATA TETAP
# ---------------------------------------------------------------------
# Rentang harga standar per kg untuk setiap grade (min, max)
RENTANG_HARGA = {
    "A": (70000, 100000),
    "B": (50000, 69999),
    "C": (30000, 49999),
}

URUTAN_GRADE = {"A": 1, "B": 2, "C": 3}

SQL_BATCH = (
    "SELECT b.id_batch_kakao, a.username, b.berat_biji, b.kadar_air, "
    "b.grade, b.harga_per_kg "
    "FROM batch_kakao b JOIN akun a ON b.id_penjual = a.id_akun"
)

conn = None
cur = None


# =====================================================================
# FITUR UMUM
# =====================================================================
def buka_koneksi():
    """3.1 Fitur Koneksi Database"""
    global conn, cur
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAMA,
            user=DB_USER,
            password=DB_PASSWORD,
        )
        cur = conn.cursor()
    except Exception as e:
        print("Gagal terhubung ke database PostgreSQL.")
        print("Pesan error asli :", e)
        print("\nCek pengaturan di bagian atas cocohub.py:")
        print(f"  DB_HOST={DB_HOST}  DB_PORT={DB_PORT}  DB_NAMA={DB_NAMA}  DB_USER={DB_USER}")
        print("Pastikan juga service PostgreSQL sedang berjalan dan database sudah dibuat.")
        exit()


def header(judul=""):
    os.system("cls" if os.name == "nt" else "clear")
    print("=" * 66)
    print("COCOHUB".center(66))
    print("Aplikasi Penilaian Mutu dan Jual Beli Kakao".center(66))
    print("=" * 66)
    if judul != "":
        print(judul.center(66))
        print("-" * 66)


def tunggu():
    input("\n(Tekan Enter untuk kembali)")


def input_angka_bulat(teks):
    while True:
        try:
            return int(input(teks))
        except ValueError:
            print("Input harus berupa angka bulat.")


def input_angka_desimal(teks):
    while True:
        try:
            return float(input(teks))
        except ValueError:
            print("Input harus berupa angka.")


def rupiah(angka):
    return "Rp" + f"{angka:,}".replace(",", ".")


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def keluar_program():
    """3.22 Fitur Keluar Program"""
    cur.close()
    conn.close()
    header()
    print("Koneksi database ditutup.")
    print("Terima kasih telah menggunakan CocoHub!")
    exit()


# =====================================================================
# REGISTRASI DAN LOGIN
# =====================================================================
def registrasi():
    """3.2 Fitur Registrasi (hanya Penjual dan Pembeli)"""
    header("REGISTRASI")
    username = input("Masukkan username : ").strip()
    if username == "":
        print("Username tidak boleh kosong.")
        tunggu()
        return

    cur.execute("SELECT id_akun FROM akun WHERE username = %s", (username,))
    if cur.fetchone() is not None:
        print("Maaf, username sudah ada. Silakan gunakan username lain.")
        tunggu()
        return

    password = input("Masukkan password : ")
    if password == "":
        print("Password tidak boleh kosong.")
        tunggu()
        return

    print("\nPilih peran yang akan dijalankan:")
    print("[1] Pembeli")
    print("[2] Penjual")
    while True:
        pilihan = input("Masukkan peran : ")
        match pilihan:
            case "1":
                peran = "Pembeli"
                break
            case "2":
                peran = "Penjual"
                break
            case _:
                print("Tolong masukkan 1 atau 2.")

    cur.execute(
        "INSERT INTO akun (username, password, peran) VALUES (%s, %s, %s)",
        (username, hash_password(password), peran),
    )
    conn.commit()
    print(f"\nRegistrasi berhasil! Akun {username} terdaftar sebagai {peran}.")
    tunggu()


def login():
    """3.3 Fitur Login"""
    header("LOGIN")
    username = input("Masukkan username : ").strip()
    password = input("Masukkan password : ")

    cur.execute(
        "SELECT id_akun, peran FROM akun WHERE username = %s AND password = %s",
        (username, hash_password(password)),
    )
    akun = cur.fetchone()

    if akun is None:
        print("\nUsername atau password salah.")
        tunggu()
        return

    id_akun = akun[0]
    peran = akun[1]
    print(f"\nAnda masuk sebagai {username} ({peran})")
    input("Tekan Enter untuk melanjutkan...")

    match peran:
        case "Penjual":
            menu_penjual(id_akun, username)
        case "Pembeli":
            menu_pembeli(id_akun, username)
        case "Admin":
            menu_admin(username)


# =====================================================================
# GRADE, HARGA, PENGURUTAN, PENCARIAN
# =====================================================================
def tentukan_grade(kadar_air):
    """3.4 Fitur Klasifikasi Grade (percabangan bersyarat)"""
    if kadar_air <= 7.5:
        return "A"
    elif kadar_air <= 8.5:
        return "B"
    else:
        return "C"


def cek_harga(grade, harga):
    """3.5 Fitur Validasi Rentang Harga"""
    harga_min, harga_max = RENTANG_HARGA[grade]
    return harga_min <= harga <= harga_max


def minta_harga(grade):
    harga_min, harga_max = RENTANG_HARGA[grade]
    print(f"Rentang harga Grade {grade}: {rupiah(harga_min)} - {rupiah(harga_max)} per kg")
    while True:
        harga = input_angka_bulat("Harga per kg (Rp): ")
        if cek_harga(grade, harga):
            return harga
        print("Harga di luar rentang standar, silakan isi ulang.")


def ambil_batch(sql, parameter=()):
    """Mengambil batch dari database menjadi list (array) yang isinya list."""
    cur.execute(sql, parameter)
    hasil = []
    for baris in cur.fetchall():
        # urutan: id_batch, penjual, berat, kadar_air, grade, harga
        hasil.append([baris[0], baris[1], float(baris[2]), float(baris[3]), baris[4], baris[5]])
    return hasil


def urutkan_batch(data):
    """Algoritma pengurutan (bubble sort):
    Grade A -> C, jika grade sama maka kadar air terendah dulu."""
    n = len(data)
    for i in range(n - 1):
        for j in range(n - i - 1):
            kiri = data[j]
            kanan = data[j + 1]
            tukar = False
            if URUTAN_GRADE[kiri[4]] > URUTAN_GRADE[kanan[4]]:
                tukar = True
            elif kiri[4] == kanan[4] and kiri[3] > kanan[3]:
                tukar = True
            if tukar:
                data[j] = kanan
                data[j + 1] = kiri
    return data


def cari_batch(data, id_dicari):
    """Algoritma pencarian (sequential search) berdasarkan id_batch_kakao."""
    for baris in data:
        if baris[0].upper() == id_dicari.strip().upper():
            return baris
    return None


def tampilkan_batch(data):
    print(f"{'No':<4}{'id_batch_kakao':<16}{'Penjual':<14}{'Berat(kg)':>10}{'Air(%)':>8}{'Grade':>7}{'Harga/kg':>13}")
    print("-" * 72)
    nomor = 1
    for b in data:
        print(f"{nomor:<4}{b[0]:<16}{b[1]:<14}{b[2]:>10.2f}{b[3]:>8.2f}{b[4]:>7}{rupiah(b[5]):>13}")
        nomor += 1


# =====================================================================
# PENJUAL
# =====================================================================
def menu_penjual(id_akun, username):
    """3.6 Fitur Penjual (Main Function)"""
    while True:
        header(f"Penjual > {username}")
        print("[1] Kelola Batch Kakao")
        print("[2] Kelola Pesanan")
        print("[3] Keluar")
        pilihan = input("Masukkan opsi: ")
        match pilihan:
            case "1":
                kelola_batch(id_akun)
            case "2":
                kelola_pesanan(id_akun)
            case "3":
                keluar_program()
            case _:
                print("Pilihan tidak valid.")
                tunggu()


def kelola_batch(id_akun):
    while True:
        header("Penjual > Kelola Batch Kakao")
        print("[1] Lihat dan Urutkan Batch")
        print("[2] Cari Batch")
        print("[3] Tambah Batch")
        print("[4] Ubah Batch")
        print("[5] Hapus Batch")
        print("[6] Kembali ke Menu Utama")
        pilihan = input("Pilih opsi: ")
        match pilihan:
            case "1":
                lihat_batch_penjual(id_akun)
            case "2":
                cari_batch_penjual(id_akun)
            case "3":
                tambah_batch(id_akun)
            case "4":
                ubah_batch(id_akun)
            case "5":
                hapus_batch(id_akun)
            case "6":
                break
            case _:
                print("Pilihan tidak valid.")
                tunggu()


def lihat_batch_penjual(id_akun):
    """3.8 Fitur Lihat dan Urutkan Batch"""
    header("Penjual > Kelola Batch > Lihat dan Urutkan Batch")
    data = ambil_batch(SQL_BATCH + " WHERE b.id_penjual = %s", (id_akun,))
    if len(data) == 0:
        print("Belum ada batch kakao.")
    else:
        data = urutkan_batch(data)
        tampilkan_batch(data)
    tunggu()


def cari_batch_penjual(id_akun):
    """3.9 Fitur Cari Batch"""
    header("Penjual > Kelola Batch > Cari Batch")
    data = ambil_batch(SQL_BATCH + " WHERE b.id_penjual = %s", (id_akun,))
    id_dicari = input("Masukkan id_batch_kakao: ")
    hasil = cari_batch(data, id_dicari)
    print()
    if hasil is None:
        print("Batch tidak ditemukan.")
    else:
        tampilkan_batch([hasil])
    tunggu()


def tambah_batch(id_akun):
    """3.7 Fitur Tambah Batch"""
    header("Penjual > Kelola Batch > Tambah Batch")
    id_batch = input("id_batch_kakao (contoh BATCH-08): ").strip().upper()
    if id_batch == "":
        print("id_batch_kakao tidak boleh kosong.")
        tunggu()
        return

    cur.execute("SELECT 1 FROM batch_kakao WHERE id_batch_kakao = %s", (id_batch,))
    if cur.fetchone() is not None:
        print("id_batch_kakao sudah digunakan.")
        tunggu()
        return

    berat = round(input_angka_desimal("Berat biji (kg): "), 2)
    if berat <= 0:
        print("Berat biji harus lebih dari 0.")
        tunggu()
        return

    kadar_air = round(input_angka_desimal("Kadar air (%): "), 2)
    if kadar_air < 0 or kadar_air > 100:
        print("Kadar air harus antara 0 sampai 100.")
        tunggu()
        return

    grade = tentukan_grade(kadar_air)
    print(f"\nGrade otomatis: {grade}")
    harga = minta_harga(grade)

    cur.execute(
        "INSERT INTO batch_kakao (id_batch_kakao, id_penjual, berat_biji, kadar_air, grade, harga_per_kg) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (id_batch, id_akun, berat, kadar_air, grade, harga),
    )
    conn.commit()
    print(f"\nBatch {id_batch} berhasil ditambahkan (Grade {grade}).")
    tunggu()


def ubah_batch(id_akun):
    """3.10 Fitur Ubah Batch"""
    header("Penjual > Kelola Batch > Ubah Batch")
    data = ambil_batch(SQL_BATCH + " WHERE b.id_penjual = %s", (id_akun,))
    if len(data) == 0:
        print("Belum ada batch kakao.")
        tunggu()
        return

    tampilkan_batch(data)
    id_dicari = input("\nMasukkan id_batch_kakao yang ingin diubah: ")
    batch = cari_batch(data, id_dicari)
    if batch is None:
        print("Batch tidak ditemukan.")
        tunggu()
        return

    kadar_baru = round(input_angka_desimal("Kadar air baru (%): "), 2)
    if kadar_baru < 0 or kadar_baru > 100:
        print("Kadar air harus antara 0 sampai 100.")
        tunggu()
        return

    grade_baru = tentukan_grade(kadar_baru)
    print(f"Grade baru otomatis: {grade_baru}")
    harga_baru = minta_harga(grade_baru)

    cur.execute(
        "UPDATE batch_kakao SET kadar_air = %s, grade = %s, harga_per_kg = %s "
        "WHERE id_batch_kakao = %s AND id_penjual = %s",
        (kadar_baru, grade_baru, harga_baru, batch[0], id_akun),
    )
    conn.commit()
    print(f"\nBatch {batch[0]} berhasil diubah (Grade {grade_baru}).")
    tunggu()


def hapus_batch(id_akun):
    """3.11 Fitur Hapus Batch"""
    header("Penjual > Kelola Batch > Hapus Batch")
    data = ambil_batch(SQL_BATCH + " WHERE b.id_penjual = %s", (id_akun,))
    if len(data) == 0:
        print("Belum ada batch kakao.")
        tunggu()
        return

    tampilkan_batch(data)
    id_dicari = input("\nMasukkan id_batch_kakao yang ingin dihapus: ")
    batch = cari_batch(data, id_dicari)
    if batch is None:
        print("Batch tidak ditemukan.")
        tunggu()
        return

    yakin = input(f"Yakin hapus {batch[0]}? (y/t): ").lower()
    if yakin != "y":
        print("Penghapusan dibatalkan.")
        tunggu()
        return

    try:
        cur.execute(
            "DELETE FROM batch_kakao WHERE id_batch_kakao = %s AND id_penjual = %s",
            (batch[0], id_akun),
        )
        conn.commit()
        print(f"Batch {batch[0]} berhasil dihapus.")
    except psycopg2.Error:
        conn.rollback()
        print("Batch tidak bisa dihapus karena sudah memiliki transaksi.")
    tunggu()


def kelola_pesanan(id_akun):
    """3.12 Fitur Kelola Pesanan"""
    header("Penjual > Kelola Pesanan")
    cur.execute(
        "SELECT t.id_transaksi, t.id_batch_kakao, a.username, t.jumlah, t.total_harga, t.tanggal "
        "FROM transaksi t "
        "JOIN batch_kakao b ON t.id_batch_kakao = b.id_batch_kakao "
        "JOIN akun a ON t.id_pembeli = a.id_akun "
        "WHERE b.id_penjual = %s AND t.status = 'Menunggu' "
        "ORDER BY t.id_transaksi",
        (id_akun,),
    )
    pesanan = cur.fetchall()

    if len(pesanan) == 0:
        print("Tidak ada pesanan yang menunggu.")
        tunggu()
        return

    print(f"{'ID':<5}{'id_batch_kakao':<16}{'Pembeli':<14}{'Jumlah(kg)':>11}{'Total':>14}  Tanggal")
    print("-" * 72)
    for p in pesanan:
        print(f"{p[0]:<5}{p[1]:<16}{p[2]:<14}{float(p[3]):>11.2f}{rupiah(p[4]):>14}  {str(p[5])[:16]}")

    id_pilih = input_angka_bulat("\nMasukkan ID pesanan yang sudah selesai (0 untuk batal): ")
    if id_pilih == 0:
        return

    ditemukan = False
    for p in pesanan:
        if p[0] == id_pilih:
            ditemukan = True

    if not ditemukan:
        print("ID pesanan tidak valid.")
    else:
        cur.execute("UPDATE transaksi SET status = 'Selesai' WHERE id_transaksi = %s", (id_pilih,))
        conn.commit()
        print(f"Status pesanan {id_pilih} berhasil diubah menjadi 'Selesai'.")
    tunggu()


# =====================================================================
# PEMBELI
# =====================================================================
def menu_pembeli(id_akun, username):
    """3.13 Fitur Pembeli (Main Function)"""
    while True:
        header(f"Pembeli > {username}")
        print("[1] Lihat dan Cari Kakao")
        print("[2] Beli Kakao")
        print("[3] Riwayat Pembelian")
        print("[4] Keluar")
        pilihan = input("Masukkan opsi: ")
        match pilihan:
            case "1":
                lihat_dan_cari_kakao()
            case "2":
                beli_kakao(id_akun)
            case "3":
                riwayat_pembelian(id_akun)
            case "4":
                keluar_program()
            case _:
                print("Pilihan tidak valid.")
                tunggu()


def lihat_dan_cari_kakao():
    """3.14 Fitur Lihat Daftar Kakao"""
    header("Pembeli > Lihat dan Cari Kakao")
    data = ambil_batch(SQL_BATCH + " WHERE b.berat_biji > 0")
    if len(data) == 0:
        print("Belum ada kakao yang tersedia.")
        tunggu()
        return

    data = urutkan_batch(data)
    tampilkan_batch(data)

    while True:
        id_dicari = input("\nCari id_batch_kakao (Enter untuk kembali): ")
        if id_dicari == "":
            break
        hasil = cari_batch(data, id_dicari)
        if hasil is None:
            print("Batch tidak ditemukan.")
        else:
            tampilkan_batch([hasil])


def animasi_proses():
    print("\nPesanan sedang diproses", end="", flush=True)
    for i in range(3):
        time.sleep(0.7)
        print(".", end="", flush=True)
    print()


def beli_kakao(id_akun):
    """3.15 Fitur Beli Kakao (satu batch per transaksi) + pembayaran"""
    header("Pembeli > Beli Kakao")
    data = ambil_batch(SQL_BATCH + " WHERE b.berat_biji > 0")
    if len(data) == 0:
        print("Belum ada kakao yang tersedia.")
        tunggu()
        return

    data = urutkan_batch(data)
    tampilkan_batch(data)

    id_dicari = input("\nMasukkan id_batch_kakao yang ingin dibeli (Enter untuk batal): ")
    if id_dicari == "":
        return
    batch = cari_batch(data, id_dicari)
    if batch is None:
        print("Batch tidak ditemukan.")
        tunggu()
        return

    stok = batch[2]
    harga = batch[5]
    jumlah = round(input_angka_desimal(f"Jumlah pembelian (kg, stok {stok:.2f}): "), 2)
    if jumlah <= 0:
        print("Jumlah harus lebih dari 0.")
        tunggu()
        return
    if jumlah > stok:
        print("Jumlah melebihi stok yang tersedia.")
        tunggu()
        return

    total = round(jumlah * harga)

    print("\n--- RINGKASAN PEMBELIAN ---")
    print(f"Batch        : {batch[0]} (Grade {batch[4]})")
    print(f"Penjual      : {batch[1]}")
    print(f"Jumlah       : {jumlah:.2f} kg")
    print(f"Harga per kg : {rupiah(harga)}")
    print(f"Total        : {rupiah(total)}")

    yakin = input("\nKonfirmasi pembelian? (y/t): ").lower()
    if yakin != "y":
        print("Pembelian dibatalkan.")
        tunggu()
        return

    # ---- Pembayaran $$$ ----
    print("\n--- PEMBAYARAN ---")
    print(f"Total yang harus dibayar: {rupiah(total)}")
    while True:
        uang = input_angka_bulat("Masukkan jumlah uang (0 untuk batal): ")
        if uang == 0:
            print("Pembelian dibatalkan.")
            tunggu()
            return
        if uang < total:
            kurang = total - uang
            print(f"PERINGATAN: Uang tidak cukup, kurang {rupiah(kurang)}.")
        else:
            break
    kembalian = uang - total
    print(f"Pembayaran berhasil. Kembalian: {rupiah(kembalian)}")

    animasi_proses()

    # ---- Simpan transaksi dan kurangi stok ---- :)
    cur.execute(
        "UPDATE batch_kakao SET berat_biji = berat_biji - %s "
        "WHERE id_batch_kakao = %s AND berat_biji >= %s",
        (jumlah, batch[0], jumlah),
    )
    if cur.rowcount != 1:
        conn.rollback()
        print("Stok batch berubah, pembelian gagal. Silakan coba lagi.")
        tunggu()
        return

    waktu = datetime.now()
    cur.execute(
        "INSERT INTO transaksi (id_batch_kakao, id_pembeli, jumlah, total_harga, tanggal, status) "
        "VALUES (%s, %s, %s, %s, %s, 'Menunggu') RETURNING id_transaksi",
        (batch[0], id_akun, jumlah, total, waktu),
    )
    id_transaksi = cur.fetchone()[0]
    conn.commit()

    cetak_struk(id_transaksi, waktu, batch, jumlah, total, uang, kembalian)
    tunggu()


def cetak_struk(id_transaksi, waktu, batch, jumlah, total, uang, kembalian):
    """3.16 Fitur Cetak Struk"""
    header("Pembeli > Struk Pembelian")
    print("=" * 50)
    print("STRUK PEMBELIAN".center(50))
    print("=" * 50)
    print(f"No. Transaksi : {id_transaksi}")
    print(f"Tanggal       : {waktu.strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 50)
    print(f"Batch         : {batch[0]} (Grade {batch[4]})")
    print(f"Penjual       : {batch[1]}")
    print(f"Jumlah        : {jumlah:.2f} kg")
    print(f"Harga per kg  : {rupiah(batch[5])}")
    print("-" * 50)
    print(f"Total         : {rupiah(total)}")
    print(f"Uang dibayar  : {rupiah(uang)}")
    print(f"Kembalian     : {rupiah(kembalian)}")
    print("=" * 50)
    print("Terima kasih telah berbelanja!".center(50))
    print("=" * 50)


def riwayat_pembelian(id_akun):
    """3.17 Fitur Riwayat Pembelian"""
    header("Pembeli > Riwayat Pembelian")
    cur.execute(
        "SELECT t.id_transaksi, t.id_batch_kakao, b.grade, t.jumlah, t.total_harga, t.tanggal, t.status "
        "FROM transaksi t JOIN batch_kakao b ON t.id_batch_kakao = b.id_batch_kakao "
        "WHERE t.id_pembeli = %s ORDER BY t.id_transaksi",
        (id_akun,),
    )
    riwayat = cur.fetchall()

    if len(riwayat) == 0:
        print("Belum ada riwayat pembelian.")
    else:
        print(f"{'ID':<5}{'id_batch_kakao':<16}{'Grade':<7}{'Jumlah(kg)':>11}{'Total':>14}  {'Tanggal':<18}Status")
        print("-" * 78)
        for r in riwayat:
            print(f"{r[0]:<5}{r[1]:<16}{r[2]:<7}{float(r[3]):>11.2f}{rupiah(r[4]):>14}  {str(r[5])[:16]:<18}{r[6]}")
    tunggu()


# =====================================================================
# ADMIN
# =====================================================================
def menu_admin(username):
    """3.18 Fitur Admin (Main Function)"""
    while True:
        header(f"Admin > {username}")
        print("[1] Lihat Daftar Akun")
        print("[2] Statistik Mutu")
        print("[3] Ringkasan Penjualan")
        print("[4] Keluar")
        pilihan = input("Masukkan opsi: ")
        match pilihan:
            case "1":
                lihat_daftar_akun()
            case "2":
                statistik_mutu()
            case "3":
                ringkasan_penjualan()
            case "4":
                keluar_program()
            case _:
                print("Pilihan tidak valid.")
                tunggu()


def lihat_daftar_akun():
    """3.19 Fitur Lihat Daftar Akun"""
    header("Admin > Lihat Daftar Akun")
    cur.execute("SELECT id_akun, username, peran FROM akun ORDER BY id_akun")
    print(f"{'id_akun':<10}{'username':<20}{'peran':<10}")
    print("-" * 40)
    for a in cur.fetchall():
        print(f"{a[0]:<10}{a[1]:<20}{a[2]:<10}")
    tunggu()


def statistik_mutu():
    """3.20 Fitur Statistik Mutu (manipulasi list dan dictionary)"""
    header("Admin > Statistik Mutu")
    data = ambil_batch(SQL_BATCH)

    # dictionary untuk menampung hasil hitung tiap grade
    stat = {
        "A": {"jumlah": 0, "berat": 0.0, "total_air": 0.0},
        "B": {"jumlah": 0, "berat": 0.0, "total_air": 0.0},
        "C": {"jumlah": 0, "berat": 0.0, "total_air": 0.0},
    }
    for b in data:
        grade = b[4]
        stat[grade]["jumlah"] += 1
        stat[grade]["berat"] += b[2]
        stat[grade]["total_air"] += b[3]

    print(f"{'Grade':<8}{'Jumlah Batch':>14}{'Total Berat (kg)':>20}{'Rata-rata Air (%)':>20}")
    print("-" * 62)
    for grade in ["A", "B", "C"]:
        jumlah = stat[grade]["jumlah"]
        if jumlah > 0:
            rata = stat[grade]["total_air"] / jumlah
        else:
            rata = 0
        print(f"{grade:<8}{jumlah:>14}{stat[grade]['berat']:>20.2f}{rata:>20.2f}")
    print("-" * 62)
    print(f"Total batch seluruhnya: {len(data)}")
    tunggu()


def ringkasan_penjualan():
    """3.21 Fitur Ringkasan Penjualan"""
    header("Admin > Ringkasan Penjualan")
    cur.execute("SELECT COUNT(*), COALESCE(SUM(total_harga), 0) FROM transaksi")
    hasil = cur.fetchone()
    print(f"Jumlah transaksi      : {hasil[0]}")
    print(f"Total nilai penjualan : {rupiah(int(hasil[1]))}")
    tunggu()


# =====================================================================
# PROGRAM UTAMA/Menu Utama
# =====================================================================
def main():
    buka_koneksi()
    while True:
        header()
        print("Selamat datang di aplikasi kami! ^-^")
        print("Untuk masuk silakan pilih opsi di bawah ini\n")
        print("[1] Log in")
        print("[2] Sign in (Registrasi)")
        print("[0] Keluar")
        pilihan = input("Masukkan opsi: ")
        match pilihan:
            case "1":
                login()
            case "2":
                registrasi()
            case "0":
                keluar_program()
            case _:
                print("Maaf, silakan masukkan pilihan yang tersedia.")
                tunggu()


main()


#=============================================================================================================
#                                               Done!!!!!!!!!!!!!!!!!!!!!!
#                                                           :3
#                                                    "Let Me Cook!!!"
#=============================================================================================================
