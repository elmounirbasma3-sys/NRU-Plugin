# -*- coding: utf-8 -*-
import os
from datetime import datetime

HAS_DOCX = False
try:
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    HAS_DOCX = True
    ALIGN_LEFT = WD_ALIGN_PARAGRAPH.LEFT
    ALIGN_CENTER = WD_ALIGN_PARAGRAPH.CENTER
    ALIGN_RIGHT = WD_ALIGN_PARAGRAPH.RIGHT
except ImportError:
    ALIGN_LEFT = 0
    ALIGN_CENTER = 1
    ALIGN_RIGHT = 2


class NRUGenerator:

    def __init__(self, nru_type, data, zone_info, du_info,
                 equipements_info, output_path,
                 map_image_path=None):
        if not HAS_DOCX:
            raise ImportError("python-docx manquant. pip install python-docx")
        self.nru_type = nru_type
        self.d = data
        self.zi = zone_info
        self.di = du_info
        self.equip = equipements_info or []
        self.output = output_path
        self.map_path = map_image_path

    def generate(self):
        doc = Document()
        self._setup(doc)
        self._header(doc)
        self._destinataire(doc)
        self._objet_ref(doc)

        if self.nru_type == 'NRU-1':
            self._body_nru1(doc)
        elif self.nru_type == 'NRU-2':
            self._body_nru2(doc)
        else:
            self._body_nru3(doc)

        self._politesse(doc)
        self._signature(doc)

        if self.map_path and os.path.exists(self.map_path):
            self._plan_situation(doc)

        doc.save(self.output)
        return self.output

    # ══════════════════════════════════════════════════════════
    #  UTILITAIRES DE BASE
    # ══════════════════════════════════════════════════════════

    def _setup(self, doc):
        s = doc.sections[0]
        s.page_height = Cm(29.7)
        s.page_width = Cm(21)
        s.left_margin = Cm(2.5)
        s.right_margin = Cm(2)
        s.top_margin = Cm(2)
        s.bottom_margin = Cm(2)

    def _run(self, p, text, bold=False, italic=False, size=10,
             color=None, underline=False):
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.underline = underline
        if color:
            r.font.color.rgb = color
        return r

    def _para(self, doc, text="", bold=False, italic=False,
              size=10, align=None, sb=0, sa=6, color=None,
              underline=False):
        if align is None:
            align = ALIGN_LEFT
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(sb)
        p.paragraph_format.space_after = Pt(sa)
        if text:
            self._run(p, text, bold=bold, italic=italic,
                      size=size, color=color, underline=underline)
        return p

    def _remove_borders(self, table):
        tbl = table._tbl
        tblPr = tbl.tblPr if tbl.tblPr is not None else OxmlElement('w:tblPr')
        borders = OxmlElement('w:tblBorders')
        for edge in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            el = OxmlElement('w:' + edge)
            el.set(qn('w:val'), 'none')
            el.set(qn('w:sz'), '0')
            el.set(qn('w:space'), '0')
            el.set(qn('w:color'), 'auto')
            borders.append(el)
        tblPr.append(borders)

    # ══════════════════════════════════════════════════════════
    #  EXTRACTION INFOS DU
    # ══════════════════════════════════════════════════════════

    def _ref_terrain(self):
        s = self.d.get('statut_foncier', 'TF')
        n = self.d.get('numero_tf', '............')
        if s == 'TF':
            return "TF n " + str(n)
        elif s == 'Requisition':
            return "Requisition n " + str(n)
        return "Non immatricule"

    def _du_type(self):
        for k in ["Type Document d'Urbanisme", "type_du"]:
            v = self.zi.get(k) or self.di.get(k)
            if v:
                return v
        return ("Plan d'amenagement ou Plan de zonage ou "
                "Plan de developpement d'agglomeration rurale")

    def _du_nom(self):
        for k in ["Nom du DU", "nom_du"]:
            v = self.zi.get(k) or self.di.get(k)
            if v:
                return v
        return "[Nom du DU]"

    def _du_num(self):
        for k in ["N DU", "ref_du"]:
            v = self.zi.get(k) or self.di.get(k)
            if v:
                return v
        return "[N DU]"

    def _du_date_appro(self):
        for k in ["Date d'approbation du DU", "date_approbation"]:
            v = self.zi.get(k) or self.di.get(k)
            if v:
                return v
        return "[Date d'approbation du DU]"

    def _du_bo_num(self):
        for k in ["N BO", "bo_num"]:
            v = self.zi.get(k) or self.di.get(k)
            if v:
                return v
        return "[N BO]"

    def _du_bo_date(self):
        for k in ["Date de la BO", "bo_date"]:
            v = self.zi.get(k) or self.di.get(k)
            if v:
                return v
        return "[Date de la BO]"

    # ══════════════════════════════════════════════════════════
    #  EN-TETE (identique pour les 3 modeles)
    # ══════════════════════════════════════════════════════════

    def _header(self, doc):
        tbl = doc.add_table(rows=1, cols=2)
        self._remove_borders(tbl)

        cl = tbl.cell(0, 0)
        cl.width = Cm(10)
        p1 = cl.paragraphs[0]
        self._run(p1, "Royaume du Maroc", bold=True, size=11)
        p2 = cl.add_paragraph()
        self._run(p2, "Ministere de l'Habitat, de l'Urbanisme", bold=True, size=9)
        p3 = cl.add_paragraph()
        self._run(p3, "Et de la politique de la ville", bold=True, size=9)
        p4 = cl.add_paragraph()
        self._run(p4, "Agence Urbaine " + str(self.d.get('nom_agence', 'X')),
                  bold=True, size=9)

        cr = tbl.cell(0, 1)
        cr.width = Cm(6)
        pr = cr.paragraphs[0]
        pr.alignment = ALIGN_RIGHT
        self._run(pr, "Le ", size=10)
        self._run(pr, str(self.d.get('date_demande', '')),
                  bold=True, size=10, color=RGBColor(0xCC, 0x00, 0x00))

        doc.add_paragraph()

    # ══════════════════════════════════════════════════════════
    #  DESTINATAIRE (identique pour les 3 modeles)
    # ══════════════════════════════════════════════════════════

    def _destinataire(self, doc):
        self._para(doc, "A", bold=True, size=11,
                   align=ALIGN_CENTER, sb=6)

        p_nom = self._para(doc, "", align=ALIGN_CENTER)
        self._run(p_nom, "M/Mme ", size=11)
        self._run(p_nom, str(self.d.get('nom_petitionnaire', '')),
                  bold=True, size=11, color=RGBColor(0xCC, 0x00, 0x00))

        adresse = self.d.get('adresse', '')
        if not adresse:
            parts = []
            if self.d.get('arrondissement'):
                parts.append(str(self.d['arrondissement']))
            if self.d.get('commune'):
                parts.append(str(self.d['commune']))
            if self.d.get('prefecture'):
                parts.append(str(self.d['prefecture']))
            adresse = ", ".join(parts)

        p_adr = self._para(doc, "", align=ALIGN_CENTER, sa=12)
        self._run(p_adr,
                  "[" + adresse + "]" if adresse else "[Adresse du demandeur]",
                  italic=True, size=10, color=RGBColor(0xCC, 0x00, 0x00))

    # ══════════════════════════════════════════════════════════
    #  OBJET & REF (identique pour les 3 modeles)
    # ══════════════════════════════════════════════════════════

    def _objet_ref(self, doc):
        p_obj = doc.add_paragraph()
        p_obj.paragraph_format.space_after = Pt(4)
        self._run(p_obj, "Objet : ", bold=True, underline=True, size=10)
        self._run(p_obj, "Note de renseignements urbanistiques relative "
                  "au terrain objet du ", size=10)
        self._run(p_obj, self._ref_terrain(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p_obj, ", sis a la commune de ", size=10)
        self._run(p_obj, str(self.d.get('commune', '')), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p_obj, ", Prefecture/Province de ", size=10)
        self._run(p_obj, str(self.d.get('prefecture', '')), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))

        p_ref = doc.add_paragraph()
        p_ref.paragraph_format.space_after = Pt(12)
        self._run(p_ref, "Ref : ", bold=True, underline=True, size=10)
        self._run(p_ref, "Votre demande n ", size=10)
        self._run(p_ref, str(self.d.get('num_demande', '')), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p_ref, " du ", size=10)
        self._run(p_ref, str(self.d.get('date_demande', '')), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))

        doc.add_paragraph()

    # ══════════════════════════════════════════════════════════
    #  CORPS NRU-1 : Parcelle entierement DANS le DU
    # ══════════════════════════════════════════════════════════

    def _body_nru1(self, doc):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        self._run(p, "En reponse a votre demande citee en reference, "
                  "j'ai l'honneur de vous faire connaitre que d'apres "
                  "les dispositions du ", size=10)
        self._run(p, self._du_type(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " de ", size=10)
        self._run(p, self._du_nom(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " approuve par decret/arrete n ", size=10)
        self._run(p, self._du_num(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " du ", size=10)
        self._run(p, self._du_date_appro(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " (BO n ", size=10)
        self._run(p, self._du_bo_num(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " du ", size=10)
        self._run(p, self._du_bo_date(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " ), le terrain en question est affecte comme suit :",
                  size=10)

        doc.add_paragraph()
        self._write_zone_list(doc)
        self._write_greve_par(doc)
        doc.add_paragraph()
        self._para(doc, "De meme, vous trouverez ci-joint un extrait "
                   "du document d'urbanisme.", size=10, sa=12)

    # ══════════════════════════════════════════════════════════
    #  CORPS NRU-2 : Parcelle sur la LIMITE du DU
    # ══════════════════════════════════════════════════════════

    def _body_nru2(self, doc):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        self._run(p, "En reponse a votre demande citee en reference, "
                  "j'ai l'honneur de vous faire connaitre que d'apres "
                  "les dispositions du ", size=10)
        self._run(p, self._du_type(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " de ", size=10)
        self._run(p, self._du_nom(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " approuve par decret/arrete n ", size=10)
        self._run(p, self._du_num(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " du ", size=10)
        self._run(p, self._du_date_appro(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " (BO n ", size=10)
        self._run(p, self._du_bo_num(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " du ", size=10)
        self._run(p, self._du_bo_date(), bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p, " ), le terrain en question est situe sur la "
                  "limite de ce document d'urbanisme.", size=10)

        doc.add_paragraph()

        s_in = self.zi.get('Surface dans le DU (m2)', '[Superficie]')
        p2 = doc.add_paragraph()
        self._run(p2, "La partie du terrain situee a l'interieur "
                  "d'une superficie de ", size=10)
        self._run(p2, str(s_in) + " m2", bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p2, " est affectee comme suit :", size=10)

        doc.add_paragraph()
        self._write_zone_list(doc)
        self._write_greve_par(doc)
        doc.add_paragraph()

        s_out = self.zi.get('Surface hors DU (m2)', '[Superficie]')
        p3 = doc.add_paragraph()
        self._run(p3, "L'autre partie d'une superficie ", size=10)
        self._run(p3, str(s_out) + " m2", bold=True, size=10,
                  color=RGBColor(0xCC, 0x00, 0x00))
        self._run(p3, " est situee hors document d'urbanisme.", size=10)

        doc.add_paragraph()
        self._para(doc, "De meme, vous trouverez ci-joint un extrait "
                   "du document d'urbanisme.", size=10, sa=12)

    # ══════════════════════════════════════════════════════════
    #  CORPS NRU-3 : Parcelle HORS du DU
    # ══════════════════════════════════════════════════════════

    def _body_nru3(self, doc):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(12)
        self._run(p, "En reponse a votre demande citee en reference, "
                  "j'ai l'honneur de vous faire connaitre que d'apres "
                  "les dispositions des documents d'urbanisme, le "
                  "terrain en question est situe dans une zone non "
                  "couverte par un document d'urbanisme.", size=10)

    # ══════════════════════════════════════════════════════════
    #  ZONES ET GREVE PAR (NRU-1 et NRU-2)
    # ══════════════════════════════════════════════════════════

    def _write_zone_list(self, doc):
        zone_str = ""
        zones_chev = self.zi.get('Zones chevauchees', '')
        if zones_chev:
            zone_str = zones_chev
        else:
            for k in ['Zone', 'Affectation', 'Type de zone', 'Vocation']:
                v = self.zi.get(k)
                if v:
                    zone_str = v
                    break
        if not zone_str:
            zone_str = "................................."

        p_z = doc.add_paragraph()
        p_z.paragraph_format.left_indent = Cm(1.5)
        self._run(p_z, "-  Situe en zone : ", size=10)
        self._run(p_z, zone_str, size=10)

        secteur = self.zi.get('Secteur', '')
        p_s = doc.add_paragraph()
        p_s.paragraph_format.left_indent = Cm(1.5)
        self._run(p_s, "-  En secteur : ", size=10)
        self._run(p_s, secteur if secteur else ".................................",
                  size=10)

    def _write_greve_par(self, doc):
        greve_parts = []
        greve_zi = self.zi.get('Greve par', '')
        if greve_zi:
            greve_parts.append(greve_zi)
        if self.equip:
            greve_parts.extend(self.equip)
        greve_str = ", ".join(greve_parts) if greve_parts \
            else "................................."

        p_g = doc.add_paragraph()
        p_g.paragraph_format.left_indent = Cm(1.5)
        self._run(p_g, "-  Greve par : ", size=10)
        self._run(p_g, greve_str, size=10)

    # ══════════════════════════════════════════════════════════
    #  POLITESSE & SIGNATURE (identique pour les 3)
    # ══════════════════════════════════════════════════════════

    def _politesse(self, doc):
        doc.add_paragraph()
        self._para(doc,
                   "Veuillez agreer, M/Mme, l'expression de mes "
                   "salutations distinguees.",
                   size=10, sa=20)

    def _signature(self, doc):
        doc.add_paragraph()
        self._para(doc,
                   "Signature et Cachet de l'Agence Urbaine",
                   bold=True, size=10,
                   align=ALIGN_RIGHT, sb=20)

    # ══════════════════════════════════════════════════════════
    #  PLAN DE SITUATION (page supplementaire)
    # ══════════════════════════════════════════════════════════

    def _plan_situation(self, doc):
        doc.add_page_break()

        self._para(doc,
                   "EXTRAIT DU DOCUMENT D'URBANISME",
                   bold=True, size=14, underline=True,
                   align=ALIGN_CENTER, sa=4)

        self._para(doc,
                   "montrant la situation de la parcelle par rapport au DU",
                   italic=True, size=10,
                   align=ALIGN_CENTER, sa=12)

        # Tableau d'informations
        tbl = doc.add_table(rows=4, cols=2)
        self._remove_borders(tbl)
        info_rows = [
            ("Ref. fonciere :", self._ref_terrain()),
            ("Commune :", str(self.d.get('commune', ''))),
            ("Prefecture :", str(self.d.get('prefecture', ''))),
            ("Date :", str(self.d.get('date_demande', ''))),
        ]
        for i, (lbl, val) in enumerate(info_rows):
            p_l = tbl.cell(i, 0).paragraphs[0]
            self._run(p_l, lbl, bold=True, size=9)
            p_v = tbl.cell(i, 1).paragraphs[0]
            self._run(p_v, val, size=9)

        doc.add_paragraph()

        # Image du plan de situation
        try:
            p_img = doc.add_paragraph()
            p_img.alignment = ALIGN_CENTER
            p_img.add_run().add_picture(self.map_path, width=Cm(16.5))
        except Exception as e:
            p_err = doc.add_paragraph()
            self._run(p_err, "[Erreur image : " + str(e) + "]",
                      color=RGBColor(0xFF, 0, 0))

        doc.add_paragraph()

        # Legende et systeme de projection
        tbl2 = doc.add_table(rows=1, cols=2)
        self._remove_borders(tbl2)
        p_leg = tbl2.cell(0, 0).paragraphs[0]
        self._run(p_leg, "Legende :\n"
                  "  Parcelle objet de la demande\n"
                  "  Limites du DU\n"
                  "  Zones d'urbanisme", size=8)
        p_sys = tbl2.cell(0, 1).paragraphs[0]
        p_sys.alignment = ALIGN_RIGHT
        self._run(p_sys, "Systeme de projection :\n"
                  "Lambert Maroc Zone 1 (EPSG:26191)\n"
                  "Source : casa_urba.gpkg", size=8, italic=True)

        doc.add_paragraph()

        self._para(doc,
                   "NB : Cet extrait est delivre a titre indicatif.",
                   size=8, italic=True,
                   align=ALIGN_CENTER,
                   color=RGBColor(0x7F, 0x8C, 0x8D))