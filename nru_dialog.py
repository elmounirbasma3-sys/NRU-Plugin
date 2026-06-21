# -*- coding: utf-8 -*-
"""
Interface graphique complète du Plugin NRU.
Fidèle à la fiche de demande AURS (EN-R-03-00-01).
"""

import os
from datetime import datetime

from qgis.PyQt.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QComboBox, QPushButton,
    QTabWidget, QWidget, QGroupBox, QFileDialog,
    QTextEdit, QMessageBox, QProgressBar, QRadioButton,
    QButtonGroup, QDateEdit, QDoubleSpinBox,
    QScrollArea, QFrame, QCheckBox, QSpinBox
)
from qgis.PyQt.QtCore import Qt, QDate
from qgis.PyQt.QtGui import QFont

from qgis.core import (
    QgsProject, QgsVectorLayer, QgsFeature,
    QgsGeometry, QgsPointXY
)


class NRUDialog(QDialog):

    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.parcelle_geometry = None
        self.parcelle_layer = None
        self.nru_type = None
        self.zone_info = {}
        self.du_info = {}
        self.equipements_info = []

        self.setWindowTitle(
            "DEMANDE DE NOTE DE RENSEIGNEMENTS URBANISTIQUES"
        )
        self.setMinimumWidth(800)
        self.setMinimumHeight(700)
        self.setModal(False)
        self._build_ui()
        self._apply_styles()

    # =========================================================
    #  CONSTRUCTION UI
    # =========================================================

    def _build_ui(self):
        main = QVBoxLayout(self)
        main.setSpacing(8)
        main.setContentsMargins(12, 12, 12, 12)

        main.addWidget(self._build_header())

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_tab1(), "1. Informations Générales")
        self.tabs.addTab(self._build_tab2(), "2. Situation Parcelle")
        self.tabs.addTab(self._build_tab3(), "3. Données SIG")
        self.tabs.addTab(self._build_tab4(), "4. Génération NRU")
        main.addWidget(self.tabs)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        main.addWidget(self.progress)

        main.addLayout(self._build_buttons())

    def _build_header(self):
        frame = QFrame()
        frame.setObjectName("headerFrame")
        lay = QVBoxLayout(frame)
        for text, size, bold in [
            ("ROYAUME DU MAROC", 10, True),
            ("MINISTÈRE DE L'HABITAT, DE L'URBANISME\n"
             "ET DE LA POLITIQUE DE LA VILLE", 8, False),
            ("AGENCE URBAINE DE CASABLANCA", 12, True),
        ]:
            lbl = QLabel(text)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setFont(QFont("Arial", size, QFont.Bold if bold else QFont.Normal))
            lay.addWidget(lbl)

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        lay.addWidget(sep)

        title = QLabel("DEMANDE DE NOTE\nDE RENSEIGNEMENTS URBANISTIQUES")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 13, QFont.Bold))
        lay.addWidget(title)
        return frame

    # ─── ONGLET 1 : INFORMATIONS GÉNÉRALES ────────────────

    def _build_tab1(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        clayout = QVBoxLayout(content)

        # Informations générales
        grp = QGroupBox("INFORMATIONS GÉNÉRALES")
        g = QGridLayout(grp)
        g.setColumnStretch(1, 1)
        g.setColumnStretch(3, 1)

        g.addWidget(QLabel("Nom du pétitionnaire * :"), 0, 0)
        self.le_nom = QLineEdit()
        self.le_nom.setPlaceholderText("Nom complet")
        g.addWidget(self.le_nom, 0, 1, 1, 3)

        g.addWidget(QLabel("Statut foncier * :"), 1, 0)
        self.cb_statut = QComboBox()
        self.cb_statut.addItems(["TF (Titre Foncier)", "Réquisition", "Non immatriculé"])
        g.addWidget(self.cb_statut, 1, 1)

        g.addWidget(QLabel("Numéro * :"), 1, 2)
        self.le_num_tf = QLineEdit()
        self.le_num_tf.setPlaceholderText("N° TF / Réquisition")
        g.addWidget(self.le_num_tf, 1, 3)

        lbl_geo = QLabel("Situation géographique du terrain :")
        lbl_geo.setFont(QFont("Arial", 9, QFont.Bold))
        g.addWidget(lbl_geo, 2, 0, 1, 4)

        g.addWidget(QLabel("Préfecture/Province * :"), 3, 0)
        self.le_prefecture = QLineEdit()
        g.addWidget(self.le_prefecture, 3, 1)

        g.addWidget(QLabel("Commune * :"), 3, 2)
        self.le_commune = QLineEdit()
        g.addWidget(self.le_commune, 3, 3)

        g.addWidget(QLabel("Arrondissement :"), 4, 0)
        self.le_arrondissement = QLineEdit()
        g.addWidget(self.le_arrondissement, 4, 1, 1, 3)

        g.addWidget(QLabel("Adresse du demandeur :"), 5, 0)
        self.le_adresse = QLineEdit()
        self.le_adresse.setPlaceholderText("Adresse complète du demandeur")
        g.addWidget(self.le_adresse, 5, 1, 1, 3)

        clayout.addWidget(grp)

        # E-mail / Tél
        grp_email = QGroupBox("Contact")
        elayout = QHBoxLayout(grp_email)
        self.rb_email_non = QRadioButton("Non")
        self.rb_email_oui = QRadioButton("Oui")
        self.rb_email_non.setChecked(True)
        elayout.addWidget(QLabel("Recevoir par e-mail :"))
        elayout.addWidget(self.rb_email_non)
        elayout.addWidget(self.rb_email_oui)
        elayout.addWidget(QLabel("E-mail :"))
        self.le_email = QLineEdit()
        self.le_email.setEnabled(False)
        elayout.addWidget(self.le_email)
        self.rb_email_oui.toggled.connect(self.le_email.setEnabled)
        elayout.addWidget(QLabel("Tél :"))
        self.le_tel = QLineEdit()
        elayout.addWidget(self.le_tel)
        clayout.addWidget(grp_email)

        # Nature du projet
        grp_proj = QGroupBox("Nature du projet envisagé (facultatif)")
        playout = QVBoxLayout(grp_proj)
        pgrid = QGridLayout()
        self.chk_proj = {}
        for i, name in enumerate([
            "Lotissement", "Construction de logement",
            "Construction commerciale", "Construction industrielle",
            "Construction touristique", "Morcellement",
            "Groupe d'habitations"
        ]):
            chk = QCheckBox(name)
            self.chk_proj[name] = chk
            pgrid.addWidget(chk, i // 3, i % 3)
        playout.addLayout(pgrid)
        h_a = QHBoxLayout()
        h_a.addWidget(QLabel("Autres :"))
        self.le_autres = QLineEdit()
        h_a.addWidget(self.le_autres)
        playout.addLayout(h_a)
        clayout.addWidget(grp_proj)

        # Date / N° demande / Superficie
        grp_date = QGroupBox("Informations demande")
        dlayout = QGridLayout(grp_date)
        dlayout.addWidget(QLabel("Date * :"), 0, 0)
        self.de_date = QDateEdit()
        self.de_date.setDate(QDate.currentDate())
        self.de_date.setCalendarPopup(True)
        self.de_date.setDisplayFormat("dd/MM/yyyy")
        dlayout.addWidget(self.de_date, 0, 1)
        dlayout.addWidget(QLabel("N° demande :"), 0, 2)
        self.le_num_demande = QLineEdit()
        self.le_num_demande.setText(f"NRU-{datetime.now().strftime('%Y%m%d-%H%M')}")
        dlayout.addWidget(self.le_num_demande, 0, 3)
        dlayout.addWidget(QLabel("Superficie (m²) :"), 1, 0)
        self.dsb_sup = QDoubleSpinBox()
        self.dsb_sup.setRange(0, 99999999)
        self.dsb_sup.setSuffix(" m²")
        dlayout.addWidget(self.dsb_sup, 1, 1)
        clayout.addWidget(grp_date)

        clayout.addStretch()
        scroll.setWidget(content)
        lay.addWidget(scroll)
        return w

    # ─── ONGLET 2 : PARCELLE ─────────────────────────────

    def _build_tab2(self):
        w = QWidget()
        lay = QVBoxLayout(w)

        grp_m = QGroupBox("Méthode de localisation de la parcelle")
        mlayout = QVBoxLayout(grp_m)
        self.bg = QButtonGroup()
        self.rb_c = QRadioButton("Option 1 : Saisir les coordonnées (X, Y)")
        self.rb_t = QRadioButton("Option 2 : Charger depuis un fichier texte")
        self.rb_s = QRadioButton("Option 3 : Charger depuis un Shapefile")
        self.rb_c.setChecked(True)
        for i, rb in enumerate([self.rb_c, self.rb_t, self.rb_s]):
            self.bg.addButton(rb, i)
            mlayout.addWidget(rb)
        lay.addWidget(grp_m)

        self.rb_c.toggled.connect(self._toggle_panels)
        self.rb_t.toggled.connect(self._toggle_panels)
        self.rb_s.toggled.connect(self._toggle_panels)

        # Option 1
        self.grp1 = QGroupBox("Coordonnées Lambert")
        g1 = QVBoxLayout(self.grp1)
        h_crs = QHBoxLayout()
        h_crs.addWidget(QLabel("Système :"))
        self.cb_crs = QComboBox()
        self.cb_crs.addItems([
            "Zone I - EPSG:26191", "Zone II - EPSG:26192", "WGS84 - EPSG:4326"
        ])
        h_crs.addWidget(self.cb_crs)
        h_crs.addStretch()
        g1.addLayout(h_crs)
        g1.addWidget(QLabel("Format : X;Y (une paire par ligne, min. 3 sommets)"))
        self.te_coords = QTextEdit()
        self.te_coords.setPlaceholderText("X;Y\n290050;320000\n290200;320050\n290200;320100")
        self.te_coords.setMaximumHeight(150)
        g1.addWidget(self.te_coords)
        btn1 = QPushButton("Valider et créer la parcelle")
        btn1.clicked.connect(self._valider_coords)
        g1.addWidget(btn1)
        lay.addWidget(self.grp1)

        # Option 2
        self.grp2 = QGroupBox("Fichier texte")
        g2 = QGridLayout(self.grp2)
        self.le_ptxt = QLineEdit()
        self.le_ptxt.setReadOnly(True)
        g2.addWidget(self.le_ptxt, 0, 0)
        b2 = QPushButton("Parcourir...")
        b2.clicked.connect(self._browse_txt)
        g2.addWidget(b2, 0, 1)
        lbl_f = QLabel("Format attendu :\n  X;Y\n  108617,345 ;141587,564\n  ...")
        lbl_f.setObjectName("infoLabel")
        g2.addWidget(lbl_f, 1, 0, 1, 2)
        b2c = QPushButton("Charger")
        b2c.clicked.connect(self._charger_txt)
        g2.addWidget(b2c, 2, 0, 1, 2)
        self.grp2.setVisible(False)
        lay.addWidget(self.grp2)

        # Option 3
        self.grp3 = QGroupBox("Shapefile")
        g3 = QGridLayout(self.grp3)
        self.le_pshp = QLineEdit()
        self.le_pshp.setReadOnly(True)
        g3.addWidget(self.le_pshp, 0, 0)
        b3 = QPushButton("Parcourir...")
        b3.clicked.connect(self._browse_shp)
        g3.addWidget(b3, 0, 1)
        b3c = QPushButton("Charger")
        b3c.clicked.connect(self._charger_shp)
        g3.addWidget(b3c, 1, 0, 1, 2)
        self.grp3.setVisible(False)
        lay.addWidget(self.grp3)

        # Statut
        grp_st = QGroupBox("État")
        sl = QVBoxLayout(grp_st)
        self.lbl_st = QLabel("Aucune parcelle chargée.")
        self.lbl_st.setAlignment(Qt.AlignCenter)
        sl.addWidget(self.lbl_st)
        lay.addWidget(grp_st)
        lay.addStretch()
        return w

    # ─── ONGLET 3 : DONNÉES SIG ──────────────────────────

    def _build_tab3(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel("Couches SIG (casa_urba.gpkg) :"))

        grp = QGroupBox("Couches requises")
        g = QGridLayout(grp)
        self.cb_layers = {}
        for i, (label, key) in enumerate([
            ("Limite_DU * :", "limite"),
            ("Zones * :", "zones"),
            ("Communes :", "communes"),
            ("Équipements :", "equipements"),
        ]):
            g.addWidget(QLabel(label), i, 0)
            cb = QComboBox()
            self.cb_layers[key] = cb
            g.addWidget(cb, i, 1)

        btn_r = QPushButton("Rafraîchir")
        btn_r.clicked.connect(self._refresh_layers)
        g.addWidget(btn_r, 4, 0, 1, 2)
        lay.addWidget(grp)

        btn_gpkg = QPushButton("Charger casa_urba.gpkg")
        btn_gpkg.clicked.connect(self._load_gpkg)
        lay.addWidget(btn_gpkg)

        grp_res = QGroupBox("Résultat de l'analyse")
        rlayout = QVBoxLayout(grp_res)
        self.te_analyse = QTextEdit()
        self.te_analyse.setReadOnly(True)
        self.te_analyse.setMaximumHeight(200)
        rlayout.addWidget(self.te_analyse)
        lay.addWidget(grp_res)

        self._refresh_layers()
        lay.addStretch()
        return w

    # ─── ONGLET 4 : GÉNÉRATION ───────────────────────────

    def _build_tab4(self):
        w = QWidget()
        lay = QVBoxLayout(w)

        grp_out = QGroupBox("Fichier de sortie")
        og = QGridLayout(grp_out)
        og.addWidget(QLabel("Dossier :"), 0, 0)
        self.le_outdir = QLineEdit(os.path.expanduser("~/Documents"))
        og.addWidget(self.le_outdir, 0, 1)
        btn_d = QPushButton("Parcourir...")
        btn_d.clicked.connect(self._browse_out)
        og.addWidget(btn_d, 0, 2)
        og.addWidget(QLabel("Nom :"), 1, 0)
        self.le_outname = QLineEdit(f"NRU_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        og.addWidget(self.le_outname, 1, 1)
        og.addWidget(QLabel(".docx"), 1, 2)
        lay.addWidget(grp_out)

        grp_opt = QGroupBox("Options")
        olayout = QVBoxLayout(grp_opt)
        self.chk_plan = QCheckBox("Inclure le plan de situation (extrait DU)")
        self.chk_plan.setChecked(True)
        olayout.addWidget(self.chk_plan)
        lay.addWidget(grp_opt)

        grp_au = QGroupBox("Agence Urbaine")
        aulayout = QGridLayout(grp_au)
        aulayout.addWidget(QLabel("Agence Urbaine de :"), 0, 0)
        self.le_agence = QLineEdit("Casablanca")
        aulayout.addWidget(self.le_agence, 0, 1)
        lay.addWidget(grp_au)

        grp_log = QGroupBox("Journal")
        llayout = QVBoxLayout(grp_log)
        self.te_log = QTextEdit()
        self.te_log.setReadOnly(True)
        self.te_log.setMaximumHeight(150)
        llayout.addWidget(self.te_log)
        lay.addWidget(grp_log)

        lay.addStretch()
        return w

    # ─── BOUTONS ──────────────────────────────────────────

    def _build_buttons(self):
        h = QHBoxLayout()
        btn_a = QPushButton("Analyser la parcelle")
        btn_a.setMinimumHeight(38)
        btn_a.clicked.connect(self._run_analyse)
        btn_g = QPushButton("Générer la NRU (.docx)")
        btn_g.setMinimumHeight(38)
        btn_g.setObjectName("primaryButton")
        btn_g.clicked.connect(self._run_generation)
        btn_r = QPushButton("Réinitialiser")
        btn_r.setMinimumHeight(38)
        btn_r.clicked.connect(self._reset)
        btn_f = QPushButton("Fermer")
        btn_f.setMinimumHeight(38)
        btn_f.clicked.connect(self.close)
        h.addWidget(btn_a)
        h.addWidget(btn_g)
        h.addStretch()
        h.addWidget(btn_r)
        h.addWidget(btn_f)
        return h

    # ─── STYLES ───────────────────────────────────────────

    def _apply_styles(self):
        self.setStyleSheet("""
            QDialog { background-color: #f7f7f7; }
            #headerFrame {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #1b4332, stop:1 #2d6a4f);
                border-radius: 6px; padding: 8px;
            }
            #headerFrame QLabel { color: white; }
            QGroupBox {
                font-weight: bold; border: 1px solid #bbb;
                border-radius: 4px; margin-top: 8px;
                padding-top: 4px; background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin; left: 10px;
                padding: 0 4px; color: #1b4332;
            }
            QPushButton {
                background-color: #2d6a4f; color: white;
                border: none; border-radius: 4px;
                padding: 5px 12px; font-weight: bold;
            }
            QPushButton:hover { background-color: #1b4332; }
            #primaryButton { background-color: #e63946; font-size: 12px; }
            #primaryButton:hover { background-color: #c1121f; }
            QLineEdit, QTextEdit, QComboBox, QDateEdit, QSpinBox,
            QDoubleSpinBox {
                border: 1px solid #ccc; border-radius: 3px;
                padding: 3px; background: white;
            }
            QTabBar::tab {
                background: #d8e2dc; border: 1px solid #bbb;
                padding: 6px 12px; border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background: #2d6a4f; color: white; font-weight: bold;
            }
            #infoLabel {
                background-color: #eaf4f4; border: 1px solid #a8dadc;
                border-radius: 4px; padding: 6px; color: #1d3557;
            }
        """)

    # =========================================================
    #  SLOTS PARCELLE
    # =========================================================

    def _toggle_panels(self):
        self.grp1.setVisible(self.rb_c.isChecked())
        self.grp2.setVisible(self.rb_t.isChecked())
        self.grp3.setVisible(self.rb_s.isChecked())

    def _parse_coords(self, text):
        pts = []
        for line in text.strip().split('\n'):
            line = line.strip()
            if not line or line.upper().startswith('X'):
                continue
            parts = line.split(';')
            if len(parts) >= 2:
                x = float(parts[0].strip().replace(',', '.'))
                y = float(parts[1].strip().replace(',', '.'))
                pts.append(QgsPointXY(x, y))
        return pts

    def _create_parcelle(self, points):
        if points[0] != points[-1]:
            points.append(points[0])
        self.parcelle_geometry = QgsGeometry.fromPolygonXY([points])
        epsg = {0: "EPSG:26191", 1: "EPSG:26192", 2: "EPSG:4326"}
        crs = epsg.get(self.cb_crs.currentIndex(), "EPSG:26191")
        lyr = QgsVectorLayer(
            f"Polygon?crs={crs}&field=id:integer&field=label:string",
            "Parcelle_NRU", "memory"
        )
        pr = lyr.dataProvider()
        f = QgsFeature()
        f.setGeometry(self.parcelle_geometry)
        f.setAttributes([1, "Parcelle"])
        pr.addFeatures([f])
        lyr.updateExtents()
        if self.parcelle_layer:
            try:
                QgsProject.instance().removeMapLayer(self.parcelle_layer.id())
            except Exception:
                pass
        QgsProject.instance().addMapLayer(lyr)
        self.parcelle_layer = lyr
        self.dsb_sup.setValue(self.parcelle_geometry.area())
        self.iface.mapCanvas().setExtent(
            lyr.extent().buffered(max(lyr.extent().width(), lyr.extent().height()) * 0.3)
        )
        self.iface.mapCanvas().refresh()

    def _valider_coords(self):
        text = self.te_coords.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Erreur", "Saisissez des coordonnées.")
            return
        try:
            pts = self._parse_coords(text)
            if len(pts) < 3:
                QMessageBox.warning(self, "Erreur", f"Min 3 sommets ({len(pts)} trouvés).")
                return
            self._create_parcelle(pts)
            self.lbl_st.setText(
                f"Parcelle créée — {len(pts)} sommets — "
                f"Superficie : {self.parcelle_geometry.area():.2f} m²"
            )
        except Exception as e:
            QMessageBox.critical(self, "Erreur", str(e))

    def _browse_txt(self):
        p, _ = QFileDialog.getOpenFileName(self, "Fichier texte", "", "*.txt *.csv;;*.*")
        if p:
            self.le_ptxt.setText(p)

    def _charger_txt(self):
        p = self.le_ptxt.text()
        if not p or not os.path.exists(p):
            QMessageBox.warning(self, "Erreur", "Fichier introuvable.")
            return
        try:
            with open(p, 'r', encoding='utf-8') as f:
                pts = self._parse_coords(f.read())
            if len(pts) < 3:
                QMessageBox.warning(self, "Erreur", f"Min 3 sommets ({len(pts)}).")
                return
            self._create_parcelle(pts)
            self.lbl_st.setText(f"Parcelle chargée (fichier) — {len(pts)} sommets")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", str(e))

    def _browse_shp(self):
        p, _ = QFileDialog.getOpenFileName(self, "Shapefile", "", "*.shp;;*.*")
        if p:
            self.le_pshp.setText(p)

    def _charger_shp(self):
        p = self.le_pshp.text()
        if not p or not os.path.exists(p):
            QMessageBox.warning(self, "Erreur", "Fichier introuvable.")
            return
        try:
            lyr = QgsVectorLayer(p, "Parcelle_SHP", "ogr")
            if not lyr.isValid():
                QMessageBox.critical(self, "Erreur", "Shapefile invalide.")
                return
            feats = list(lyr.getFeatures())
            if not feats:
                QMessageBox.warning(self, "Erreur", "Shapefile vide.")
                return
            self.parcelle_geometry = feats[0].geometry()
            if self.parcelle_layer:
                try:
                    QgsProject.instance().removeMapLayer(self.parcelle_layer.id())
                except Exception:
                    pass
            QgsProject.instance().addMapLayer(lyr)
            self.parcelle_layer = lyr
            self.dsb_sup.setValue(self.parcelle_geometry.area())
            self.lbl_st.setText(f"Parcelle chargée (SHP) — Sup: {self.parcelle_geometry.area():.2f} m²")
            self.iface.mapCanvas().setExtent(
                lyr.extent().buffered(max(lyr.extent().width(), lyr.extent().height()) * 0.3)
            )
            self.iface.mapCanvas().refresh()
        except Exception as e:
            QMessageBox.critical(self, "Erreur", str(e))

    # =========================================================
    #  SLOTS SIG
    # =========================================================

    def _refresh_layers(self):
        layers = QgsProject.instance().mapLayers().values()
        auto = {
            'limite': ['limite', 'limit', '_du'],
            'zones': ['zone'],
            'communes': ['commune'],
            'equipements': ['equip', 'vert'],
        }
        for cb in self.cb_layers.values():
            cb.clear()
            cb.addItem("-- Sélectionner --", None)
        for lyr in layers:
            nl = lyr.name().lower()
            for cb in self.cb_layers.values():
                cb.addItem(lyr.name(), lyr.id())
            for key, kws in auto.items():
                if any(kw in nl for kw in kws):
                    idx = self.cb_layers[key].findText(lyr.name())
                    if idx >= 0:
                        self.cb_layers[key].setCurrentIndex(idx)

    def _load_gpkg(self):
        p, _ = QFileDialog.getOpenFileName(self, "GeoPackage", "", "*.gpkg;;*.*")
        if not p:
            return
        loaded = []
        for n in ['communes', 'equipements', 'Limite_DU', 'zones']:
            lyr = QgsVectorLayer(f"{p}|layername={n}", n, "ogr")
            if lyr.isValid():
                QgsProject.instance().addMapLayer(lyr)
                loaded.append(n)
        self._refresh_layers()
        if loaded:
            QMessageBox.information(self, "OK", "Chargées :\n" + "\n".join(f"  - {n}" for n in loaded))

    def _get_layer(self, key):
        lid = self.cb_layers[key].currentData()
        return QgsProject.instance().mapLayer(lid) if lid else None

    def _browse_out(self):
        p = QFileDialog.getExistingDirectory(self, "Dossier", self.le_outdir.text())
        if p:
            self.le_outdir.setText(p)

    # =========================================================
    #  ANALYSE SPATIALE
    # =========================================================

    def _run_analyse(self):
        if not self.parcelle_geometry:
            QMessageBox.warning(self, "Erreur", "Chargez d'abord une parcelle (onglet 2).")
            return
        lim = self._get_layer('limite')
        if not lim:
            QMessageBox.warning(self, "Erreur", "Sélectionnez Limite_DU (onglet 3).")
            return
        try:
            from .logic.spatial_analysis import SpatialAnalysis
            sa = SpatialAnalysis(
                self.parcelle_geometry, lim,
                self._get_layer('zones'),
                self._get_layer('equipements')
            )
            self.nru_type, self.zone_info, self.du_info, self.equipements_info = sa.run()

            lines = [
                "=" * 50,
                f"TYPE DE NRU : {self.nru_type}",
                "=" * 50, "",
                sa.get_description(), "",
            ]
            if self.zone_info:
                lines.append("--- Zones ---")
                for k, v in self.zone_info.items():
                    if v:
                        lines.append(f"  {k} : {v}")
            if self.equipements_info:
                lines.append("")
                lines.append("--- Éléments intersectant la parcelle ---")
                for eq in self.equipements_info:
                    lines.append(f"  - {eq}")

            self.te_analyse.setText("\n".join(lines))
            self.tabs.setCurrentIndex(2)

            QMessageBox.information(
                self, f"Résultat : {self.nru_type}",
                sa.get_description()
            )
        except Exception as e:
            QMessageBox.critical(self, "Erreur", str(e))

    # =========================================================
    #  GÉNÉRATION
    # =========================================================

    def _run_generation(self):
        errs = self._validate()
        if errs:
            QMessageBox.warning(self, "Champs manquants", "Remplir :\n" + "\n".join(errs))
            return
        if not self.nru_type:
            r = QMessageBox.question(
                self, "Analyse", "Analyse non faite. Lancer ?",
                QMessageBox.Yes | QMessageBox.No
            )
            if r == QMessageBox.Yes:
                self._run_analyse()
                if not self.nru_type:
                    return
            else:
                return
        try:
            self.progress.setVisible(True)
            self.progress.setValue(10)
            self.te_log.clear()
            data = self._collect_data()
            self.progress.setValue(20)

            map_path = None
            if self.chk_plan.isChecked():
                self.te_log.append("Export plan de situation...")
                from .logic.map_export import MapExporter
                exp = MapExporter(
                    self.iface, self.parcelle_geometry,
                    self._get_layer('limite'), self._get_layer('zones'),
                    self._get_layer('communes'), self._get_layer('equipements')
                )
                map_path = os.path.join(self.le_outdir.text(), "_plan_situation.png")
                map_path = exp.export_map(map_path, data)
                self.te_log.append(f"  → {map_path}")

            self.progress.setValue(50)

            output = os.path.join(self.le_outdir.text(), self.le_outname.text() + ".docx")
            from .logic.nru_generator import NRUGenerator
            gen = NRUGenerator(
                nru_type=self.nru_type,
                data=data,
                zone_info=self.zone_info,
                du_info=self.du_info,
                equipements_info=self.equipements_info,
                output_path=output,
                map_image_path=map_path,
            )
            gen.generate()
            self.progress.setValue(100)
            self.te_log.append(f"NRU générée : {output}")
            QMessageBox.information(self, "Succès", f"NRU générée :\n{output}")
        except ImportError as e:
            QMessageBox.critical(self, "Manquant", f"pip install python-docx\n{e}")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", str(e))
            import traceback
            self.te_log.append(traceback.format_exc())
        finally:
            self.progress.setVisible(False)
            self.progress.setValue(0)

    # =========================================================
    #  UTILITAIRES
    # =========================================================

    def _collect_data(self):
        projets = [n for n, c in self.chk_proj.items() if c.isChecked()]
        if self.le_autres.text().strip():
            projets.append(self.le_autres.text().strip())
        statut_map = {0: "TF", 1: "Réquisition", 2: "Non immatriculé"}
        return {
            'nom_petitionnaire': self.le_nom.text().strip(),
            'statut_foncier': statut_map.get(self.cb_statut.currentIndex(), "TF"),
            'numero_tf': self.le_num_tf.text().strip(),
            'prefecture': self.le_prefecture.text().strip(),
            'commune': self.le_commune.text().strip(),
            'arrondissement': self.le_arrondissement.text().strip(),
            'adresse': self.le_adresse.text().strip(),
            'email': self.le_email.text().strip() if self.rb_email_oui.isChecked() else '',
            'telephone': self.le_tel.text().strip(),
            'nature_projet': ", ".join(projets),
            'date_demande': self.de_date.date().toString("dd/MM/yyyy"),
            'num_demande': self.le_num_demande.text().strip(),
            'superficie': self.dsb_sup.value(),
            'nom_agence': self.le_agence.text().strip(),
        }

    def _validate(self):
        errs = []
        if not self.le_nom.text().strip():
            errs.append("• Nom du pétitionnaire")
        if not self.le_num_tf.text().strip():
            errs.append("• N° référence foncière")
        if not self.le_prefecture.text().strip():
            errs.append("• Préfecture/Province")
        if not self.le_commune.text().strip():
            errs.append("• Commune")
        if not self.parcelle_geometry:
            errs.append("• Parcelle (onglet 2)")
        if not self.le_outdir.text().strip():
            errs.append("• Dossier de sortie")
        return errs

    def _reset(self):
        if QMessageBox.question(self, "Reset", "Réinitialiser ?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            for le in [self.le_nom, self.le_num_tf, self.le_prefecture,
                       self.le_commune, self.le_arrondissement, self.le_adresse,
                       self.le_email, self.le_tel, self.le_autres,
                       self.te_coords, self.te_analyse, self.te_log]:
                le.clear()
            self.parcelle_geometry = None
            self.nru_type = None
            self.zone_info = {}
            self.du_info = {}
            self.equipements_info = []
            self.lbl_st.setText("Aucune parcelle chargée.")
            for c in self.chk_proj.values():
                c.setChecked(False)