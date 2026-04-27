import os
import csv
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

def dprint(msg):
    print(msg, flush=True)

load_dotenv()
DATABASE_URL = os.getenv('DATABASE_URL')
if not DATABASE_URL:
    dprint("Error: DATABASE_URL not found in .env")
    exit(1)

engine = create_engine(DATABASE_URL)

def get_tingkatan_value(tingkatan_str):
    mapping = {'X': 10, 'XI': 11, 'XII': 12}
    clean_str = tingkatan_str.strip().upper()
    return mapping.get(clean_str, 10)

def generate_nip(index):
    return f"1926{index:03d}"

def part_0_schema(connection):
    dprint("\n--- [PART 0] ADJUSTING SCHEMA ---")
    tables = [
        "absensi", "rekap_absensi", "giliran_dhuha", "jadwal_sholat_template", 
        "waktu_sholat", "student_class_transitions", "refresh_tokens", 
        "hari", "siswa", "staff", "wali_kelas", "kelas", "semester_akademik", "tahun_masuk", "accounts"
    ]
    try:
        connection.execute(text(f"DROP TABLE IF EXISTS {', '.join([f'\"{t}\"' for t in tables])} CASCADE"))
    except Exception as e:
        dprint(f"  - Notice: Error during mass drop: {e}")

    schema_sql = [
        """
        CREATE TABLE "absensi" (
            "id_absen" serial PRIMARY KEY,
            "id_siswa" integer NOT NULL CONSTRAINT "absensi_id_siswa_key" UNIQUE,
            "id_semester" integer NOT NULL,
            "id_template" integer NOT NULL CONSTRAINT "absensi_id_template_key" UNIQUE,
            "id_giliran" integer,
            "tanggal" date NOT NULL CONSTRAINT "absensi_tanggal_key" UNIQUE,
            "status" varchar(15) NOT NULL,
            "created_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            CONSTRAINT "absensi_siswa_tanggal_template_key" UNIQUE("id_siswa","tanggal","id_template"),
            CONSTRAINT "absensi_status_check" CHECK (((status)::text = ANY (ARRAY[('hadir'::character varying)::text, ('izin'::character varying)::text, ('sakit'::character varying)::text, ('alpha'::character varying)::text])))
        );
        """,
        """
        CREATE TABLE "accounts" (
            "id" serial PRIMARY KEY,
            "email" varchar(255) NOT NULL CONSTRAINT "accounts_email_key" UNIQUE,
            "password" varchar(255) NOT NULL,
            "role" varchar(20) NOT NULL,
            "created_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            "updated_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            "deleted_at" timestamp,
            CONSTRAINT "accounts_role_check" CHECK (((role)::text = ANY (ARRAY['admin'::text, 'guru'::text, 'siswa'::text])))
        );
        """,
        """
        CREATE TABLE "giliran_dhuha" (
            "id_giliran" serial PRIMARY KEY,
            "jurusan" varchar(20) NOT NULL CONSTRAINT "giliran_dhuha_jurusan_key" UNIQUE,
            "hari" varchar(10) NOT NULL UNIQUE,
            "created_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            CONSTRAINT "giliran_hari_jurusan_key" UNIQUE("hari","jurusan"),
            CONSTRAINT "giliran_hari_check" CHECK (((hari)::text = ANY (ARRAY[('Senin'::character varying)::text, ('Selasa'::character varying)::text, ('Rabu'::character varying)::text, ('Kamis'::character varying)::text, ('Jumat'::character varying)::text])))
        );
        """,
        """
        CREATE TABLE "jadwal_sholat_template" (
            "id_template" serial PRIMARY KEY,
            "hari" varchar(10) NOT NULL UNIQUE,
            "id_jenis" integer NOT NULL UNIQUE,
            "created_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            CONSTRAINT "template_hari_jenis_key" UNIQUE("hari","id_jenis"),
            CONSTRAINT "template_hari_check" CHECK (((hari)::text = ANY (ARRAY[('Senin'::character varying)::text, ('Selasa'::character varying)::text, ('Rabu'::character varying)::text, ('Kamis'::character varying)::text, ('Jumat'::character varying)::text, ('Sabtu'::character varying)::text, ('Ahad'::character varying)::text])))
        );
        """,
        """
        CREATE TABLE "jenis_sholat" (
            "id_jenis" serial PRIMARY KEY,
            "nama_jenis" varchar(30) NOT NULL CONSTRAINT "jenis_sholat_nama_jenis_key" UNIQUE,
            "butuh_giliran" boolean DEFAULT false NOT NULL,
            CONSTRAINT "jenis_sholat_nama_check" CHECK (((nama_jenis)::text = ANY (ARRAY['Subuh'::text, 'Dzuhur'::text, 'Ashar'::text, 'Maghrib'::text, 'Isya'::text, 'Dhuha'::text, 'Jumat'::text])))
        );
        """,
        """
        CREATE TABLE "kelas" (
            "id_kelas" serial PRIMARY KEY,
            "tingkatan" smallint NOT NULL UNIQUE,
            "jurusan" varchar(20) NOT NULL UNIQUE,
            "part" varchar(3) NOT NULL UNIQUE,
            "created_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            "updated_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            "deleted_at" timestamp,
            CONSTRAINT "kelas_tingkatan_jurusan_part_key" UNIQUE("tingkatan","jurusan","part"),
            CONSTRAINT "kelas_tingkatan_check" CHECK (((tingkatan >= 10) AND (tingkatan <= 12)))
        );
        """,
        """
        CREATE TABLE "rekap_absensi" (
            "id_rekap" serial PRIMARY KEY,
            "id_siswa" integer NOT NULL CONSTRAINT "rekap_absensi_id_siswa_key" UNIQUE,
            "id_semester" integer NOT NULL CONSTRAINT "rekap_absensi_id_semester_key" UNIQUE,
            "id_jenis" integer NOT NULL CONSTRAINT "rekap_absensi_id_jenis_key" UNIQUE,
            "jumlah_hadir" integer DEFAULT 0 NOT NULL,
            "jumlah_izin" integer DEFAULT 0 NOT NULL,
            "jumlah_sakit" integer DEFAULT 0 NOT NULL,
            "jumlah_alpha" integer DEFAULT 0 NOT NULL,
            "updated_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            CONSTRAINT "rekap_siswa_sem_jenis_key" UNIQUE("id_siswa","id_semester","id_jenis")
        );
        """,
        """
        CREATE TABLE "semester_akademik" (
            "id_semester" serial PRIMARY KEY,
            "id_tahun" integer NOT NULL UNIQUE,
            "semester" smallint NOT NULL UNIQUE,
            "tanggal_mulai" date NOT NULL,
            "tanggal_selesai" date NOT NULL,
            "created_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            CONSTRAINT "semester_akademik_tahun_sem_key" UNIQUE("id_tahun","semester"),
            CONSTRAINT "semester_akademik_semester_check" CHECK ((semester = ANY (ARRAY[1, 2]))),
            CONSTRAINT "semester_akademik_tanggal_check" CHECK ((tanggal_selesai > tanggal_mulai))
        );
        """,
        """
        CREATE TABLE "siswa" (
            "id_siswa" serial PRIMARY KEY,
            "id_account" integer CONSTRAINT "siswa_id_account_key" UNIQUE,
            "nis" varchar(20) NOT NULL CONSTRAINT "siswa_nis_key" UNIQUE,
            "nama_siswa" varchar(255) NOT NULL,
            "jk" char(1) NOT NULL,
            "id_kelas" integer,
            "id_tahun_masuk" integer,
            "class_status" varchar(20) DEFAULT 'active' NOT NULL,
            "last_promotion_at" timestamp,
            "created_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            "updated_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            "deleted_at" timestamp,
            "academic_year" char(9),
            "current_semester" smallint DEFAULT 1,
            "jurusan" varchar(20),
            "kelas" varchar(50),
            "is_registered" boolean DEFAULT false NOT NULL,
            CONSTRAINT "siswa_class_status_check" CHECK (((class_status)::text = ANY (ARRAY['active'::text, 'inactive'::text, 'graduated'::text, 'transferred'::text]))),
            CONSTRAINT "siswa_jk_check" CHECK (((jk)::text = ANY (ARRAY['L'::text, 'P'::text])))
        );
        """,
        """
        CREATE TABLE "staff" (
            "id_staff" serial PRIMARY KEY,
            "id_account" integer CONSTRAINT "staff_id_account_key" UNIQUE,
            "nip" varchar(20) CONSTRAINT "staff_nip_key" UNIQUE,
            "nama" varchar(255) NOT NULL,
            "tipe_staff" varchar(10) NOT NULL,
            "created_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            "updated_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            "deleted_at" timestamp,
            CONSTRAINT "staff_tipe_staff_check" CHECK (((tipe_staff)::text = ANY (ARRAY['admin'::text, 'guru'::text])))
        );
        """,
        """
        CREATE TABLE "tahun_masuk" (
            "id_tahun_masuk" serial PRIMARY KEY,
            "tahun" char(9) NOT NULL CONSTRAINT "tahun_masuk_tahun_key" UNIQUE,
            "is_active" boolean DEFAULT false NOT NULL,
            "created_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
            CONSTRAINT "academic_year_format_check" CHECK ((tahun ~ '^\d{4}/\d{4}$'::text))
        );
        """,
        """
        CREATE TABLE "waktu_sholat" (
            "id_waktu" serial PRIMARY KEY,
            "id_jenis" integer NOT NULL,
            "waktu_mulai" time NOT NULL,
            "waktu_selesai" time NOT NULL,
            "berlaku_mulai" date DEFAULT CURRENT_DATE NOT NULL,
            "berlaku_sampai" date,
            CONSTRAINT "waktu_sholat_berlaku_check" CHECK (((berlaku_sampai IS NULL) OR (berlaku_sampai > berlaku_mulai))),
            CONSTRAINT "waktu_sholat_waktu_check" CHECK ((waktu_selesai > waktu_mulai))
        );
        """,
        """
        CREATE TABLE "wali_kelas" (
            "id_wali" serial PRIMARY KEY,
            "id_kelas" integer NOT NULL CONSTRAINT "wali_kelas_id_kelas_key" UNIQUE,
            "id_staff" integer NOT NULL,
            "is_active" boolean DEFAULT true NOT NULL,
            "berlaku_mulai" date DEFAULT CURRENT_DATE NOT NULL,
            "created_at" timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL
        );
        """,
        "ALTER TABLE \"absensi\" ADD CONSTRAINT \"absensi_id_giliran_fkey\" FOREIGN KEY (\"id_giliran\") REFERENCES \"giliran_dhuha\"(\"id_giliran\") ON DELETE RESTRICT",
        "ALTER TABLE \"absensi\" ADD CONSTRAINT \"absensi_id_semester_fkey\" FOREIGN KEY (\"id_semester\") REFERENCES \"semester_akademik\"(\"id_semester\")",
        "ALTER TABLE \"absensi\" ADD CONSTRAINT \"absensi_id_siswa_fkey\" FOREIGN KEY (\"id_siswa\") REFERENCES \"siswa\"(\"id_siswa\") ON DELETE CASCADE",
        "ALTER TABLE \"absensi\" ADD CONSTRAINT \"absensi_id_template_fkey\" FOREIGN KEY (\"id_template\") REFERENCES \"jadwal_sholat_template\"(\"id_template\") ON DELETE RESTRICT",
        "ALTER TABLE \"jadwal_sholat_template\" ADD CONSTRAINT \"template_id_jenis_fkey\" FOREIGN KEY (\"id_jenis\") REFERENCES \"jenis_sholat\"(\"id_jenis\")",
        "ALTER TABLE \"rekap_absensi\" ADD CONSTRAINT \"rekap_absensi_id_jenis_fkey\" FOREIGN KEY (\"id_jenis\") REFERENCES \"jenis_sholat\"(\"id_jenis\")",
        "ALTER TABLE \"rekap_absensi\" ADD CONSTRAINT \"rekap_absensi_id_semester_fkey\" FOREIGN KEY (\"id_semester\") REFERENCES \"semester_akademik\"(\"id_semester\")",
        "ALTER TABLE \"rekap_absensi\" ADD CONSTRAINT \"rekap_absensi_id_siswa_fkey\" FOREIGN KEY (\"id_siswa\") REFERENCES \"siswa\"(\"id_siswa\") ON DELETE CASCADE",
        "ALTER TABLE \"semester_akademik\" ADD CONSTRAINT \"semester_akademik_id_tahun_fkey\" FOREIGN KEY (\"id_tahun\") REFERENCES \"tahun_masuk\"(\"id_tahun_masuk\")",
        "ALTER TABLE \"siswa\" ADD CONSTRAINT \"siswa_id_account_fkey\" FOREIGN KEY (\"id_account\") REFERENCES \"accounts\"(\"id\") ON DELETE CASCADE",
        "ALTER TABLE \"siswa\" ADD CONSTRAINT \"siswa_id_kelas_fkey\" FOREIGN KEY (\"id_kelas\") REFERENCES \"kelas\"(\"id_kelas\")",
        "ALTER TABLE \"siswa\" ADD CONSTRAINT \"siswa_id_tahun_fkey\" FOREIGN KEY (\"id_tahun_masuk\") REFERENCES \"tahun_masuk\"(\"id_tahun_masuk\")",
        "ALTER TABLE \"staff\" ADD CONSTRAINT \"staff_id_account_fkey\" FOREIGN KEY (\"id_account\") REFERENCES \"accounts\"(\"id\") ON DELETE CASCADE",
        "ALTER TABLE \"waktu_sholat\" ADD CONSTRAINT \"waktu_sholat_id_jenis_fkey\" FOREIGN KEY (\"id_jenis\") REFERENCES \"jenis_sholat\"(\"id_jenis\")",
        "ALTER TABLE \"wali_kelas\" ADD CONSTRAINT \"wali_kelas_id_kelas_fkey\" FOREIGN KEY (\"id_kelas\") REFERENCES \"kelas\"(\"id_kelas\")",
        "ALTER TABLE \"wali_kelas\" ADD CONSTRAINT \"wali_kelas_id_staff_fkey\" FOREIGN KEY (\"id_staff\") REFERENCES \"staff\"(\"id_staff\")"
    ]
    
    for stmt in schema_sql:
        try:
            connection.execute(text(stmt))
            connection.commit()
            # dprint(f"  - Success: {stmt[:50].strip()}...")
        except Exception as e:
            dprint(f"  - Error: {stmt[:50].strip()}... -> {e}")
            connection.rollback()
    dprint("  - Schema adjustment complete.")

def part_1_reference(connection):
    dprint("\n--- [PART 1] INITIALIZING REFERENCE DATA ---")
    connection.execute(text("""
        INSERT INTO tahun_masuk (tahun, is_active)
        VALUES ('2023/2024', true)
        ON CONFLICT (tahun) DO UPDATE SET is_active = EXCLUDED.is_active
    """))
    id_tahun = connection.execute(text("SELECT id_tahun_masuk FROM tahun_masuk WHERE tahun = '2023/2024'")).scalar()
    connection.commit()

    semesters = [
        {'id_tahun': id_tahun, 'semester': 1, 'mulai': '2023-07-01', 'selesai': '2023-12-31'},
        {'id_tahun': id_tahun, 'semester': 2, 'mulai': '2024-01-01', 'selesai': '2024-06-30'}
    ]
    for sem in semesters:
        connection.execute(text("""
            INSERT INTO semester_akademik (id_tahun, semester, tanggal_mulai, tanggal_selesai)
            VALUES (:id_tahun, :semester, :mulai, :selesai)
            ON CONFLICT (id_tahun, semester) DO NOTHING
        """), sem)
    
    # jenis_sholat: Subuh, Dzuhur, Ashar, Maghrib, Isya, Dhuha, Jumat
    # butuh_giliran: Dhuha likely needs rotation
    jenis_sholat = [
        ('Subuh', False), ('Dzuhur', False), ('Ashar', False), 
        ('Maghrib', False), ('Isya', False), ('Dhuha', True), ('Jumat', False)
    ]
    for nama, giliran in jenis_sholat:
        connection.execute(text("""
            INSERT INTO jenis_sholat (nama_jenis, butuh_giliran) 
            VALUES (:n, :g) 
            ON CONFLICT (nama_jenis) DO UPDATE SET butuh_giliran = EXCLUDED.butuh_giliran
        """), {'n': nama, 'g': giliran})
    connection.commit()
    dprint("  - Reference data initialized.")
    return id_tahun

def part_2_students(connection, id_tahun):
    dprint("\n--- [PART 2] IMPORTING STUDENTS ---")
    if not os.path.exists('siswa.csv'):
        dprint("  - Error: siswa.csv missing.")
        return

    siswa_list = []
    unique_kelas = set()
    with open('siswa.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            tingkatan = get_tingkatan_value(row['tingkatan'])
            jurusan = row['jurusan'].strip()
            part = row['part'].strip()
            unique_kelas.add((tingkatan, jurusan, part))
            siswa_list.append({
                'nis': row['nis'].strip(), 
                'nama': row['nama_siswa'].strip(), 
                'jk': row['jk'].strip(), 
                'tingkatan': tingkatan, 
                'jurusan': jurusan, 
                'part': part,
                'kelas_name': row['kelas'].strip()
            })

    # Skip accounts insertion - as per user request (accounts table should be empty)
    
    kelas_id_map = {}
    for t, j, p in sorted(unique_kelas):
        res = connection.execute(text("SELECT id_kelas FROM kelas WHERE tingkatan=:t AND jurusan=:j AND part=:p"), {'t':t,'j':j,'p':p}).fetchone()
        if res: kelas_id_map[(t,j,p)] = res[0]
        else:
            kid = connection.execute(text("INSERT INTO kelas (tingkatan, jurusan, part) VALUES (:t,:j,:p) RETURNING id_kelas"), {'t':t,'j':j,'p':p}).scalar()
            kelas_id_map[(t,j,p)] = kid
    
    # Get current academic year string
    year_str = connection.execute(text("SELECT tahun FROM tahun_masuk WHERE id_tahun_masuk = :tid"), {'tid': id_tahun}).scalar()

    for i in range(0, len(siswa_list), batch_size):
        batch = siswa_list[i:i+batch_size]
        placeholders = []
        params = {}
        for j, s in enumerate(batch):
            kid = kelas_id_map.get((s['tingkatan'], s['jurusan'], s['part']))
            placeholders.append(f"(:nis_{j}, :nama_{j}, :jk_{j}, :kid_{j}, :tid, 'active', :year_str, :jurusan_{j}, :kelas_{j}, false)")
            params[f"nis_{j}"] = s['nis']
            params[f"nama_{j}"] = s['nama']
            params[f"jk_{j}"] = s['jk']
            params[f"kid_{j}"] = kid
            params[f"jurusan_{j}"] = s['jurusan']
            params[f"kelas_{j}"] = s['kelas_name']
        params['tid'] = id_tahun
        params['year_str'] = year_str
        connection.execute(text(f"INSERT INTO siswa (nis, nama_siswa, jk, id_kelas, id_tahun_masuk, class_status, academic_year, jurusan, kelas, is_registered) VALUES {', '.join(placeholders)} ON CONFLICT (nis) DO NOTHING"), params)
    connection.commit()
    dprint(f"  - {len(siswa_list)} students imported (no accounts created).")

def part_3_staff(connection):
    dprint("\n--- [PART 3] IMPORTING STAFF ---")
    if not os.path.exists('guru.csv'):
        dprint("  - Warning: guru.csv missing.")
        return

    staff_list = []
    with open('guru.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, 1):
            nip = row['nip'].strip() or generate_nip(i)
            staff_list.append({'nip': nip, 'nama': row['nama'].strip(), 'tipe': row['tipe_staff'].strip().lower() or 'guru'})

    for s in staff_list:
        # Skip accounts insertion - as per user request (accounts table should be empty)
        connection.execute(text("INSERT INTO staff (nip, nama, tipe_staff) VALUES (:n, :nm, :t) ON CONFLICT (nip) DO NOTHING"), {'n': s['nip'], 'nm': s['nama'], 't': s['tipe']})
    connection.commit()
    dprint(f"  - {len(staff_list)} staff members imported (no accounts created).")

def part_4_schedules(connection):
    dprint("\n--- [PART 4] SETTING PRAYER SCHEDULES ---")
    jenis_ids = {row[0]: row[1] for row in connection.execute(text("SELECT nama_jenis, id_jenis FROM jenis_sholat")).fetchall()}
    
    waktu_defaults = [('Subuh','04:00:00','05:00:00'),('Dhuha','07:30:00','08:30:00'),('Dzuhur','12:00:00','13:00:00'),('Ashar','15:15:00','16:15:00'),('Maghrib','17:45:00','18:45:00'),('Isya','19:00:00','20:00:00'),('Jumat','11:45:00','13:00:00')]
    for jname, start, end in waktu_defaults:
        if jname in jenis_ids:
            connection.execute(text("INSERT INTO waktu_sholat (id_jenis, waktu_mulai, waktu_selesai) VALUES (:id, :s, :e) ON CONFLICT DO NOTHING"), {'id': jenis_ids[jname], 's': start, 'e': end})
    
    days = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Ahad']
    for day in days:
        for jname in ['Subuh', 'Dzuhur', 'Ashar', 'Maghrib', 'Isya']:
            if jname in jenis_ids:
                connection.execute(text("INSERT INTO jadwal_sholat_template (hari, id_jenis) VALUES (:h, :id) ON CONFLICT DO NOTHING"), {'h': day, 'id': jenis_ids[jname]})
        if day in ['Senin', 'Selasa', 'Rabu', 'Kamis']:
            if 'Dhuha' in jenis_ids:
                connection.execute(text("INSERT INTO jadwal_sholat_template (hari, id_jenis) VALUES (:h, :id) ON CONFLICT DO NOTHING"), {'h': day, 'id': jenis_ids['Dhuha']})
        if day == 'Jumat':
            if 'Jumat' in jenis_ids:
                connection.execute(text("INSERT INTO jadwal_sholat_template (hari, id_jenis) VALUES (:h, :id) ON CONFLICT DO NOTHING"), {'h': day, 'id': jenis_ids['Jumat']})
    
    jurusan_list = [r[0] for r in connection.execute(text("SELECT DISTINCT jurusan FROM kelas")).fetchall()]
    day_rot = ['Senin', 'Selasa', 'Rabu', 'Kamis']
    for i, jur in enumerate(jurusan_list):
        connection.execute(text("INSERT INTO giliran_dhuha (jurusan, hari) VALUES (:j, :h) ON CONFLICT DO NOTHING"), {'j': jur, 'h': day_rot[i % 4]})
    connection.commit()
    dprint("  - Schedules and rotations initialized.")

def part_5_wali_kelas(connection):
    dprint("\n--- [PART 5] ASSIGNING WALI KELAS ---")
    kelas_ids = [r[0] for r in connection.execute(text("SELECT id_kelas FROM kelas ORDER BY id_kelas")).fetchall()]
    staff_ids = [r[0] for r in connection.execute(text("SELECT id_staff FROM staff WHERE tipe_staff = 'guru' ORDER BY id_staff")).fetchall()]
    num_assign = min(len(kelas_ids), len(staff_ids))
    for i in range(num_assign):
        connection.execute(text("INSERT INTO wali_kelas (id_kelas, id_staff) VALUES (:k, :s) ON CONFLICT (id_kelas) DO NOTHING"), {'k': kelas_ids[i], 's': staff_ids[i]})
    
    # connection.execute(text("SELECT setval('accounts_id_seq', (SELECT MAX(id) FROM accounts))"))
    connection.commit()
    dprint(f"  - {num_assign} homeroom teachers assigned.")

def main():
    while True:
        print("\n=== DATABASE IMPORT TOOL MENU ===")
        print("0. Apply/Reset Schema (Part 0)")
        print("1. Initialize Reference Data (Part 1)")
        print("2. Import Students (Part 2)")
        print("3. Import Staff (Part 3)")
        print("4. Setup Prayer Schedules (Part 4)")
        print("5. Assign Wali Kelas (Part 5)")
        print("6. Run All (1-5)")
        print("Q. Quit")
        
        choice = input("\nEnter choice: ").strip().upper()
        
        if choice == 'Q':
            break
        
        try:
            with engine.begin() as connection:
                if choice == '0':
                    part_0_schema(connection)
                elif choice == '1':
                    part_1_reference(connection)
                elif choice == '2':
                    id_tahun = connection.execute(text("SELECT id_tahun_masuk FROM tahun_masuk WHERE is_active = true")).scalar()
                    if not id_tahun: dprint("Error: No active year found. Run Part 1 first.")
                    else: part_2_students(connection, id_tahun)
                elif choice == '3':
                    part_3_staff(connection)
                elif choice == '4':
                    part_4_schedules(connection)
                elif choice == '5':
                    part_5_wali_kelas(connection)
                elif choice == '6':
                    part_0_schema(connection)
                    tid = part_1_reference(connection)
                    part_2_students(connection, tid)
                    part_3_staff(connection)
                    part_4_schedules(connection)
                    part_5_wali_kelas(connection)
                else:
                    print("Invalid choice.")
        except Exception as e:
            dprint(f"Error: {e}")
            import traceback
            dprint(traceback.format_exc())

if __name__ == '__main__':
    main()
