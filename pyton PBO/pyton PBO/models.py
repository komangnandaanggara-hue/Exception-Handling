from abc import ABC, abstractmethod
from exceptions import (
    DataTidakValidError,
    KursiTidakDitemukanError,
    KursiSudahDipesanError,
    PemesananTidakValidError,
)


class FasilitasMixin:
    """Mixin: menambah kemampuan menampilkan fasilitas bus."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._fasilitas = []

    def daftar_fasilitas(self):
        return ", ".join(self._fasilitas)


# =============================================================================
# ABSTRAKSI & POLIMORFISME METODE PEMBAYARAN
# =============================================================================
class Pembayaran(ABC):
    """Abstract Base Class untuk berbagai metode pembayaran tiket."""

    def __init__(self, metode: str):
        self.__metode = metode

    @property
    def metode(self) -> str:
        return self.__metode

    @abstractmethod
    def hitung_biaya_admin(self, subtotal: int) -> int:
        """Menghitung biaya administrasi sesuai metode pembayaran."""

    def total_akhir(self, subtotal: int) -> int:
        return subtotal + self.hitung_biaya_admin(subtotal)


class PembayaranTunai(Pembayaran):
    def __init__(self):
        super().__init__("Tunai (Loket)")

    def hitung_biaya_admin(self, subtotal: int) -> int:
        return 0


class TransferBank(Pembayaran):
    def __init__(self):
        super().__init__("Transfer Bank")

    def hitung_biaya_admin(self, subtotal: int) -> int:
        return 2500


class PembayaranQRIS(Pembayaran):
    def __init__(self):
        super().__init__("QRIS Instant")

    def hitung_biaya_admin(self, subtotal: int) -> int:
        return int(subtotal * 0.007)


# =============================================================================
# HIERARKI ARMADA BUS (INHERITANCE & POLYMORPHISM)
# =============================================================================
class Bus:
    jumlah_bus = 0

    def __init__(self, plat_nomor, baris, kursi_kiri, kursi_kanan):
        if not plat_nomor or not plat_nomor.strip():
            raise DataTidakValidError("Plat nomor bus tidak boleh kosong")
        if baris <= 0 or kursi_kiri <= 0 or kursi_kanan <= 0:
            raise DataTidakValidError("Jumlah baris dan konfigurasi kursi harus lebih dari 0")
        if (kursi_kiri + kursi_kanan) > 8:
            raise DataTidakValidError("Total kursi per baris maksimal 8 (A-H)")

        self.__plat_nomor = plat_nomor.strip().upper()
        self._baris = baris
        self._kursi_kiri = kursi_kiri
        self._kursi_kanan = kursi_kanan
        Bus.jumlah_bus += 1

    @property
    def plat_nomor(self):
        return self.__plat_nomor

    @property
    def kapasitas(self):
        return self._baris * (self._kursi_kiri + self._kursi_kanan)

    def daftar_label_kursi(self):
        huruf = "ABCDEFGH"[: self._kursi_kiri + self._kursi_kanan]
        return [f"{b}{h}" for b in range(1, self._baris + 1) for h in huruf]

    def hitung_tarif(self, tarif_dasar):
        return tarif_dasar

    def info_konfigurasi(self):
        return f"Bus {self.__plat_nomor}, {self.kapasitas} kursi"


class BusEksekutif(FasilitasMixin, Bus):
    def __init__(self, plat_nomor, baris):
        super().__init__(plat_nomor, baris, 2, 2)
        self._fasilitas = ["AC", "Reclining seat", "Toilet"]

    def hitung_tarif(self, tarif_dasar):
        return int(tarif_dasar * 1.5)

    def info_konfigurasi(self):
        return (
            f"Eksekutif 2-2 | {super().info_konfigurasi()} | "
            f"{self.daftar_fasilitas()}"
        )


class BusEkonomi(Bus):
    def __init__(self, plat_nomor, baris):
        super().__init__(plat_nomor, baris, 2, 3)

    def hitung_tarif(self, tarif_dasar):
        return super().hitung_tarif(tarif_dasar)

    def info_konfigurasi(self):
        return f"Ekonomi 2-3 | {super().info_konfigurasi()}"


# =============================================================================
# MODEL KURSI, RUTE, PENUMPANG, PEMESANAN, DAN JADWAL
# =============================================================================
class Kursi:
    def __init__(self, label):
        self.__label = label
        self.__dipesan = False

    @property
    def label(self):
        return self.__label

    @property
    def dipesan(self):
        return self.__dipesan

    def pesan(self):
        if self.__dipesan:
            raise KursiSudahDipesanError(f"Kursi {self.__label} sudah dipesan")
        self.__dipesan = True

    def batalkan(self):
        self.__dipesan = False

    def __str__(self):
        return f"{self.__label}({'X' if self.__dipesan else '-'})"


class Rute:
    def __init__(self, asal, tujuan, jarak_km, tarif_dasar):
        if not asal or not asal.strip() or not tujuan or not tujuan.strip():
            raise DataTidakValidError("Kota asal dan tujuan tidak boleh kosong")
        if asal.strip().lower() == tujuan.strip().lower():
            raise DataTidakValidError("Kota asal dan tujuan tidak boleh sama")
        if jarak_km <= 0:
            raise DataTidakValidError("Jarak tempuh harus lebih dari 0 km")

        self.asal = asal.strip().title()
        self.tujuan = tujuan.strip().title()
        self.jarak_km = jarak_km
        self.tarif_dasar = tarif_dasar

    @property
    def tarif_dasar(self):
        return self.__tarif_dasar

    @tarif_dasar.setter
    def tarif_dasar(self, nilai):
        if nilai <= 0:
            raise DataTidakValidError("Tarif dasar harus lebih dari 0")
        self.__tarif_dasar = nilai

    def __str__(self):
        return f"{self.asal} - {self.tujuan} ({self.jarak_km} km)"


class Penumpang:
    def __init__(self, nama, no_hp):
        if not nama or not nama.strip():
            raise DataTidakValidError("Nama penumpang tidak boleh kosong")
        self._nama = nama.strip().title()
        self.no_hp = no_hp

    @property
    def nama(self):
        return self._nama

    @property
    def no_hp(self):
        return self.__no_hp

    @no_hp.setter
    def no_hp(self, nilai):
        if not Penumpang.validasi_no_hp(nilai):
            raise DataTidakValidError(
                f"Nomor HP '{nilai}' tidak valid (harus 10-13 digit angka)"
            )
        self.__no_hp = nilai

    @staticmethod
    def validasi_no_hp(nilai):
        return isinstance(nilai, str) and nilai.isdigit() and 10 <= len(nilai) <= 13

    @classmethod
    def dari_teks(cls, teks):
        if ";" not in teks:
            raise DataTidakValidError(
                "Format teks penumpang salah (gunakan format 'Nama; NoHP')"
            )
        bagian = teks.split(";")
        if len(bagian) != 2:
            raise DataTidakValidError("Format teks harus tepat berisi Nama dan NoHP")
        return cls(bagian[0].strip(), bagian[1].strip())

    def __str__(self):
        return f"{self._nama} ({self.__no_hp})"

    def __repr__(self):
        return f"Penumpang('{self._nama}', '{self.__no_hp}')"

    def __eq__(self, other):
        return isinstance(other, Penumpang) and self.__no_hp == other.no_hp

    def __hash__(self):
        return hash(self.__no_hp)


class Pemesanan:
    jumlah_pemesanan = 0

    def __init__(
        self,
        penumpang,
        jadwal,
        daftar_kursi,
        diskon: int = 0,
        metode_bayar: str = "Tunai (Loket)",
        biaya_admin: int = 0,
    ):
        Pemesanan.jumlah_pemesanan += 1
        self.__kode = f"P{Pemesanan.jumlah_pemesanan}"
        self._penumpang = penumpang
        self._jadwal = jadwal
        self._daftar_kursi = daftar_kursi
        self._subtotal = jadwal.harga_per_kursi * len(daftar_kursi)
        self._diskon = diskon
        self._metode_bayar = metode_bayar
        self._biaya_admin = biaya_admin
        self.__total = max(0, self._subtotal - diskon + biaya_admin)

    @property
    def kode(self):
        return self.__kode

    @property
    def total_harga(self):
        return self.__total

    def __str__(self):
        label = ", ".join(k.label for k in self._daftar_kursi)
        return (
            f"{self.__kode} | {self._penumpang.nama} | "
            f"Kursi {label} | Rp{self.__total:,}"
        )


class Jadwal:
    def __init__(self, kode, rute, bus, tanggal, jam):
        if not kode or not kode.strip():
            raise DataTidakValidError("Kode jadwal tidak boleh kosong")
        self.__kode = kode.strip().upper()
        self._rute = rute
        self._bus = bus
        self._tanggal = tanggal
        self._jam = jam
        self.__daftar_kursi = [Kursi(l) for l in bus.daftar_label_kursi()]

    @property
    def kode(self):
        return self.__kode

    @property
    def harga_per_kursi(self):
        return self._bus.hitung_tarif(self._rute.tarif_dasar)

    def kursi_kosong(self):
        return [k.label for k in self.__daftar_kursi if not k.dipesan]

    def __cari_kursi(self, label):
        for k in self.__daftar_kursi:
            if k.label == label:
                return k
        return None

    def pesan(self, penumpang, daftar_label, diskon: int = 0, pembayaran: Pembayaran = None):
        if not daftar_label:
            raise PemesananTidakValidError("Daftar kursi yang dipesan tidak boleh kosong")
        if len(set(daftar_label)) != len(daftar_label):
            raise PemesananTidakValidError("Nomor kursi dalam satu pesanan tidak boleh duplikat")

        dipilih = []
        for label in daftar_label:
            kursi = self.__cari_kursi(label)
            if kursi is None:
                raise KursiTidakDitemukanError(
                    f"Kursi '{label}' tidak ditemukan pada {self._bus.info_konfigurasi()}"
                )
            if kursi.dipesan:
                raise KursiSudahDipesanError(f"Kursi '{label}' sudah dipesan")
            dipilih.append(kursi)

        subtotal = self.harga_per_kursi * len(dipilih)
        setelah_diskon = max(0, subtotal - diskon)

        if pembayaran is not None:
            metode_bayar = pembayaran.metode
            biaya_admin = pembayaran.hitung_biaya_admin(setelah_diskon)
        else:
            metode_bayar = "Tunai (Loket)"
            biaya_admin = 0

        for kursi in dipilih:
            kursi.pesan()

        return Pemesanan(
            penumpang,
            self,
            dipilih,
            diskon=diskon,
            metode_bayar=metode_bayar,
            biaya_admin=biaya_admin,
        )

    def pindah_kursi(self, pesanan: Pemesanan, daftar_label_baru: list):
        """Memindahkan kursi pesanan pada jadwal yang sama secara atomik."""
        if not daftar_label_baru:
            raise PemesananTidakValidError("Daftar kursi baru tidak boleh kosong")
        if len(set(daftar_label_baru)) != len(daftar_label_baru):
            raise PemesananTidakValidError("Nomor kursi baru tidak boleh duplikat")
        if len(daftar_label_baru) != len(pesanan._daftar_kursi):
            raise PemesananTidakValidError(
                f"Jumlah kursi baru harus sama dengan jumlah tiket awal ({len(pesanan._daftar_kursi)} kursi)"
            )

        kursi_lama_set = set(pesanan._daftar_kursi)
        dipilih_baru = []

        for label in daftar_label_baru:
            kursi = self.__cari_kursi(label)
            if kursi is None:
                raise KursiTidakDitemukanError(f"Kursi '{label}' tidak ditemukan pada bus ini")
            if kursi.dipesan and kursi not in kursi_lama_set:
                raise KursiSudahDipesanError(f"Kursi '{label}' sudah dipesan penumpang lain")
            dipilih_baru.append(kursi)

        for kursi_lama in pesanan._daftar_kursi:
            kursi_lama.batalkan()
        for kursi_baru in dipilih_baru:
            kursi_baru.pesan()

        pesanan._daftar_kursi = dipilih_baru

    def __str__(self):
        return (
            f"{self.__kode} | {self._rute} | {self._tanggal} {self._jam} | "
            f"Rp{self.harga_per_kursi:,}/kursi"
        )

