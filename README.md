# Database Data Insertion Script

Script ini digunakan untuk memasukkan data ke dalam database PostgreSQL, khususnya tabel `kelas` dan `siswa`.

## Persyaratan

- Python 3.8+
- PostgreSQL database dengan schema yang sudah dibuat

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Pastikan file `.env` sudah ada** dengan konfigurasi database:
   ```
   DATABASE_URL=postgresql://user:password@host/database
   ```

3. **Pastikan file `siswa.csv` ada** di direktori yang sama dengan script

## Cara Penggunaan

Jalankan script dengan perintah:
```bash
python insert_data.py
```

## Deskripsi Script

Script ini melakukan:

1. **Membaca file `siswa.csv`** - Mengambil data siswa dari CSV file
2. **Mengekstrak data kelas unik** - Mengidentifikasi kombinasi unik (tingkatan, jurusan, part)
3. **Memasukkan ke tabel `kelas`** - Menambahkan kombinasi kelas baru ke database
4. **Memasukkan ke tabel `siswa`** - Menambahkan data siswa dengan referensi ke kelas yang sesuai

## Format CSV

File CSV harus memiliki kolom berikut:
- `id_account` - ID akun siswa
- `nis` - Nomor Induk Siswa
- `nama_siswa` - Nama lengkap siswa
- `jk` - Jenis Kelamin (L/P)
- `agama` - Agama (opsional, tidak digunakan untuk insert)
- `kelas` - Nama kelas (opsional)
- `tingkatan` - Tingkatan (X, XI, XII)
- `jurusan` - Jurusan/Program Keahlian
- `part` - Nomor bagian kelas

## Output

Script akan menampilkan:
- Jumlah kelas yang dimasukkan
- Jumlah siswa yang berhasil dimasukkan
- Jumlah siswa yang di-skip (sudah ada)
- Error message jika ada masalah

## Catatan

- Duplikat kelas akan dideteksi dan tidak dimasukkan ulang
- Duplikat siswa (berdasarkan NIS) akan di-skip
- Konversi tingkatan: X → 10, XI → 11, XII → 12
- Status siswa default adalah 'active'
"# push_db" 
