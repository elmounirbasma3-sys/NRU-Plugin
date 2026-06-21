# -*- coding: utf-8 -*-
import os
from qgis.core import (
    QgsProject, QgsPrintLayout, QgsLayoutExporter,
    QgsLayoutItemMap, QgsLayoutItemLabel,
    QgsLayoutItemScaleBar, QgsLayoutItemLegend,
    QgsLayoutSize, QgsUnitTypes,
    QgsRectangle, QgsVectorLayer, QgsFeature,
    QgsFillSymbol, QgsSingleSymbolRenderer,
    QgsLayoutItemMapGrid, QgsLayoutMeasurement
)
from qgis.PyQt.QtGui import QColor, QFont
from qgis.PyQt.QtCore import QRectF, Qt


class MapExporter:

    def __init__(self, iface, parcelle_geom, limite_du_layer,
                 zones_layer=None, communes_layer=None,
                 equipements_layer=None):
        self.iface = iface
        self.parcelle_geom = parcelle_geom
        self.limite_du_layer = limite_du_layer
        self.zones_layer = zones_layer
        self.communes_layer = communes_layer
        self.equipements_layer = equipements_layer
        self.project = QgsProject.instance()
        self.temp_layer = None

    def export_map(self, output_path, data=None):
        self.temp_layer = self._make_layer()
        extent = self._extent()
        layout = self._layout(extent, data)
        result = self._export(layout, output_path)
        if self.temp_layer:
            try:
                self.project.removeMapLayer(self.temp_layer.id())
            except Exception:
                pass
        return result

    def _make_layer(self):
        crs = "EPSG:26191"
        if self.limite_du_layer and self.limite_du_layer.crs().isValid():
            crs = self.limite_du_layer.crs().authid()
        lyr = QgsVectorLayer(
            "Polygon?crs=" + crs + "&field=id:integer&field=label:string",
            "Parcelle_Plan", "memory"
        )
        sym = QgsFillSymbol.createSimple({
            'color': '150,150,220,120',
            'outline_color': '#FF0000',
            'outline_width': '0.8',
        })
        lyr.setRenderer(QgsSingleSymbolRenderer(sym))
        pr = lyr.dataProvider()
        f = QgsFeature()
        f.setGeometry(self.parcelle_geom)
        f.setAttributes([1, "Parcelle"])
        pr.addFeatures([f])
        lyr.updateExtents()
        self.project.addMapLayer(lyr, False)
        root = self.project.layerTreeRoot()
        root.insertLayer(0, lyr)
        return lyr

    def _extent(self):
        bb = self.parcelle_geom.boundingBox()
        m = max(bb.width(), bb.height(), 200) * 0.6
        return QgsRectangle(
            bb.xMinimum() - m, bb.yMinimum() - m,
            bb.xMaximum() + m, bb.yMaximum() + m
        )

    def _layout(self, extent, data=None):
        layout = QgsPrintLayout(self.project)
        layout.initializeDefaults()
        layout.setName("Extrait_DU_NRU")

        page = layout.pageCollection().pages()[0]
        page.setPageSize(
            QgsLayoutSize(210, 297, QgsUnitTypes.LayoutMillimeters)
        )

        L = 10
        T = 10
        R = 200
        TH = 18
        MT = T + TH + 2
        MH = 180
        BT = MT + MH + 5

        # Titre
        title = QgsLayoutItemLabel(layout)
        title.setText(
            "EXTRAIT DU DOCUMENT D'URBANISME\n"
            "Plan de situation de la parcelle"
        )
        title.setFont(QFont("Arial", 13, QFont.Bold))
        title.setHAlign(Qt.AlignHCenter)
        title.attemptSetSceneRect(QRectF(L, T, R - L, TH))
        layout.addLayoutItem(title)

        # Carte
        mi = QgsLayoutItemMap(layout)
        mi.setRect(QRectF(0, 0, 10, 10))
        layout.addLayoutItem(mi)
        mi.attemptSetSceneRect(QRectF(L, MT, R - L, MH))
        mi.setExtent(extent)
        mi.setFrameEnabled(True)
        mi.setFrameStrokeWidth(
            QgsLayoutMeasurement(0.5, QgsUnitTypes.LayoutMillimeters)
        )

        # Couches
        layers = []
        for lyr in [self.temp_layer, self.equipements_layer,
                     self.limite_du_layer, self.zones_layer,
                     self.communes_layer]:
            if lyr:
                layers.append(lyr)
        if layers:
            mi.setLayers(layers)

        # Grille de coordonnees
        self._add_grid(mi, extent)

        # Barre d echelle
        sb = QgsLayoutItemScaleBar(layout)
        sb.setStyle('Single Box')
        sb.setLinkedMap(mi)
        sb.setNumberOfSegments(4)
        sb.setHeight(3)
        sb.setUnitLabel("m")
        sb.setFont(QFont("Arial", 7))
        sb.attemptSetSceneRect(QRectF(L, BT, 80, 12))
        layout.addLayoutItem(sb)

        # Echelle numerique
        sl = QgsLayoutItemLabel(layout)
        sl.setText("Echelle : 1/" + str(int(mi.scale())))
        sl.setFont(QFont("Arial", 8))
        sl.attemptSetSceneRect(QRectF(L, BT + 12, 80, 8))
        layout.addLayoutItem(sl)

        # Fleche Nord
        nl = QgsLayoutItemLabel(layout)
        nl.setText("N\n|\n|")
        nl.setFont(QFont("Arial", 14, QFont.Bold))
        nl.setHAlign(Qt.AlignHCenter)
        nl.attemptSetSceneRect(QRectF(R - 20, BT, 20, 28))
        layout.addLayoutItem(nl)

        # Legende
        leg = QgsLayoutItemLegend(layout)
        leg.setTitle("Legende")
        leg.setLinkedMap(mi)
        leg.setAutoUpdateModel(True)
        leg.setFrameEnabled(True)
        leg.setBackgroundEnabled(True)
        leg.setBackgroundColor(QColor(255, 255, 255, 220))
        leg.attemptSetSceneRect(QRectF(L + 85, BT, 70, 30))
        layout.addLayoutItem(leg)

        # Cartouche
        info_lines = [
            "AGENCE URBAINE DE CASABLANCA",
            "Note de Renseignements Urbanistiques",
            "",
        ]
        if data:
            info_lines.append(
                "Ref : " + str(data.get('statut_foncier', 'TF'))
                + " n " + str(data.get('numero_tf', ''))
            )
            info_lines.append("Commune : " + str(data.get('commune', '')))
            info_lines.append("Prefecture : " + str(data.get('prefecture', '')))
            info_lines.append("Petitionnaire : " + str(data.get('nom_petitionnaire', '')))
            info_lines.append("Date : " + str(data.get('date_demande', '')))
        info_lines.append("")
        info_lines.append("Projection : Lambert Zone 1 (EPSG:26191)")

        cart = QgsLayoutItemLabel(layout)
        cart.setText("\n".join(info_lines))
        cart.setFont(QFont("Arial", 7))
        cart.setFrameEnabled(True)
        cart.setBackgroundEnabled(True)
        cart.attemptSetSceneRect(QRectF(L, BT + 32, R - L, 38))
        layout.addLayoutItem(cart)

        return layout

    def _add_grid(self, map_item, extent):
        """Grille compatible toutes versions QGIS 3.x"""
        grid = QgsLayoutItemMapGrid("Grille", map_item)

        # Intervalle
        w = extent.width()
        if w > 10000:
            iv = 2000
        elif w > 5000:
            iv = 1000
        elif w > 2000:
            iv = 500
        elif w > 1000:
            iv = 200
        elif w > 500:
            iv = 100
        else:
            iv = 50

        grid.setIntervalX(iv)
        grid.setIntervalY(iv)

        # Style lignes
        try:
            grid.setStyle(QgsLayoutItemMapGrid.Solid)
        except Exception:
            pass

        try:
            grid.setGridLineWidth(0.15)
            grid.setGridLineColor(QColor(180, 180, 180, 150))
        except Exception:
            pass

        # Annotations
        grid.setAnnotationEnabled(True)

        try:
            grid.setAnnotationFont(QFont("Arial", 6))
        except Exception:
            pass

        try:
            grid.setAnnotationPrecision(0)
        except Exception:
            pass

        # Positions annotations - methode safe
        try:
            grid.setAnnotationPosition(
                QgsLayoutItemMapGrid.OutsideMapFrame,
                QgsLayoutItemMapGrid.Bottom
            )
        except Exception:
            pass

        try:
            grid.setAnnotationPosition(
                QgsLayoutItemMapGrid.OutsideMapFrame,
                QgsLayoutItemMapGrid.Left
            )
        except Exception:
            pass

        # Masquer haut et droite - METHODE COMPATIBLE
        # On utilise setAnnotationDisplay au lieu de setAnnotationPosition
        for border in [QgsLayoutItemMapGrid.Top, QgsLayoutItemMapGrid.Right]:
            hidden = False
            # Tentative 1 : HideAll
            if not hidden:
                try:
                    grid.setAnnotationDisplay(
                        QgsLayoutItemMapGrid.HideAll, border
                    )
                    hidden = True
                except Exception:
                    pass
            # Tentative 2 : valeur numerique 3
            if not hidden:
                try:
                    grid.setAnnotationDisplay(3, border)
                    hidden = True
                except Exception:
                    pass
            # Tentative 3 : LongitudeOnly/LatitudeOnly
            if not hidden:
                try:
                    if border == QgsLayoutItemMapGrid.Top:
                        grid.setAnnotationDisplay(
                            QgsLayoutItemMapGrid.LongitudeOnly, border
                        )
                    else:
                        grid.setAnnotationDisplay(
                            QgsLayoutItemMapGrid.LatitudeOnly, border
                        )
                    hidden = True
                except Exception:
                    pass
            # Si rien ne marche, on laisse les annotations partout

        # Direction
        try:
            grid.setAnnotationDirection(
                QgsLayoutItemMapGrid.Horizontal,
                QgsLayoutItemMapGrid.Bottom
            )
        except Exception:
            pass

        try:
            grid.setAnnotationDirection(
                QgsLayoutItemMapGrid.Vertical,
                QgsLayoutItemMapGrid.Left
            )
        except Exception:
            pass

        # Cadre tirets
        try:
            grid.setFrameStyle(QgsLayoutItemMapGrid.ExteriorTicks)
            grid.setFrameWidth(2)
        except Exception:
            pass

        map_item.grids().addGrid(grid)

    def _export(self, layout, path):
        exp = QgsLayoutExporter(layout)
        s = QgsLayoutExporter.ImageExportSettings()
        s.dpi = 200
        r = exp.exportToImage(path, s)
        if r == QgsLayoutExporter.Success:
            return path
        fb = path.replace('.png', '_canvas.png')
        self.iface.mapCanvas().saveAsImage(fb)
        return fb