# -*- coding: utf-8 -*-
"""
Analyse spatiale — Logigramme NRU.

Determine aussi les éléments (voirie, espaces verts, équipements...)
qui intersectent la parcelle pour la section "Grevé par".
"""

from qgis.core import QgsFeatureRequest


class SpatialAnalysis:

    def __init__(self, parcelle_geom, limite_du_layer,
                 zones_layer=None, equipements_layer=None):
        self.parcelle = parcelle_geom
        self.limite_du_layer = limite_du_layer
        self.zones_layer = zones_layer
        self.equipements_layer = equipements_layer
        self.nru_type = None

    def run(self):
        """
        Retourne (nru_type, zone_info, du_info, equipements_info).
        """
        du_geom = self._merge_du()
        if du_geom is None or du_geom.isEmpty():
            raise ValueError("La couche Limite_DU est vide ou invalide.")

        self.nru_type = self._logigramme(du_geom)

        du_info = self._extract_du_info()
        zone_info = {}
        equipements_info = []

        if self.nru_type in ('NRU-1', 'NRU-2') and self.zones_layer:
            zone_info = self._extract_zone_info()
            if self.nru_type == 'NRU-2':
                inter = self.parcelle.intersection(du_geom)
                zone_info['Surface dans le DU (m²)'] = f"{inter.area():.2f}"
                zone_info['Surface hors DU (m²)'] = f"{self.parcelle.area() - inter.area():.2f}"

        # Éléments intersectant la parcelle (pour "Grevé par")
        if self.nru_type in ('NRU-1', 'NRU-2'):
            equipements_info = self._extract_equipements()

        return self.nru_type, zone_info, du_info, equipements_info

    def _merge_du(self):
        geoms = []
        for f in self.limite_du_layer.getFeatures():
            g = f.geometry()
            if g and not g.isEmpty():
                geoms.append(g)
        if not geoms:
            return None
        merged = geoms[0]
        for g in geoms[1:]:
            merged = merged.combine(g)
        return merged

    def _logigramme(self, du_geom):
        if not self.parcelle.intersects(du_geom):
            return 'NRU-3'
        if self.parcelle.within(du_geom):
            return 'NRU-1'
        return 'NRU-2'

    def _extract_du_info(self):
        info = {}
        req = QgsFeatureRequest().setFilterRect(self.parcelle.boundingBox())
        for f in self.limite_du_layer.getFeatures(req):
            if f.geometry().intersects(self.parcelle):
                for field in self.limite_du_layer.fields():
                    v = f[field.name()]
                    if v is not None and str(v).strip() and str(v) != 'NULL':
                        info[field.name()] = str(v)
                break
        return info

    def _extract_zone_info(self):
        info = {}
        if not self.zones_layer:
            return info
        req = QgsFeatureRequest().setFilterRect(self.parcelle.boundingBox())

        # Trouver TOUTES les zones qui intersectent
        intersecting = []
        for f in self.zones_layer.getFeatures(req):
            if f.geometry().intersects(self.parcelle):
                inter = f.geometry().intersection(self.parcelle)
                intersecting.append((f, inter.area()))

        if not intersecting:
            return info

        # Trier par surface d'intersection décroissante
        intersecting.sort(key=lambda x: x[1], reverse=True)

        # Mapper les attributs de la zone dominante
        best = intersecting[0][0]
        mapping = {
            'zone': 'Zone', 'type_zone': 'Type de zone',
            'affectation': 'Affectation', 'vocation': 'Vocation',
            'secteur': 'Secteur', 'code_zone': 'Code zone',
            'type_du': 'Type Document d\'Urbanisme',
            'nom_du': 'Nom du DU', 'ref_du': 'N° DU',
            'date_approbation': 'Date d\'approbation du DU',
            'bo_num': 'N° BO', 'bo_date': 'Date de la BO',
            'hauteur_max': 'Hauteur max', 'nb_niveaux': 'Nb niveaux',
            'cos': 'COS', 'ces': 'CES', 'cus': 'CUS',
            'recul_voie': 'Recul voie', 'retrait_lat': 'Retrait latéral',
            'greve_par': 'Grevé par',
        }
        for field in self.zones_layer.fields():
            v = best[field.name()]
            if v is not None and str(v).strip() and str(v) != 'NULL':
                label = mapping.get(field.name().lower(), field.name())
                info[label] = str(v)

        # Si plusieurs zones, lister toutes
        if len(intersecting) > 1:
            all_zones = []
            for feat, area in intersecting:
                zone_name = ""
                for key in ['zone', 'affectation', 'type_zone', 'vocation']:
                    for field in self.zones_layer.fields():
                        if field.name().lower() == key:
                            v = feat[field.name()]
                            if v and str(v).strip() and str(v) != 'NULL':
                                zone_name = str(v)
                                break
                    if zone_name:
                        break
                if not zone_name:
                    zone_name = "Zone inconnue"
                all_zones.append(f"{zone_name} ({area:.2f} m²)")
            info['Zones chevauchées'] = " ; ".join(all_zones)

        return info

    def _extract_equipements(self):
        """
        Extrait les éléments (voirie, espace vert, équipements...)
        qui intersectent la parcelle.
        """
        result = []
        if not self.equipements_layer:
            return result

        req = QgsFeatureRequest().setFilterRect(self.parcelle.boundingBox())
        for f in self.equipements_layer.getFeatures(req):
            if f.geometry().intersects(self.parcelle):
                # Essayer de trouver un nom/type pour l'équipement
                desc = ""
                for fname in ['type', 'nom', 'name', 'designation',
                              'nature', 'categorie', 'label']:
                    for field in self.equipements_layer.fields():
                        if field.name().lower() == fname:
                            v = f[field.name()]
                            if v and str(v).strip() and str(v) != 'NULL':
                                desc = str(v)
                                break
                    if desc:
                        break
                if not desc:
                    desc = "Équipement/Espace vert"
                result.append(desc)

        return result

    def get_description(self):
        d = {
            'NRU-1': "La parcelle est entièrement dans le périmètre du DU.",
            'NRU-2': "La parcelle est sur la limite du DU (partiellement à l'intérieur).",
            'NRU-3': "La parcelle est entièrement en dehors du périmètre du DU.",
        }
        return d.get(self.nru_type, "")