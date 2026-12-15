import os
from database import DatabaseTiketBus
from tui import AplikasiTiketBusTUI


def main():
    folder_proyek = os.path.dirname(os.path.abspath(__file__))
    path_db = os.path.join(folder_proyek, "tiket_bus.db")

    db = DatabaseTiketBus(path_db)
    app = AplikasiTiketBusTUI(db)
    app.jalankan()


if __name__ == "__main__":
    main()
