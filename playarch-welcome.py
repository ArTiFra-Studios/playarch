# ==============================================================================
# TITOLO:        PlayArch Setup Assistant & Software Manager — "Tux Edition"
# DESCRIZIONE:   App grafica PyQt6 con logica a flag singola per selezione.
#                L'utente seleziona l'app e sceglie se installare o disinstallare.
# DIPENDENZE:    python-pyqt6, pacman, polkit (pkexec)
# VERSIONE:      5.1 (Custom Package List & Updated Credits)
# ------------------------------------------------------------------------------
# CREDITI MASCOTTE:
#   Il personaggio Tux (pinguino mascotte di Linux) è stato originariamente
#   creato da Larry Ewing (lewing@isc.tamu.edu) con GIMP.
#   La versione "gaming" usata in PlayArch è una reinterpretazione grafica
#   originale basata sul personaggio di Larry Ewing.
#   Credito richiesto: "Tux created by Larry Ewing with GIMP"
# ==============================================================================

import sys
import os
import subprocess
import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QCheckBox, QPushButton, QScrollArea, QFrame,
    QMessageBox, QProgressDialog, QDialog, QTextEdit
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QFont, QIcon, QColor, QPalette

# --- COSTANTI -----------------------------------------------------------------
SCRIPT_NAME    = "PlayArch Setup Assistant"
TUX_ICON_PATH  = "/usr/share/playarch/playarch-tux.png"
APP_ICON_PATH  = "/usr/share/playarch/playarch-tux.png"
LOG_FILE       = os.path.expanduser("~/playarch-install.log")
# Aggiornato con ArTiFra Studios come richiesto
TUX_CREDITS    = "Tux Mascot © Larry Ewing • Created with GIMP • Gaming version by ArTiFra Studios"

# --- PACCHETTI MODIFICATI -----------------------------------------------------
CATEGORIE = [
    {
        "nome": "💼  PRODUTTIVITÀ",
        "pacchetti": [
            {"label": "Suite Office — OnlyOffice / LibreOffice", "pkg": "libreoffice-fresh"},
            {"label": "Client Email — Thunderbird",               "pkg": "thunderbird"},
        ]
    },
    {
        "nome": "💻  CODING",
        "pacchetti": [
            {"label": "Visual Studio Code — editor grafico",  "pkg": "code"},
            {"label": "Vim — editor nel terminale",           "pkg": "vim"},
        ]
    },
    {
        "nome": "🎨  CREATIVITÀ & STREAMING",
        "pacchetti": [
            {"label": "OBS Studio — registrazione e live streaming", "pkg": "obs-studio"},
            {"label": "Audacity — editor audio",                     "pkg": "audacity"},
            {"label": "Spotify — musica in streaming",               "pkg": "spotify"},
            {"label": "GIMP — editor di immagini professionale",     "pkg": "gimp"},
        ]
    },
    {
        "nome": "🕹️  EMULAZIONE & STRUMENTI RETRO",
        "pacchetti": [
            {"label": "RetroArch — emulatore multi-console", "pkg": "retroarch"},
        ]
    },
]

# --- STILE GAMING CYBERPUNK ---------------------------------------------------
STILE = """
QMainWindow, QDialog {
    background-color: #0d0d1a;
}
QWidget#centrale {
    background-color: #0d0d1a;
}
QLabel#titolo {
    color: #00ff9d;
    font-size: 22px;
    font-weight: bold;
    font-family: 'Monospace';
}
QLabel#sottotitolo {
    color: #cccccc;
    font-size: 13px;
    font-family: 'Monospace';
}
QLabel#categoria {
    color: #00ff9d;
    font-size: 12px;
    font-weight: bold;
    font-family: 'Monospace';
    padding-top: 14px;
    padding-bottom: 2px;
}
QCheckBox {
    color: #e0e0e0;
    font-size: 13px;
    font-family: 'Monospace';
    spacing: 8px;
    padding: 4px 0px;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border: 2px solid #00ff9d;
    border-radius: 4px;
    background-color: #1a1a2e;
}
QCheckBox::indicator:checked {
    background-color: #00ff9d;
    border: 2px solid #00ff9d;
}
QCheckBox:hover {
    color: #00ff9d;
}
QPushButton#installa {
    background-color: #00ff9d;
    color: #0d0d1a;
    font-size: 13px;
    font-weight: bold;
    font-family: 'Monospace';
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
}
QPushButton#installa:hover {
    background-color: #00e68a;
}
QPushButton#disinstalla {
    background-color: #ff4a4a;
    color: #ffffff;
    font-size: 13px;
    font-weight: bold;
    font-family: 'Monospace';
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
}
QPushButton#disinstalla:hover {
    background-color: #ff2b2b;
}
QPushButton#annulla {
    background-color: transparent;
    color: #666666;
    font-size: 13px;
    font-family: 'Monospace';
    border: 1px solid #333355;
    border-radius: 8px;
    padding: 10px 15px;
}
QPushButton#annulla:hover {
    color: #aaaaaa;
    border-color: #555577;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QScrollBar:vertical {
    background: #1a1a2e;
    width: 6px;
    border-radius: 3px;
}
QScrollBar::handle:vertical {
    background: #00ff9d;
    border-radius: 3px;
}
QFrame#separatore {
    color: #1e1e3a;
    background-color: #1e1e3a;
    max-height: 1px;
}
QLabel#crediti {
    color: #444466;
    font-size: 10px;
    font-family: 'Monospace';
}
"""

def pacchetto_installato(pkg_name):
    try:
        res = subprocess.run(["pacman", "-Qq", pkg_name], capture_output=True, text=True)
        return res.returncode == 0
    except Exception:
        return False

class PacmanWorkerThread(QThread):
    terminato = pyqtSignal(int, str)

    def __init__(self, pacchetti, operazione):
        super().__init__()
        self.pacchetti = pacchetti
        self.operazione = operazione

    def run(self):
        log(f"Richiesta azione ({self.operazione}): {' '.join(self.pacchetti)}")
        pkgs = ' '.join(self.pacchetti)

        ha_aur_helper = subprocess.run(["which", "yay"], capture_output=True).returncode == 0 or \
                        subprocess.run(["which", "paru"], capture_output=True).returncode == 0

        if self.operazione == "installa":
            if ha_aur_helper:
                helper = "yay" if subprocess.run(["which", "yay"], capture_output=True).returncode == 0 else "paru"
                cmd_finale = f"{helper} -S --noconfirm --needed {pkgs} >> {LOG_FILE} 2>&1"
                eseguibile_cmd = ["bash", "-c", cmd_finale]
            else:
                cmd_finale = f"pacman -Sy --noconfirm && pacman -S --noconfirm --needed {pkgs} >> {LOG_FILE} 2>&1"
                eseguibile_cmd = ["pkexec", "bash", "-c", cmd_finale]
        else:
            cmd_finale = f"pacman -Rns --noconfirm {pkgs} >> {LOG_FILE} 2>&1"
            eseguibile_cmd = ["pkexec", "bash", "-c", cmd_finale]

        try:
            result = subprocess.run(eseguibile_cmd, capture_output=True, text=True)
            self.terminato.emit(result.returncode, result.stdout + result.stderr)
        except Exception as e:
            self.terminato.emit(1, str(e))

def log(messaggio):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    riga = f"[{timestamp}] {messaggio}\n"
    try:
        with open(LOG_FILE, "a") as f:
            f.write(riga)
    except Exception:
        pass

def mostra_log():
    dlg = QDialog()
    dlg.setWindowTitle("Log di Configurazione")
    dlg.setMinimumSize(700, 400)
    dlg.setStyleSheet("background-color: #0d0d1a; color: #00ff9d; font-family: Monospace;")
    layout = QVBoxLayout(dlg)
    txt = QTextEdit()
    txt.setReadOnly(True)
    txt.setStyleSheet("background-color: #0a0a14; color: #00ff9d; border: none;")
    try:
        with open(LOG_FILE, "r") as f:
            txt.setPlainText(f.read())
    except Exception:
        txt.setPlainText("Log non disponibile.")
    layout.addWidget(txt)
    btn = QPushButton("Chiudi")
    btn.setStyleSheet("color: #00ff9d; background: #1a1a2e; border: 1px solid #00ff9d; padding: 6px 20px; border-radius: 4px;")
    btn.clicked.connect(dlg.accept)
    layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignRight)
    dlg.exec()

class PlayArchWelcome(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(SCRIPT_NAME)
        self.setMinimumWidth(750)
        self.setMinimumHeight(550)
        self.setStyleSheet(STILE)

        if os.path.exists(APP_ICON_PATH):
            self.setWindowIcon(QIcon(APP_ICON_PATH))

        centrale = QWidget()
        centrale.setObjectName("centrale")
        self.setCentralWidget(centrale)
        layout_principale = QVBoxLayout(centrale)
        layout_principale.setContentsMargins(30, 25, 30, 15)
        layout_principale.setSpacing(0)

        # --- HEADER ---
        header = QHBoxLayout()
        header.setSpacing(20)

        tux_label = QLabel()
        if os.path.exists(TUX_ICON_PATH):
            pixmap = QPixmap(TUX_ICON_PATH).scaled(90, 90, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            tux_label.setPixmap(pixmap)
        else:
            tux_label.setText("🐧")
            tux_label.setFont(QFont("Monospace", 48))
        tux_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(tux_label)

        testo_layout = QVBoxLayout()
        titolo = QLabel("Ehi, gamer! Sono il Tux di PlayArch! 🐧🎮")
        titolo.setObjectName("titolo")
        sottotitolo = QLabel(
            "Metti la spunta sulle app che vuoi gestire.\n"
            "Poi clicca su INSTALLA per aggiungere le app o le estensioni rimosse, "
            "oppure su DISINSTALLA per rimuovere quelle che hai già!"
        )
        sottotitolo.setObjectName("sottotitolo")
        sottotitolo.setWordWrap(True)
        testo_layout.addWidget(titolo)
        testo_layout.addSpacing(6)
        testo_layout.addWidget(sottotitolo)
        header.addLayout(testo_layout, stretch=1)
        layout_principale.addLayout(header)
        layout_principale.addSpacing(20)

        sep = QFrame()
        sep.setObjectName("separatore")
        sep.setFrameShape(QFrame.Shape.HLine)
        layout_principale.addWidget(sep)
        layout_principale.addSpacing(10)

        # --- SCROLL AREA ---
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll_widget.setStyleSheet("background-color: transparent;")
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setSpacing(2)
        scroll_layout.setContentsMargins(0, 0, 10, 0)

        self.checkboxes = {}
        self.stato_iniziale = {}
        self.labels_originali = {}

        for categoria in CATEGORIE:
            lbl = QLabel(categoria["nome"])
            lbl.setObjectName("categoria")
            scroll_layout.addWidget(lbl)

            sep2 = QFrame()
            sep2.setObjectName("separatore")
            sep2.setFrameShape(QFrame.Shape.HLine)
            scroll_layout.addWidget(sep2)
            scroll_layout.addSpacing(4)

            for item in categoria["pacchetti"]:
                pkg = item["pkg"]
                self.labels_originali[pkg] = item["label"]
                self.stato_iniziale[pkg] = False

                cb = QCheckBox()
                self.checkboxes[pkg] = cb
                scroll_layout.addWidget(cb)

            scroll_layout.addSpacing(8)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        layout_principale.addWidget(scroll, stretch=1)
        layout_principale.addSpacing(15)

        # --- BOTTONI AZIONE ---
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        btn_annulla = QPushButton("Esci")
        btn_annulla.setObjectName("annulla")
        btn_annulla.clicked.connect(self.close)
        btn_layout.addWidget(btn_annulla)

        btn_layout.addStretch()

        self.btn_disinstalla = QPushButton("🗑️  Dai Tux, Disinstalla!")
        self.btn_disinstalla.setObjectName("disinstalla")
        self.btn_disinstalla.clicked.connect(lambda: self.avvia_operazione("disinstalla"))
        btn_layout.addWidget(self.btn_disinstalla)

        self.btn_installa = QPushButton("🚀  Dai Tux, Installa!")
        self.btn_installa.setObjectName("installa")
        self.btn_installa.clicked.connect(lambda: self.avvia_operazione("installa"))
        btn_layout.addWidget(self.btn_installa)

        layout_principale.addLayout(btn_layout)

        # --- FOOTER COPYRIGHT (FISSO) ---
        layout_principale.addSpacing(12)

        sep_footer = QFrame()
        sep_footer.setObjectName("separatore")
        sep_footer.setFrameShape(QFrame.Shape.HLine)
        layout_principale.addWidget(sep_footer)
        layout_principale.addSpacing(6)

        crediti = QLabel(TUX_CREDITS)
        crediti.setObjectName("crediti")
        crediti.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_principale.addWidget(crediti)

        self.sincronizza_stato_pacchetti_reale()
        log("Avvio PlayArch Setup Assistant v5.1")

    def sincronizza_stato_pacchetti_reale(self):
        for pkg, cb in self.checkboxes.items():
            installato = pacchetto_installato(pkg)
            self.stato_iniziale[pkg] = installato

            testo_base = self.labels_originali[pkg]
            if installato:
                cb.setText(f"{testo_base}    [INSTALLATO] 🟢")
            else:
                cb.setText(testo_base)

            cb.setChecked(False)

    def avvia_operazione(self, tipo_azione):
        da_elaborare = []
        irrilevanti_gia_fatti = []

        for pkg, cb in self.checkboxes.items():
            if cb.isChecked():
                era_installato = self.stato_iniziale.get(pkg, False)

                if tipo_azione == "installa":
                    if not era_installato:
                        da_elaborare.append(pkg)
                    else:
                        irrilevanti_gia_fatti.append(pkg)
                elif tipo_azione == "disinstalla":
                    if era_installato:
                        da_elaborare.append(pkg)
                    else:
                        irrilevanti_gia_fatti.append(pkg)

        if not da_elaborare:
            msg = QMessageBox(self)
            msg.setWindowTitle("Tux Dice: Controllo Selezione")
            msg.setIconPixmap(self._tux_pixmap(64))

            if irrilevanti_gia_fatti:
                if tipo_azione == "installa":
                    msg.setText("Hai chiesto di installare delle app che hanno già il contrassegno [INSTALLATO] 🟢!")
                else:
                    msg.setText("Hai chiesto di rimuovere delle app che non sono ancora presenti sul tuo sistema!")
            else:
                msg.setText("Non hai messo la spunta su nessuna applicazione da elaborare. Seleziona almeno un'app!")

            msg.setStyleSheet("background-color: #0d0d1a; color: #e0e0e0; font-family: Monospace;")
            msg.exec()
            return

        titolo_finestra = "Conferma Installazione" if tipo_azione == "installa" else "Conferma Rimozione"
        corpo_testo = f"Tux sta per eseguire l'operazione di {tipo_azione.upper()} per:\n\n"
        corpo_testo += "\n".join(f"    • {p}" for p in da_elaborare)
        corpo_testo += "\n\nVerrà richiesta l'autorizzazione di sistema."

        conferma = QMessageBox(self)
        conferma.setWindowTitle(titolo_finestra)
        conferma.setIconPixmap(self._tux_pixmap(64))
        conferma.setText(corpo_testo)
        conferma.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
        conferma.button(QMessageBox.StandardButton.Ok).setText("✅ Procedi")
        conferma.button(QMessageBox.StandardButton.Cancel).setText("❌ Annulla")
        conferma.setStyleSheet("background-color: #0d0d1a; color: #e0e0e0; font-family: Monospace;")

        if conferma.exec() != QMessageBox.StandardButton.Ok:
            return

        stringa_caricamento = "Esecuzione manager (Installazione)…" if tipo_azione == "installa" else "Esecuzione pacman -Rns (Rimozione)…"
        self.progress = QProgressDialog(f"Sincronizzazione in corso…\n{stringa_caricamento}", None, 0, 0, self)
        self.progress.setWindowTitle("PlayArch Package Manager")
        self.progress.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress.setMinimumWidth(450)
        self.progress.setStyleSheet("background-color: #0d0d1a; color: #00ff9d; font-family: Monospace;")
        self.progress.show()

        self.thread = PacmanWorkerThread(da_elaborare, tipo_azione)
        self.thread.terminato.connect(self.operazione_completata_callback)
        self.thread.start()

    def operazione_completata_callback(self, exit_code, output):
        self.progress.close()

        if exit_code == 0:
            log("Operazione conclusa con successo.")
            self.sincronizza_stato_pacchetti_reale()

            msg = QMessageBox(self)
            msg.setWindowTitle("Tux Dice: Operazione Riuscita! 🎉")
            msg.setIconPixmap(self._tux_pixmap(64))
            msg.setText("Operazione completata con successo! 🚀\n\nLo stato dei pacchetti nel sistema è stato aggiornato correttamente.")
            msg.setStyleSheet("background-color: #0d0d1a; color: #e0e0e0; font-family: Monospace;")
            msg.exec()
        else:
            log(f"Errore durante l'elaborazione dei comandi. Exit code: {exit_code}")
            msg = QMessageBox(self)
            msg.setWindowTitle("Tux Dice: Errore di Configurazione")
            msg.setText(
                "Impossibile completare la richiesta software.\n\n"
                "Verifica la connessione ad internet, l'autenticazione o consulta il file log.\n\n"
                f"Log delle modifiche: {LOG_FILE}"
            )
            msg.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Open)
            msg.button(QMessageBox.StandardButton.Open).setText("📄 Apri Log")
            msg.setStyleSheet("background-color: #0d0d1a; color: #e0e0e0; font-family: Monospace;")
            if msg.exec() == QMessageBox.StandardButton.Open:
                mostra_log()

    def _tux_pixmap(self, size):
        if os.path.exists(TUX_ICON_PATH):
            return QPixmap(TUX_ICON_PATH).scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        return QPixmap()

def main():
    if os.geteuid() == 0:
        print("ERRORE: Non eseguire come utente root directo.", file=sys.stderr)
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setApplicationName(SCRIPT_NAME)
    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#0d0d1a"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#e0e0e0"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#1a1a2e"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#16213e"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#e0e0e0"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#1a1a2e"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e0e0e0"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#00ff9d"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#0d0d1a"))
    app.setPalette(palette)

    finestra = PlayArchWelcome()
    finestra.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
