import sqlite3
from models import (
    Bus,
    BusEksekutif,
    BusEkonomi,
    Rute,
    Penumpang,
    Jadwal,
    Pemesanan,
)


class DatabaseTiketBus:
    """Mengelola penyimpanan permanen SQLite dan sinkronisasi objek OOP."""

    def __init__(self, db_name: str = "tiket_bus.db"):
        self.db_name = db_name
        self.buat_tabel()
        self._migrasi_kolom()
        self.inisialisasi_data_awal()

    def _koneksi(self):
        conn = sqlite3.connect(self.db_name)
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def buat_tabel(self):
        with self._koneksi() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS rute (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    asal TEXT NOT NULL,
                    tujuan TEXT NOT NULL,
                    jarak_km INTEGER NOT NULL,
                    tarif_dasar INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS bus (
                    plat_nomor TEXT PRIMARY KEY,
                    tipe TEXT NOT NULL,
                    baris INTEGER NOT NULL,
                    kursi_kiri INTEGER NOT NULL,
                    kursi_kanan INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS jadwal (
                    kode TEXT PRIMARY KEY,
                    rute_id INTEGER NOT NULL,
                    plat_nomor TEXT NOT NULL,
                    tanggal TEXT NOT NULL,
                    jam TEXT NOT NULL,
                    FOREIGN KEY (rute_id) REFERENCES rute(id) ON DELETE CASCADE,
                    FOREIGN KEY (plat_nomor) REFERENCES bus(plat_nomor) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS penumpang (
                    no_hp TEXT PRIMARY KEY,
                    nama TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pemesanan (
                    kode TEXT PRIMARY KEY,
                    jadwal_kode TEXT NOT NULL,
                    no_hp_penumpang TEXT NOT NULL,
                    daftar_kursi TEXT NOT NULL,
                    diskon INTEGER DEFAULT 0,
                    metode_bayar TEXT DEFAULT 'Tunai (Loket)',
                    biaya_admin INTEGER DEFAULT 0,
                    total_harga INTEGER NOT NULL,
                    FOREIGN KEY (jadwal_kode) REFERENCES jadwal(kode) ON DELETE CASCADE,
                    FOREIGN KEY (no_hp_penumpang) REFERENCES penumpang(no_hp)
                );
                """
            )
            conn.commit()

    def _migrasi_kolom(self):
        """Memastikan database lama tetap kompatibel dengan kolom baru."""
        with self._koneksi() as conn:
            kolom_ada = {
                row[1] for row in conn.execute("PRAGMA table_info(pemesanan)").fetchall()
            }
            if "diskon" not in kolom_ada:
                conn.execute("ALTER TABLE pemesanan ADD COLUMN diskon INTEGER DEFAULT 0")
            if "metode_bayar" not in kolom_ada:
                conn.execute(
                    "ALTER TABLE pemesanan ADD COLUMN metode_bayar TEXT DEFAULT 'Tunai (Loket)'"
                )
            if "biaya_admin" not in kolom_ada:
                conn.execute("ALTER TABLE pemesanan ADD COLUMN biaya_admin INTEGER DEFAULT 0")
            conn.commit()

    def inisialisasi_data_awal(self):
        """Hanya mengisi data master (Rute, Bus, Jadwal) jika DB kosong, tanpa data user/pemesanan."""
        with self._koneksi() as conn:
            ada_jadwal_lama = conn.execute(
                "SELECT COUNT(*) FROM jadwal WHERE kode = 'JD01'"
            ).fetchone()[0]

            if ada_jadwal_lama > 0:
                conn.executescript(
                    """
                    DELETE FROM pemesanan;
                    DELETE FROM jadwal;
                    DELETE FROM bus;
                    DELETE FROM rute;
                    DELETE FROM penumpang;
                    DELETE FROM sqlite_sequence;
                    """
                )
                conn.commit()

            jml_rute = conn.execute("SELECT COUNT(*) FROM rute").fetchone()[0]
            jml_bus = conn.execute("SELECT COUNT(*) FROM bus").fetchone()[0]

            if jml_rute == 0 and jml_bus == 0:
                # 1. Data Master Rute (5 Rute)
                rute_data = [
                    ("Denpasar", "Surabaya", 420, 200000),
                    ("Denpasar", "Malang", 390, 185000),
                    ("Denpasar", "Yogyakarta", 680, 320000),
                    ("Surabaya", "Jakarta", 780, 350000),
                    ("Bandung", "Yogyakarta", 450, 210000),
                ]
                rute_ids = []
                for asal, tujuan, jarak, tarif in rute_data:
                    cur = conn.execute(
                        "INSERT INTO rute (asal, tujuan, jarak_km, tarif_dasar) VALUES (?, ?, ?, ?)",
                        (asal, tujuan, jarak, tarif),
                    )
                    rute_ids.append(cur.lastrowid)

                # 2. Data Master Armada Bus (4 Bus)
                bus_data = [
                    ("DK 7001 AB", "Eksekutif", 5, 2, 2),
                    ("DK 7002 CD", "Ekonomi", 4, 2, 3),
                    ("DK 7008 EX", "Eksekutif", 6, 2, 2),
                    ("L 7120 UB", "Ekonomi", 5, 2, 3),
                ]
                conn.executemany(
                    "INSERT INTO bus (plat_nomor, tipe, baris, kursi_kiri, kursi_kanan) VALUES (?, ?, ?, ?, ?)",
                    bus_data,
                )

                # 3. Data Master Jadwal Keberangkatan (5 Jadwal: J1 - J5)
                jadwal_data = [
                    ("J1", rute_ids[0], "DK 7001 AB", "12-12-2026", "20:00"),
                    ("J2", rute_ids[1], "DK 7002 CD", "12-12-2026", "08:30"),
                    ("J3", rute_ids[2], "DK 7008 EX", "13-12-2026", "17:00"),
                    ("J4", rute_ids[3], "L 7120 UB", "13-12-2026", "19:30"),
                    ("J5", rute_ids[4], "DK 7001 AB", "14-12-2026", "07:00"),
                ]
                conn.executemany(
                    "INSERT INTO jadwal (kode, rute_id, plat_nomor, tanggal, jam) VALUES (?, ?, ?, ?, ?)",
                    jadwal_data,
                )
                conn.commit()

    def reset_data_demo(self):
        """Mengosongkan seluruh tabel (termasuk penumpang & pemesanan) lalu mengisi ulang master data."""
        with self._koneksi() as conn:
            conn.executescript(
                """
                DELETE FROM pemesanan;
                DELETE FROM jadwal;
                DELETE FROM bus;
                DELETE FROM rute;
                DELETE FROM penumpang;
                DELETE FROM sqlite_sequence;
                """
            )
            conn.commit()
        self.inisialisasi_data_awal()

    # =========================================================================
    # CRUD DATA MASTER
    # =========================================================================

    def simpan_rute(self, rute: Rute) -> int:
        query = "INSERT INTO rute (asal, tujuan, jarak_km, tarif_dasar) VALUES (?, ?, ?, ?)"
        with self._koneksi() as conn:
            cur = conn.execute(
                query, (rute.asal, rute.tujuan, rute.jarak_km, rute.tarif_dasar)
            )
            conn.commit()
            return cur.lastrowid

    def ubah_tarif_rute(self, rute_id: int, tarif_baru: int):
        with self._koneksi() as conn:
            conn.execute(
                "UPDATE rute SET tarif_dasar = ? WHERE id = ?", (tarif_baru, rute_id)
            )
            conn.commit()

    def hapus_rute(self, rute_id: int):
        with self._koneksi() as conn:
            conn.execute("DELETE FROM rute WHERE id = ?", (rute_id,))
            conn.commit()

    def simpan_bus(self, bus: Bus):
        if isinstance(bus, BusEksekutif):
            tipe = "Eksekutif"
        elif isinstance(bus, BusEkonomi):
            tipe = "Ekonomi"
        else:
            tipe = "Reguler"

        query = """
        INSERT INTO bus (plat_nomor, tipe, baris, kursi_kiri, kursi_kanan)
        VALUES (?, ?, ?, ?, ?)
        """
        with self._koneksi() as conn:
            conn.execute(
                query,
                (bus.plat_nomor, tipe, bus._baris, bus._kursi_kiri, bus._kursi_kanan),
            )
            conn.commit()

    def hapus_bus(self, plat_nomor: str):
        with self._koneksi() as conn:
            conn.execute("DELETE FROM bus WHERE plat_nomor = ?", (plat_nomor,))
            conn.commit()

    def simpan_jadwal(self, jadwal: Jadwal, rute_id: int):
        query = """
        INSERT INTO jadwal (kode, rute_id, plat_nomor, tanggal, jam)
        VALUES (?, ?, ?, ?, ?)
        """
        with self._koneksi() as conn:
            conn.execute(
                query,
                (
                    jadwal.kode,
                    rute_id,
                    jadwal._bus.plat_nomor,
                    jadwal._tanggal,
                    jadwal._jam,
                ),
            )
            conn.commit()

    def hapus_jadwal(self, kode_jadwal: str):
        with self._koneksi() as conn:
            conn.execute("DELETE FROM jadwal WHERE kode = ?", (kode_jadwal,))
            conn.commit()

    # =========================================================================
    # CRUD TRANSAKSI PEMESANAN & PENUMPANG
    # =========================================================================

    def simpan_penumpang(self, penumpang: Penumpang):
        query = """
        INSERT INTO penumpang (no_hp, nama) VALUES (?, ?)
        ON CONFLICT(no_hp) DO UPDATE SET nama = excluded.nama
        """
        with self._koneksi() as conn:
            conn.execute(query, (penumpang.no_hp, penumpang.nama))
            conn.commit()

    def hitung_riwayat_penumpang(self, no_hp: str) -> int:
        with self._koneksi() as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM pemesanan WHERE no_hp_penumpang = ?", (no_hp,)
            ).fetchone()
            return row[0] if row else 0

    def simpan_pemesanan(self, pesanan: Pemesanan):
        self.simpan_penumpang(pesanan._penumpang)
        label_kursi = ",".join(k.label for k in pesanan._daftar_kursi)
        query = """
        INSERT INTO pemesanan (
            kode, jadwal_kode, no_hp_penumpang, daftar_kursi,
            diskon, metode_bayar, biaya_admin, total_harga
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        with self._koneksi() as conn:
            conn.execute(
                query,
                (
                    pesanan.kode,
                    pesanan._jadwal.kode,
                    pesanan._penumpang.no_hp,
                    label_kursi,
                    pesanan._diskon,
                    pesanan._metode_bayar,
                    pesanan._biaya_admin,
                    pesanan.total_harga,
                ),
            )
            conn.commit()

    def update_kursi_pemesanan(self, kode_pesanan: str, daftar_kursi_baru: list):
        label_str = ",".join(k.label for k in daftar_kursi_baru)
        with self._koneksi() as conn:
            conn.execute(
                "UPDATE pemesanan SET daftar_kursi = ? WHERE kode = ?",
                (label_str, kode_pesanan),
            )
            conn.commit()

    def hapus_pemesanan(self, kode_pesanan: str):
        with self._koneksi() as conn:
            conn.execute("DELETE FROM pemesanan WHERE kode = ?", (kode_pesanan,))
            conn.commit()

    # =========================================================================
    # MEMUAT SELURUH STATE OBJEK DARI DATABASE
    # =========================================================================

    def muat_semua_state(self):
        Bus.jumlah_bus = 0
        Pemesanan.jumlah_pemesanan = 0

        rute_map = {}
        bus_map = {}
        jadwal_map = {}
        penumpang_map = {}
        pemesanan_list = []

        with self._koneksi() as conn:
            for r_id, asal, tujuan, jarak, tarif in conn.execute(
                "SELECT id, asal, tujuan, jarak_km, tarif_dasar FROM rute ORDER BY id ASC"
            ):
                rute_map[r_id] = Rute(asal, tujuan, jarak, tarif)

            for plat, tipe, baris, kiri, kanan in conn.execute(
                "SELECT plat_nomor, tipe, baris, kursi_kiri, kursi_kanan FROM bus"
            ):
                if tipe == "Eksekutif":
                    bus_map[plat] = BusEksekutif(plat, baris)
                elif tipe == "Ekonomi":
                    bus_map[plat] = BusEkonomi(plat, baris)
                else:
                    bus_map[plat] = Bus(plat, baris, kiri, kanan)

            for kode, r_id, plat, tanggal, jam in conn.execute(
                "SELECT kode, rute_id, plat_nomor, tanggal, jam FROM jadwal ORDER BY kode ASC"
            ):
                if r_id in rute_map and plat in bus_map:
                    jadwal_map[kode] = Jadwal(
                        kode, rute_map[r_id], bus_map[plat], tanggal, jam
                    )

            for no_hp, nama in conn.execute("SELECT no_hp, nama FROM penumpang"):
                penumpang_map[no_hp] = Penumpang(nama, no_hp)

            max_nomor_psn = 0
            for (
                kode_psn,
                j_kode,
                no_hp,
                kursi_str,
                diskon,
                metode_bayar,
                biaya_admin,
            ) in conn.execute(
                """
                SELECT kode, jadwal_kode, no_hp_penumpang, daftar_kursi,
                       COALESCE(diskon, 0), COALESCE(metode_bayar, 'Tunai (Loket)'),
                       COALESCE(biaya_admin, 0)
                FROM pemesanan ORDER BY kode ASC
                """
            ):
                if j_kode in jadwal_map and no_hp in penumpang_map:
                    daftar_label = [k.strip() for k in kursi_str.split(",") if k.strip()]
                    pesanan = jadwal_map[j_kode].pesan(
                        penumpang_map[no_hp], daftar_label, diskon=diskon
                    )
                    pesanan._Pemesanan__kode = kode_psn
                    pesanan._metode_bayar = metode_bayar
                    pesanan._biaya_admin = biaya_admin
                    pesanan._Pemesanan__total = max(
                        0, pesanan._subtotal - diskon + biaya_admin
                    )
                    pemesanan_list.append(pesanan)

                    try:
                        nomor_urut = int(kode_psn.replace("PSN", "").replace("P", ""))
                        max_nomor_psn = max(max_nomor_psn, nomor_urut)
                    except ValueError:
                        pass

            Pemesanan.jumlah_pemesanan = max_nomor_psn

        return rute_map, bus_map, jadwal_map, penumpang_map, pemesanan_list
