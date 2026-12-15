import os
from datetime import datetime
from exceptions import (
    TiketBusError,
    DataTidakValidError,
    KursiTidakDitemukanError,
    KursiSudahDipesanError,
    PemesananTidakValidError,
)
from models import (
    BusEksekutif,
    BusEkonomi,
    Rute,
    Penumpang,
    Jadwal,
    Pemesanan,
    PembayaranTunai,
    TransferBank,
    PembayaranQRIS,
)
from database import DatabaseTiketBus


class _BatalInput(Exception):
    """Sinyal internal saat pengguna mengetik '0' atau 'batal' pada formulir."""
    pass


class Warna:
    """Kode warna ANSI bawaan terminal (tanpa library eksternal)."""

    RESET = "\033[0m"
    TEBAL = "\033[1m"
    REDUP = "\033[2m"
    MERAH = "\033[91m"
    HIJAU = "\033[92m"
    KUNING = "\033[93m"
    BIRU = "\033[94m"
    UNGU = "\033[95m"
    CYAN = "\033[96m"
    PUTIH = "\033[97m"

    @staticmethod
    def aktifkan_windows():
        if os.name == "nt":
            os.system("")


class AplikasiTiketBusTUI:
    """Terminal User Interface (TUI) Modern untuk Sistem Pemesanan Tiket Bus."""

    def __init__(self, db: DatabaseTiketBus):
        Warna.aktifkan_windows()
        self.db = db
        self.lebar = 89
        self.muat_ulang_state()

    def muat_ulang_state(self):
        (
            self.rute_map,
            self.bus_map,
            self.jadwal_map,
            self.penumpang_map,
            self.pemesanan_list,
        ) = self.db.muat_semua_state()

    def bersihkan_layar(self):
        os.system("cls" if os.name == "nt" else "clear")

    def jeda(self):
        input(f"\n{Warna.REDUP}Tekan [ENTER] untuk melanjutkan...{Warna.RESET}")

    def pad_warna(self, teks: str, lebar: int, kode_warna: str = "", align: str = "<") -> str:
        """Memastikan padding rapi sebelum kode warna ANSI ditambahkan."""
        if len(teks) > lebar:
            teks = teks[: max(0, lebar - 2)] + ".." if lebar >= 3 else teks[:lebar]
        if align == ">":
            terformat = f"{teks:>{lebar}}"
        elif align == "^":
            terformat = f"{teks:^{lebar}}"
        else:
            terformat = f"{teks:<{lebar}}"
        return f"{kode_warna}{terformat}{Warna.RESET}" if kode_warna else terformat

    def cetak_header(self, subjudul: str = "SISTEM PEMESANAN TIKET BUS ANTAR KOTA"):
        dalam = self.lebar - 2
        garis = "═" * dalam
        judul_utama = self.pad_warna(
            "APLIKASI RESERVASI TIKET BUS (PBO + SQLITE)", dalam, Warna.TEBAL + Warna.CYAN, "^"
        )
        sub_teks = self.pad_warna(subjudul, dalam, Warna.KUNING, "^")
        print(f"{Warna.CYAN}╔{garis}╗{Warna.RESET}")
        print(f"{Warna.CYAN}║{Warna.RESET}{judul_utama}{Warna.CYAN}║{Warna.RESET}")
        print(f"{Warna.CYAN}║{Warna.RESET}{sub_teks}{Warna.CYAN}║{Warna.RESET}")
        print(f"{Warna.CYAN}╚{garis}╝{Warna.RESET}")

    def cetak_kotak_menu(self, daftar_baris: list):
        dalam = self.lebar - 2
        garis = "─" * dalam
        print(f"{Warna.BIRU}┌{garis}┐{Warna.RESET}")
        for baris in daftar_baris:
            isi = self.pad_warna(f"  {baris}", dalam, Warna.PUTIH, "<")
            print(f"{Warna.BIRU}│{Warna.RESET}{isi}{Warna.BIRU}│{Warna.RESET}")
        print(f"{Warna.BIRU}└{garis}┘{Warna.RESET}")

    def input_batal(self, pesan: str) -> str:
        nilai = input(pesan).strip()
        if nilai.lower() in ("0", "batal"):
            raise _BatalInput()
        return nilai

    def input_angka_bulat(self, pesan: str, minimal: int = 1, izinkan_batal: bool = True) -> int:
        while True:
            raw = input(pesan).strip()
            if izinkan_batal and raw.lower() in ("0", "batal") and minimal >= 1:
                raise _BatalInput()
            try:
                nilai = int(raw)
                if nilai >= minimal:
                    return nilai
                print(f"  {Warna.MERAH}[!] Angka minimal harus {minimal}!{Warna.RESET}")
            except ValueError:
                print(f"  {Warna.MERAH}[!] Error: Masukkan angka bulat yang valid!{Warna.RESET}")

    def buat_progress_bar(self, kosong: int, kapasitas: int, panjang: int = 8) -> str:
        terisi = kapasitas - kosong
        rasio = terisi / kapasitas if kapasitas > 0 else 0
        blok_isi = int(round(rasio * panjang))
        bar = "█" * blok_isi + "░" * (panjang - blok_isi)
        return f"[{bar}] {kosong}/{kapasitas}"

    # =========================================================================
    # VISUALISASI TABEL JADWAL, DENAH KURSI & EXPORT E-TIKET
    # =========================================================================

    def tampilkan_daftar_jadwal(self, daftar_jadwal=None):
        jadwal_tampil = daftar_jadwal if daftar_jadwal is not None else list(self.jadwal_map.values())

        print(f"{Warna.CYAN}┌────────┬─────────────────────────┬──────────────────┬──────────────┬──────────────────┐{Warna.RESET}")
        print(
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Kode  {Warna.RESET} "
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Rute Perjalanan        {Warna.RESET} "
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Waktu Berangkat {Warna.RESET} "
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Tarif/Kursi {Warna.RESET} "
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Okupansi/Kosong {Warna.RESET} {Warna.CYAN}│{Warna.RESET}"
        )
        print(f"{Warna.CYAN}├────────┼─────────────────────────┼──────────────────┼──────────────┼──────────────────┤{Warna.RESET}")

        if not jadwal_tampil:
            kosong_msg = self.pad_warna("Tidak ada jadwal yang sesuai kriteria", 85, Warna.KUNING, "^")
            print(f"{Warna.CYAN}│{Warna.RESET} {kosong_msg} {Warna.CYAN}│{Warna.RESET}")
        else:
            for j in jadwal_tampil:
                rute_str = f"{j._rute.asal} - {j._rute.tujuan}"
                waktu_str = f"{j._tanggal} {j._jam}"
                tarif_str = f"Rp{j.harga_per_kursi:,}"
                jml_kosong = len(j.kursi_kosong())
                bar_str = self.buat_progress_bar(jml_kosong, j._bus.kapasitas)

                warna_sisa = Warna.HIJAU if jml_kosong > 3 else (Warna.KUNING if jml_kosong > 0 else Warna.MERAH)

                c_kode = self.pad_warna(j.kode, 6, Warna.TEBAL + Warna.CYAN, "<")
                c_rute = self.pad_warna(rute_str, 23, "", "<")
                c_waktu = self.pad_warna(waktu_str, 16, "", "<")
                c_tarif = self.pad_warna(tarif_str, 12, Warna.KUNING, ">")
                c_sisa = self.pad_warna(bar_str, 16, warna_sisa, ">")

                print(
                    f"{Warna.CYAN}│{Warna.RESET} {c_kode} "
                    f"{Warna.CYAN}│{Warna.RESET} {c_rute} "
                    f"{Warna.CYAN}│{Warna.RESET} {c_waktu} "
                    f"{Warna.CYAN}│{Warna.RESET} {c_tarif} "
                    f"{Warna.CYAN}│{Warna.RESET} {c_sisa} {Warna.CYAN}│{Warna.RESET}"
                )

        print(f"{Warna.CYAN}└────────┴─────────────────────────┴──────────────────┴──────────────┴──────────────────┘{Warna.RESET}")

    def tampilkan_denah_kursi(self, jadwal: Jadwal):
        bus = jadwal._bus
        semua_kursi = jadwal._Jadwal__daftar_kursi
        per_baris = bus._kursi_kiri + bus._kursi_kanan

        print(f"\n  {Warna.TEBAL}Armada :{Warna.RESET} {bus.info_konfigurasi()}")
        print(f"  {Warna.TEBAL}Tarif  :{Warna.RESET} {Warna.KUNING}Rp{jadwal.harga_per_kursi:,}{Warna.RESET} / kursi")
        print(
            f"  {Warna.TEBAL}Status :{Warna.RESET} "
            f"{Warna.HIJAU}[1A] Tersedia{Warna.RESET}  |  "
            f"{Warna.MERAH}[XX] Sudah Dipesan{Warna.RESET}"
        )
        print(f"  {Warna.CYAN}┌────────────────────── DEPAN (SOPIR) ──────────────────────┐{Warna.RESET}")

        for b in range(bus._baris):
            awal = b * per_baris
            baris_kursi = semua_kursi[awal : awal + per_baris]
            kiri = baris_kursi[: bus._kursi_kiri]
            kanan = baris_kursi[bus._kursi_kiri :]

            str_kiri_warna = " ".join(
                f"{Warna.MERAH}[XX]{Warna.RESET}" if k.dipesan else f"{Warna.HIJAU}[{k.label}]{Warna.RESET}"
                for k in kiri
            )
            str_kanan_warna = " ".join(
                f"{Warna.MERAH}[XX]{Warna.RESET}" if k.dipesan else f"{Warna.HIJAU}[{k.label}]{Warna.RESET}"
                for k in kanan
            )

            len_mentah = (len(kiri) * 5 - 1) + 8 + (len(kanan) * 5 - 1)
            sisa_spasi = max(0, 57 - len_mentah)
            pad_kiri = " " * (sisa_spasi // 2)
            pad_kanan = " " * (sisa_spasi - (sisa_spasi // 2))

            baris_visual = f"{pad_kiri}{str_kiri_warna}   {Warna.REDUP}║{Warna.RESET}    {str_kanan_warna}{pad_kanan}"
            print(f"  {Warna.CYAN}│{Warna.RESET} {baris_visual} {Warna.CYAN}│{Warna.RESET}")

        print(f"  {Warna.CYAN}└───────────────────────── BELAKANG ────────────────────────┘{Warna.RESET}")

    def cetak_etiket_ke_file(self, pesanan: Pemesanan) -> str:
        folder_script = os.path.dirname(os.path.abspath(__file__))
        nama_file = f"etiket_{pesanan.kode}.txt"
        path_file = os.path.join(folder_script, nama_file)

        j = pesanan._jadwal
        kursi_str = ", ".join(k.label for k in pesanan._daftar_kursi)
        waktu_cetak = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

        isi = [
            "============================================================",
            "                 E-TIKET RESMI PERJALANAN BUS               ",
            "============================================================",
            f"Kode Booking   : {pesanan.kode}",
            f"Waktu Terbit   : {waktu_cetak}",
            "------------------------------------------------------------",
            f"Nama Penumpang : {pesanan._penumpang.nama}",
            f"Nomor HP       : {pesanan._penumpang.no_hp}",
            f"Kode Jadwal    : {j.kode}",
            f"Rute           : {j._rute.asal} -> {j._rute.tujuan} ({j._rute.jarak_km} km)",
            f"Armada         : {j._bus.info_konfigurasi()}",
            f"Keberangkatan  : {j._tanggal} pukul {j._jam}",
            f"Nomor Kursi    : {kursi_str}",
            "------------------------------------------------------------",
            f"Subtotal       : Rp{pesanan._subtotal:,}",
            f"Diskon Member  : -Rp{pesanan._diskon:,}",
            f"Metode Bayar   : {pesanan._metode_bayar}",
            f"Biaya Admin    : Rp{pesanan._biaya_admin:,}",
            f"TOTAL BAYAR    : Rp{pesanan.total_harga:,}",
            "============================================================",
            "Harap tiba di terminal minimal 30 menit sebelum berangkat.",
        ]

        with open(path_file, "w", encoding="utf-8") as f:
            f.write("\n".join(isi))
        return path_file

    # =========================================================================
    # MENU 1: PEMESANAN TIKET BARU
    # =========================================================================

    def menu_pesan_tiket(self):
        self.bersihkan_layar()
        self.cetak_header("TRANSAKSI PEMESANAN TIKET BUS")
        print()
        self.tampilkan_daftar_jadwal()

        if not self.jadwal_map:
            self.jeda()
            return

        print(f"{Warna.REDUP}(Ketik '0' atau 'batal' kapan saja untuk membatalkan proses){Warna.RESET}")

        try:
            kode_jadwal = self.input_batal("\nMasukkan Kode Jadwal (contoh: J1): ").upper()
            jadwal = self.jadwal_map.get(kode_jadwal)
            if not jadwal:
                print(f"  {Warna.MERAH}[!] Jadwal '{kode_jadwal}' tidak ditemukan.{Warna.RESET}")
                self.jeda()
                return

            if not jadwal.kursi_kosong():
                print(f"  {Warna.MERAH}[!] Maaf, seluruh kursi pada jadwal ini sudah penuh.{Warna.RESET}")
                self.jeda()
                return

            self.tampilkan_denah_kursi(jadwal)

            print(f"\n{Warna.TEBAL}--- Data Penumpang ---{Warna.RESET}")
            print(f"{Warna.REDUP}(Format cepat 'Nama; NoHP' atau isi nama saja){Warna.RESET}")
            input_awal = self.input_batal("Nama Penumpang (atau 'Nama; NoHP'): ")

            if ";" in input_awal:
                penumpang = Penumpang.dari_teks(input_awal)
            else:
                no_hp = self.input_batal("Nomor HP (10-13 digit angka)    : ")
                penumpang = Penumpang(input_awal, no_hp)

            kursi_raw = self.input_batal("\nPilih Label Kursi (pisahkan koma, cth: 1A, 1B): ").upper()
            daftar_kursi = [k.strip() for k in kursi_raw.split(",") if k.strip()]

            riwayat_lama = self.db.hitung_riwayat_penumpang(penumpang.no_hp)
            subtotal_awal = jadwal.harga_per_kursi * len(daftar_kursi)
            diskon = int(subtotal_awal * 0.10) if riwayat_lama > 0 else 0

            if diskon > 0:
                print(
                    f"  {Warna.HIJAU}[★] Pelanggan Tetap ({riwayat_lama}x transaksi)! "
                    f"Mendapat diskon 10% (-Rp{diskon:,}){Warna.RESET}"
                )

            print(f"\n{Warna.TEBAL}--- Metode Pembayaran ---{Warna.RESET}")
            print("  [1] Tunai (Loket)   - Biaya Admin Rp0")
            print("  [2] Transfer Bank   - Biaya Admin Rp2.500")
            print("  [3] QRIS Instant    - Biaya Admin 0.7%")
            pilih_bayar = self.input_batal("Pilih metode pembayaran [1-3]: ")

            if pilih_bayar == "1":
                pembayaran = PembayaranTunai()
            elif pilih_bayar == "2":
                pembayaran = TransferBank()
            elif pilih_bayar == "3":
                pembayaran = PembayaranQRIS()
            else:
                print(f"  {Warna.MERAH}[!] Pilihan metode pembayaran tidak valid.{Warna.RESET}")
                self.jeda()
                return

            pesanan = jadwal.pesan(
                penumpang, daftar_kursi, diskon=diskon, pembayaran=pembayaran
            )

            self.db.simpan_pemesanan(pesanan)
            self.penumpang_map[penumpang.no_hp] = penumpang
            self.pemesanan_list.append(pesanan)

        except _BatalInput:
            print(f"\n  {Warna.KUNING}[i] Transaksi dibatalkan oleh pengguna.{Warna.RESET}")
            self.jeda()
            return
        except KursiSudahDipesanError as e:
            print(f"\n  {Warna.MERAH}[GAGAL - Kursi Terisi] {e}{Warna.RESET}")
        except KursiTidakDitemukanError as e:
            print(f"\n  {Warna.MERAH}[GAGAL - Kursi Tidak Ada] {e}{Warna.RESET}")
        except PemesananTidakValidError as e:
            print(f"\n  {Warna.MERAH}[GAGAL - Pesanan Tidak Valid] {e}{Warna.RESET}")
        except DataTidakValidError as e:
            print(f"\n  {Warna.MERAH}[GAGAL - Data Tidak Valid] {e}{Warna.RESET}")
        except TiketBusError as e:
            print(f"\n  {Warna.MERAH}[GAGAL - Sistem Tiket] {e}{Warna.RESET}")
        else:
            rute_info = f"{jadwal.kode} ({jadwal._rute.asal} - {jadwal._rute.tujuan})"
            waktu_info = f"{jadwal._tanggal} pukul {jadwal._jam}"
            kursi_info = ", ".join(daftar_kursi)

            print(f"\n  {Warna.HIJAU}╔══════════════════════════════════════════════════════════════╗{Warna.RESET}")
            print(f"  {Warna.HIJAU}║{Warna.RESET}{self.pad_warna('E-TIKET BERHASIL DITERBITKAN', 62, Warna.TEBAL + Warna.HIJAU, '^')}{Warna.HIJAU}║{Warna.RESET}")
            print(f"  {Warna.HIJAU}╠══════════════════════════════════════════════════════════════╣{Warna.RESET}")
            print(f"  {Warna.HIJAU}║{Warna.RESET} Kode Booking : {self.pad_warna(pesanan.kode, 45, Warna.TEBAL + Warna.CYAN)}{Warna.HIJAU}║{Warna.RESET}")
            print(f"  {Warna.HIJAU}║{Warna.RESET} Penumpang    : {self.pad_warna(str(penumpang), 45)}{Warna.HIJAU}║{Warna.RESET}")
            print(f"  {Warna.HIJAU}║{Warna.RESET} Jadwal / Rute: {self.pad_warna(rute_info, 45)}{Warna.HIJAU}║{Warna.RESET}")
            print(f"  {Warna.HIJAU}║{Warna.RESET} Keberangkatan: {self.pad_warna(waktu_info, 45)}{Warna.HIJAU}║{Warna.RESET}")
            print(f"  {Warna.HIJAU}║{Warna.RESET} Kursi        : {self.pad_warna(kursi_info, 45, Warna.HIJAU)}{Warna.HIJAU}║{Warna.RESET}")
            print(f"  {Warna.HIJAU}║{Warna.RESET} Diskon Member: {self.pad_warna(f'-Rp{pesanan._diskon:,}', 45, Warna.HIJAU)}{Warna.HIJAU}║{Warna.RESET}")
            print(f"  {Warna.HIJAU}║{Warna.RESET} Pembayaran   : {self.pad_warna(f'{pesanan._metode_bayar} (+Rp{pesanan._biaya_admin:,})', 45)}{Warna.HIJAU}║{Warna.RESET}")
            print(f"  {Warna.HIJAU}║{Warna.RESET} Total Bayar  : {self.pad_warna(f'Rp{pesanan.total_harga:,}', 45, Warna.TEBAL + Warna.KUNING)}{Warna.HIJAU}║{Warna.RESET}")
            print(f"  {Warna.HIJAU}╚══════════════════════════════════════════════════════════════╝{Warna.RESET}")
            print(f"  {Warna.REDUP}[INFO] Sisa kursi kosong pada {jadwal.kode}: {len(jadwal.kursi_kosong())} kursi{Warna.RESET}")

            cetak = input("\nSimpan E-Tiket ke file .txt? [y/n]: ").strip().lower()
            if cetak == "y":
                lokasi = self.cetak_etiket_ke_file(pesanan)
                print(f"  {Warna.HIJAU}[✓] E-Tiket tersimpan di: {lokasi}{Warna.RESET}")

        self.jeda()

    # =========================================================================
    # MENU 2: LIHAT JADWAL, FILTER PENCARIAN & DENAH KURSI
    # =========================================================================

    def menu_lihat_jadwal(self):
        hasil_filter = None
        while True:
            self.bersihkan_layar()
            self.cetak_header("JADWAL KEBERANGKATAN, PENCARIAN & DENAH KURSI")
            print()
            self.tampilkan_daftar_jadwal(hasil_filter)

            print("\nOpsi: [1] Cek Denah Kursi  |  [2] Cari/Filter Kota atau Tanggal  |  [3] Reset Filter  |  [0] Kembali")
            opsi = input("Pilih opsi [0-3]: ").strip()

            if opsi == "1":
                kode = input("Masukkan Kode Jadwal (cth: J1): ").strip().upper()
                jadwal = self.jadwal_map.get(kode)
                if jadwal:
                    self.tampilkan_denah_kursi(jadwal)
                else:
                    print(f"  {Warna.MERAH}[!] Kode jadwal '{kode}' tidak ditemukan.{Warna.RESET}")
                self.jeda()

            elif opsi == "2":
                kata_kunci = input("Masukkan nama kota (asal/tujuan) atau tanggal: ").strip().lower()
                hasil_filter = [
                    j
                    for j in self.jadwal_map.values()
                    if kata_kunci in j._rute.asal.lower()
                    or kata_kunci in j._rute.tujuan.lower()
                    or kata_kunci in j._tanggal.lower()
                ]

            elif opsi == "3":
                hasil_filter = None

            elif opsi == "0":
                break
            else:
                print(f"  {Warna.MERAH}[!] Pilihan tidak valid.{Warna.RESET}")
                self.jeda()

    # =========================================================================
    # MENU 3: RIWAYAT PEMESANAN, CARI TIKET, PINDAH KURSI & MANIFEST
    # =========================================================================

    def tampilkan_tabel_pesanan(self, daftar_pesanan: list):
        print(f"\n{Warna.CYAN}┌────────┬────────┬─────────────────────┬─────────────┬─────────────────┬──────────────┐{Warna.RESET}")
        print(
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Kode  {Warna.RESET} "
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Jadwal{Warna.RESET} "
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Nama Penumpang     {Warna.RESET} "
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Kursi      {Warna.RESET} "
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Metode Bayar   {Warna.RESET} "
            f"{Warna.CYAN}│{Warna.RESET} {Warna.TEBAL}Total Bayar {Warna.RESET} {Warna.CYAN}│{Warna.RESET}"
        )
        print(f"{Warna.CYAN}├────────┼────────┼─────────────────────┼─────────────┼─────────────────┼──────────────┤{Warna.RESET}")

        total_pendapatan = 0
        if not daftar_pesanan:
            kosong_msg = self.pad_warna("Belum ada data pemesanan yang ditampilkan", 85, Warna.KUNING, "^")
            print(f"{Warna.CYAN}│{Warna.RESET} {kosong_msg} {Warna.CYAN}│{Warna.RESET}")
        else:
            for p in daftar_pesanan:
                kursi_str = ",".join(k.label for k in p._daftar_kursi)
                harga_str = f"Rp{p.total_harga:,}"
                total_pendapatan += p.total_harga

                c_kode = self.pad_warna(p.kode, 6, Warna.TEBAL + Warna.CYAN, "<")
                c_jad = self.pad_warna(p._jadwal.kode, 6, "", "<")
                c_nama = self.pad_warna(p._penumpang.nama, 19, "", "<")
                c_kursi = self.pad_warna(kursi_str, 11, Warna.HIJAU, "<")
                c_metode = self.pad_warna(p._metode_bayar, 15, "", "<")
                c_harga = self.pad_warna(harga_str, 12, Warna.KUNING, ">")

                print(
                    f"{Warna.CYAN}│{Warna.RESET} {c_kode} "
                    f"{Warna.CYAN}│{Warna.RESET} {c_jad} "
                    f"{Warna.CYAN}│{Warna.RESET} {c_nama} "
                    f"{Warna.CYAN}│{Warna.RESET} {c_kursi} "
                    f"{Warna.CYAN}│{Warna.RESET} {c_metode} "
                    f"{Warna.CYAN}│{Warna.RESET} {c_harga} {Warna.CYAN}│{Warna.RESET}"
                )

        print(f"{Warna.CYAN}└────────┴────────┴─────────────────────┴─────────────┴─────────────────┴──────────────┘{Warna.RESET}")
        print(
            f"  Total Tiket: {Warna.TEBAL}{len(daftar_pesanan)}{Warna.RESET} pesanan | "
            f"Total Pendapatan: {Warna.KUNING}Rp{total_pendapatan:,}{Warna.RESET}"
        )

    def menu_riwayat_pemesanan(self):
        filter_pesanan = None
        while True:
            self.bersihkan_layar()
            self.cetak_header("RIWAYAT PEMESANAN, PINDAH KURSI & MANIFEST PENUMPANG")
            daftar_tampil = filter_pesanan if filter_pesanan is not None else self.pemesanan_list
            self.tampilkan_tabel_pesanan(daftar_tampil)

            print("\nOpsi:")
            print("  [1] Cari Tiket (Kode Booking / No HP)     [4] Batalkan Tiket")
            print("  [2] Pindah Nomor Kursi Penumpang          [5] Reset Tampilan Semua Tiket")
            print("  [3] Manifest Penumpang per Jadwal         [0] Kembali ke Menu Utama")

            opsi = input("\nPilih opsi [0-5]: ").strip()

            if opsi == "1":
                kunci = input("Masukkan Kode Booking (P1) atau No HP: ").strip().lower()
                filter_pesanan = [
                    p
                    for p in self.pemesanan_list
                    if kunci in p.kode.lower() or kunci in p._penumpang.no_hp
                ]

            elif opsi == "2":
                if not self.pemesanan_list:
                    print(f"  {Warna.MERAH}[!] Belum ada pemesanan aktif.{Warna.RESET}")
                    self.jeda()
                    continue

                kode_psn = input("Masukkan Kode Booking yang ingin pindah kursi (cth: P1): ").strip().upper()
                target = next((p for p in self.pemesanan_list if p.kode == kode_psn), None)
                if not target:
                    print(f"  {Warna.MERAH}[!] Kode booking '{kode_psn}' tidak ditemukan.{Warna.RESET}")
                    self.jeda()
                    continue

                jadwal = target._jadwal
                kursi_lama_str = ", ".join(k.label for k in target._daftar_kursi)
                print(f"\n  Penumpang  : {target._penumpang}")
                print(f"  Kursi Lama : {kursi_lama_str} (Jumlah: {len(target._daftar_kursi)} kursi)")
                self.tampilkan_denah_kursi(jadwal)

                kursi_baru_raw = input("\nMasukkan Label Kursi Baru (pisahkan koma): ").strip().upper()
                daftar_baru = [k.strip() for k in kursi_baru_raw.split(",") if k.strip()]

                try:
                    jadwal.pindah_kursi(target, daftar_baru)
                    self.db.update_kursi_pemesanan(target.kode, target._daftar_kursi)
                    print(
                        f"  {Warna.HIJAU}[✓] Kursi {target.kode} berhasil dipindah ke "
                        f"{', '.join(daftar_baru)}!{Warna.RESET}"
                    )
                except TiketBusError as e:
                    print(f"  {Warna.MERAH}[GAGAL] {e}{Warna.RESET}")
                self.jeda()

            elif opsi == "3":
                kode_jad = input("Masukkan Kode Jadwal untuk melihat manifest (cth: J1): ").strip().upper()
                if kode_jad not in self.jadwal_map:
                    print(f"  {Warna.MERAH}[!] Kode jadwal '{kode_jad}' tidak ditemukan.{Warna.RESET}")
                    self.jeda()
                else:
                    filter_pesanan = [p for p in self.pemesanan_list if p._jadwal.kode == kode_jad]

            elif opsi == "4":
                if not self.pemesanan_list:
                    print(f"  {Warna.MERAH}[!] Belum ada pemesanan aktif.{Warna.RESET}")
                    self.jeda()
                    continue

                kode_batal = input("Masukkan Kode Booking yang dibatalkan (cth: P1): ").strip().upper()
                target = next((p for p in self.pemesanan_list if p.kode == kode_batal), None)
                if not target:
                    print(f"  {Warna.MERAH}[!] Kode booking '{kode_batal}' tidak ditemukan.{Warna.RESET}")
                else:
                    konfirmasi = input(
                        f"Yakin batalkan {target.kode} atas nama {target._penumpang.nama}? [y/n]: "
                    ).lower()
                    if konfirmasi == "y":
                        for kursi in target._daftar_kursi:
                            kursi.batalkan()
                        self.db.hapus_pemesanan(target.kode)
                        self.pemesanan_list.remove(target)
                        filter_pesanan = None
                        print(f"  {Warna.HIJAU}[✓] Pemesanan {target.kode} dibatalkan & kursi dikosongkan.{Warna.RESET}")
                self.jeda()

            elif opsi == "5":
                filter_pesanan = None

            elif opsi == "0":
                break
            else:
                print(f"  {Warna.MERAH}[!] Pilihan tidak valid.{Warna.RESET}")
                self.jeda()

    # =========================================================================
    # MENU 4: KELOLA DATA MASTER & LAPORAN PENDAPATAN
    # =========================================================================

    def menu_data_master(self):
        while True:
            self.bersihkan_layar()
            self.cetak_header("MANAJEMEN DATA MASTER & LAPORAN PENDAPATAN")
            self.cetak_kotak_menu(
                [
                    "[1] Lihat Daftar Rute & Armada Bus",
                    "[2] Tambah Rute Perjalanan Baru",
                    "[3] Tambah Armada Bus Baru (Eksekutif / Ekonomi)",
                    "[4] Tambah Jadwal Keberangkatan Baru",
                    "[5] Ubah Tarif Dasar Rute",
                    "[6] Hapus Data Master (Rute / Bus / Jadwal)",
                    "[7] Laporan Pendapatan & Okupansi per Rute",
                    "[8] Reset Database ke Data Simulasi Awal",
                    "[0] Kembali ke Menu Utama",
                ]
            )

            pilih = input("\nPilih menu [0-8]: ").strip()

            if pilih == "1":
                print(f"\n{Warna.TEBAL}--- DAFTAR RUTE ---{Warna.RESET}")
                for r_id, r in self.rute_map.items():
                    print(f"  [{r_id}] {r} | Tarif Dasar: {Warna.KUNING}Rp{r.tarif_dasar:,}{Warna.RESET}")

                print(f"\n{Warna.TEBAL}--- DAFTAR ARMADA BUS ---{Warna.RESET}")
                for b in self.bus_map.values():
                    print(f"  • {b.info_konfigurasi()}")
                self.jeda()

            elif pilih == "2":
                print(f"\n{Warna.TEBAL}--- TAMBAH RUTE BARU ---{Warna.RESET} (Ketik '0' untuk batal)")
                try:
                    asal = self.input_batal("Kota Asal        : ")
                    tujuan = self.input_batal("Kota Tujuan      : ")
                    jarak = self.input_angka_bulat("Jarak Tempuh (km): ", minimal=1)
                    tarif = self.input_angka_bulat("Tarif Dasar (Rp) : ", minimal=1000)

                    rute_baru = Rute(asal, tujuan, jarak, tarif)
                    r_id = self.db.simpan_rute(rute_baru)
                    self.rute_map[r_id] = rute_baru
                    print(f"  {Warna.HIJAU}[✓] Rute '{rute_baru}' tersimpan dengan ID {r_id}.{Warna.RESET}")
                except _BatalInput:
                    print(f"  {Warna.KUNING}[i] Input dibatalkan.{Warna.RESET}")
                except DataTidakValidError as e:
                    print(f"  {Warna.MERAH}[!] Validasi Gagal: {e}{Warna.RESET}")
                self.jeda()

            elif pilih == "3":
                print(f"\n{Warna.TEBAL}--- TAMBAH ARMADA BUS BARU ---{Warna.RESET} (Ketik '0' untuk batal)")
                print("Jenis Bus: [1] Eksekutif (2-2, Tarif 1.5x)  |  [2] Ekonomi (2-3, Tarif 1.0x)")
                try:
                    jenis = self.input_batal("Pilih jenis bus [1/2]: ")
                    plat = self.input_batal("Plat Nomor Bus (cth: DK 7003 EF): ").upper()
                    baris = self.input_angka_bulat("Jumlah Baris Kursi (1-15)     : ", minimal=1)

                    if plat in self.bus_map:
                        print(f"  {Warna.MERAH}[!] Bus dengan plat '{plat}' sudah terdaftar!{Warna.RESET}")
                        self.jeda()
                        continue

                    if jenis == "1":
                        bus_baru = BusEksekutif(plat, baris)
                    elif jenis == "2":
                        bus_baru = BusEkonomi(plat, baris)
                    else:
                        print(f"  {Warna.MERAH}[!] Pilihan jenis bus tidak valid.{Warna.RESET}")
                        self.jeda()
                        continue

                    self.db.simpan_bus(bus_baru)
                    self.bus_map[bus_baru.plat_nomor] = bus_baru
                    print(f"  {Warna.HIJAU}[✓] Armada ditambahkan: {bus_baru.info_konfigurasi()}{Warna.RESET}")
                except _BatalInput:
                    print(f"  {Warna.KUNING}[i] Input dibatalkan.{Warna.RESET}")
                except DataTidakValidError as e:
                    print(f"  {Warna.MERAH}[!] Validasi Gagal: {e}{Warna.RESET}")
                self.jeda()

            elif pilih == "4":
                print(f"\n{Warna.TEBAL}--- TAMBAH JADWAL BARU ---{Warna.RESET} (Ketik '0' untuk batal)")
                if not self.rute_map or not self.bus_map:
                    print(f"  {Warna.MERAH}[!] Pastikan data Rute dan Bus sudah tersedia.{Warna.RESET}")
                    self.jeda()
                    continue

                try:
                    for r_id, r in self.rute_map.items():
                        print(f"  ID {r_id}: {r} (Tarif dasar Rp{r.tarif_dasar:,})")
                    r_id = self.input_angka_bulat("Pilih ID Rute: ", minimal=1)
                    if r_id not in self.rute_map:
                        print(f"  {Warna.MERAH}[!] ID Rute tidak ditemukan.{Warna.RESET}")
                        self.jeda()
                        continue

                    print("\nArmada Tersedia:")
                    for b in self.bus_map.values():
                        print(f"  • {b.plat_nomor} -> {b.info_konfigurasi()}")
                    plat = self.input_batal("Masukkan Plat Nomor Bus: ").upper()
                    if plat not in self.bus_map:
                        print(f"  {Warna.MERAH}[!] Plat nomor bus tidak ditemukan.{Warna.RESET}")
                        self.jeda()
                        continue

                    kode = self.input_batal("Kode Jadwal Baru (cth: J6): ").upper()
                    if not kode or kode in self.jadwal_map:
                        print(f"  {Warna.MERAH}[!] Kode jadwal kosong atau sudah digunakan.{Warna.RESET}")
                        self.jeda()
                        continue

                    tanggal = self.input_batal("Tanggal (DD-MM-YYYY)      : ")
                    jam = self.input_batal("Jam Berangkat (HH:MM)     : ")

                    jadwal_baru = Jadwal(kode, self.rute_map[r_id], self.bus_map[plat], tanggal, jam)
                    self.db.simpan_jadwal(jadwal_baru, r_id)
                    self.jadwal_map[kode] = jadwal_baru
                    print(f"  {Warna.HIJAU}[✓] Jadwal baru berhasil dibuat: {jadwal_baru}{Warna.RESET}")
                except _BatalInput:
                    print(f"  {Warna.KUNING}[i] Input dibatalkan.{Warna.RESET}")
                except DataTidakValidError as e:
                    print(f"  {Warna.MERAH}[!] Validasi Gagal: {e}{Warna.RESET}")
                self.jeda()

            elif pilih == "5":
                print(f"\n{Warna.TEBAL}--- UBAH TARIF DASAR RUTE ---{Warna.RESET}")
                for r_id, r in self.rute_map.items():
                    print(f"  [{r_id}] {r} -> Saat ini: Rp{r.tarif_dasar:,}")
                try:
                    r_id = self.input_angka_bulat("Masukkan ID Rute (0 batal): ", minimal=1)
                    if r_id not in self.rute_map:
                        print(f"  {Warna.MERAH}[!] ID Rute tidak ditemukan.{Warna.RESET}")
                    else:
                        tarif_baru = self.input_angka_bulat("Masukkan Tarif Dasar Baru (Rp): ", minimal=1000)
                        self.rute_map[r_id].tarif_dasar = tarif_baru
                        self.db.ubah_tarif_rute(r_id, tarif_baru)
                        print(f"  {Warna.HIJAU}[✓] Tarif dasar berhasil diperbarui!{Warna.RESET}")
                except _BatalInput:
                    print(f"  {Warna.KUNING}[i] Dibatalkan.{Warna.RESET}")
                except DataTidakValidError as e:
                    print(f"  {Warna.MERAH}[!] {e}{Warna.RESET}")
                self.jeda()

            elif pilih == "6":
                print(f"\n{Warna.TEBAL}--- HAPUS DATA MASTER ---{Warna.RESET}")
                print("  [1] Hapus Jadwal   [2] Hapus Armada Bus   [3] Hapus Rute   [0] Batal")
                sub = input("Pilih jenis data: ").strip()

                if sub == "1":
                    kode = input("Masukkan Kode Jadwal yang dihapus: ").strip().upper()
                    if kode not in self.jadwal_map:
                        print(f"  {Warna.MERAH}[!] Jadwal tidak ditemukan.{Warna.RESET}")
                    elif any(p._jadwal.kode == kode for p in self.pemesanan_list):
                        print(f"  {Warna.MERAH}[!] Jadwal memiliki tiket aktif. Batalkan tiket dulu!{Warna.RESET}")
                    else:
                        self.db.hapus_jadwal(kode)
                        del self.jadwal_map[kode]
                        print(f"  {Warna.HIJAU}[✓] Jadwal {kode} berhasil dihapus.{Warna.RESET}")

                elif sub == "2":
                    plat = input("Masukkan Plat Nomor Bus yang dihapus: ").strip().upper()
                    if plat not in self.bus_map:
                        print(f"  {Warna.MERAH}[!] Bus tidak ditemukan.{Warna.RESET}")
                    elif any(j._bus.plat_nomor == plat for j in self.jadwal_map.values()):
                        print(f"  {Warna.MERAH}[!] Bus masih dipakai pada jadwal aktif!{Warna.RESET}")
                    else:
                        self.db.hapus_bus(plat)
                        del self.bus_map[plat]
                        print(f"  {Warna.HIJAU}[✓] Bus {plat} berhasil dihapus.{Warna.RESET}")

                elif sub == "3":
                    try:
                        r_id = self.input_angka_bulat("Masukkan ID Rute yang dihapus: ", minimal=1)
                        if r_id not in self.rute_map:
                            print(f"  {Warna.MERAH}[!] ID Rute tidak ditemukan.{Warna.RESET}")
                        elif any(j._rute is self.rute_map[r_id] for j in self.jadwal_map.values()):
                            print(f"  {Warna.MERAH}[!] Rute masih dipakai pada jadwal aktif!{Warna.RESET}")
                        else:
                            self.db.hapus_rute(r_id)
                            del self.rute_map[r_id]
                            print(f"  {Warna.HIJAU}[✓] Rute ID {r_id} berhasil dihapus.{Warna.RESET}")
                    except _BatalInput:
                        pass
                self.jeda()

            elif pilih == "7":
                print(f"\n{Warna.TEBAL}--- LAPORAN PENDAPATAN & OKUPANSI PER RUTE ---{Warna.RESET}")
                rekap = {}
                for r in self.rute_map.values():
                    kunci = f"{r.asal} - {r.tujuan}"
                    rekap[kunci] = {"tiket": 0, "pendapatan": 0}

                for p in self.pemesanan_list:
                    kunci = f"{p._jadwal._rute.asal} - {p._jadwal._rute.tujuan}"
                    if kunci not in rekap:
                        rekap[kunci] = {"tiket": 0, "pendapatan": 0}
                    rekap[kunci]["tiket"] += len(p._daftar_kursi)
                    rekap[kunci]["pendapatan"] += p.total_harga

                for rute_nama, info in rekap.items():
                    print(
                        f"  • {rute_nama:<24} : {info['tiket']:>2} kursi terjual | "
                        f"Pendapatan: {Warna.KUNING}Rp{info['pendapatan']:,}{Warna.RESET}"
                    )
                self.jeda()

            elif pilih == "8":
                konfirmasi = input(
                    f"\n{Warna.KUNING}Reset seluruh data ke 5 rute & 4 transaksi demo awal? [y/n]: {Warna.RESET}"
                ).strip().lower()
                if konfirmasi == "y":
                    self.db.reset_data_demo()
                    self.muat_ulang_state()
                    print(f"  {Warna.HIJAU}[✓] Database berhasil di-reset ke data simulasi awal!{Warna.RESET}")
                self.jeda()

            elif pilih == "0":
                break
            else:
                print(f"  {Warna.MERAH}[!] Pilihan tidak valid.{Warna.RESET}")
                self.jeda()

    # =========================================================================
    # LOOP UTAMA APLIKASI (DENGAN DASHBOARD STATISTIK & JADWAL LENGKAP)
    # =========================================================================

    def jalankan(self):
        while True:
            self.bersihkan_layar()
            waktu_skrg = datetime.now().strftime("%d-%m-%Y | %H:%M")
            self.cetak_header(f"MENU UTAMA SISTEM TIKET BUS  •  {waktu_skrg}")

            total_omzet = sum(p.total_harga for p in self.pemesanan_list)
            total_kapasitas = sum(j._bus.kapasitas for j in self.jadwal_map.values())
            total_kosong = sum(len(j.kursi_kosong()) for j in self.jadwal_map.values())
            total_terjual = total_kapasitas - total_kosong
            bar_global = self.buat_progress_bar(total_kosong, max(1, total_kapasitas), panjang=10)

            dalam = self.lebar - 2
            garis = "─" * dalam
            baris_stat_1 = (
                f"  Rute: {len(self.rute_map)}  |  Armada: {len(self.bus_map)} Bus  |  "
                f"Jadwal: {len(self.jadwal_map)}  |  Pelanggan: {len(self.penumpang_map)} Orang"
            )
            baris_stat_2 = (
                f"  Okupansi Kursi: {bar_global} ({total_terjual} Terjual)  |  "
                f"Omzet: Rp{total_omzet:,}"
            )

            print(f"{Warna.CYAN}┌{garis}┐{Warna.RESET}")
            print(f"{Warna.CYAN}│{Warna.RESET}{self.pad_warna(baris_stat_1, dalam, Warna.PUTIH)}{Warna.CYAN}│{Warna.RESET}")
            print(f"{Warna.CYAN}│{Warna.RESET}{self.pad_warna(baris_stat_2, dalam, Warna.HIJAU)}{Warna.CYAN}│{Warna.RESET}")
            print(f"{Warna.CYAN}└{garis}┘{Warna.RESET}")

            print(f"\n  {Warna.TEBAL}{Warna.KUNING}▸ DAFTAR JADWAL KEBERANGKATAN AKTIF{Warna.RESET}")
            self.tampilkan_daftar_jadwal()

            print(f"\n  {Warna.TEBAL}{Warna.CYAN}▸ NAVIGASI MENU UTAMA{Warna.RESET}")
            self.cetak_kotak_menu(
                [
                    "[1] Pesan Tiket Bus (Transaksi Baru + Diskon Member + E-Tiket .txt)",
                    "[2] Lihat Semua Jadwal, Filter Kota/Tanggal & Denah Kursi",
                    "[3] Riwayat Pemesanan, Cari Tiket, Pindah Kursi & Manifest",
                    "[4] Kelola Data Master (Rute, Armada, Jadwal) & Laporan Omzet",
                    "[0] Keluar Aplikasi",
                ]
            )

            pilihan = input(f"\n{Warna.TEBAL}Pilih menu [0-4]: {Warna.RESET}").strip()

            if pilihan == "1":
                self.menu_pesan_tiket()
            elif pilihan == "2":
                self.menu_lihat_jadwal()
            elif pilihan == "3":
                self.menu_riwayat_pemesanan()
            elif pilihan == "4":
                self.menu_data_master()
            elif pilihan == "0":
                self.bersihkan_layar()
                print(f"{Warna.HIJAU}Terima kasih! Seluruh data tersimpan aman di 'tiket_bus.db'.{Warna.RESET}")
                break
            else:
                print(f"  {Warna.MERAH}[!] Pilihan tidak valid. Silakan masukkan angka 0 - 4.{Warna.RESET}")
                self.jeda()


if __name__ == "__main__":
    folder_ini = os.path.dirname(os.path.abspath(__file__))
    db = DatabaseTiketBus(os.path.join(folder_ini, "tiket_bus.db"))
    app = AplikasiTiketBusTUI(db)
    app.jalankan()