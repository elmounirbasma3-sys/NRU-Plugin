# NRU Generator - Plugin QGIS

## Description

Ce projet a été réalisé dans le cadre du cours **GIS Programming (2025/2026)** à l'**EHTP** (École Hassania des Travaux Publics, Casablanca — Maroc), sous l'encadrement du **Prof. FADIL**.

Il s'agit du **Mini-Projet N°2 (Application PyQGIS)** dont l'objectif est de développer un plugin QGIS conforme au cadre réglementaire marocain en matière d'urbanisme.

NRU Generator est un plugin QGIS développé en Python (PyQGIS) permettant d'automatiser la génération de la Note de Renseignements Urbanistiques (NRU) à partir des données SIG d'urbanisme de Casablanca.

Le plugin analyse la position d'une parcelle par rapport aux documents d'urbanisme et produit automatiquement un document Word contenant les informations urbanistiques ainsi qu'un plan de situation.

## Fonctionnalités

* Saisie des informations du demandeur.
* Saisie manuelle des coordonnées X/Y de la parcelle, ou import des coordonnées depuis un fichier texte, ou import d'une parcelle depuis un fichier Shapefile.
* Analyse spatiale de la parcelle par rapport aux documents d'urbanisme.
* Détermination automatique du modèle NRU à générer :
  * NRU-1 : Parcelle entièrement à l'intérieur du document d'urbanisme.
  * NRU-2 : Parcelle partiellement incluse dans le document d'urbanisme.
  * NRU-3 : Parcelle totalement à l'extérieur du document d'urbanisme.
* Génération automatique d'un document Word (.docx).
* Export d'un plan de situation avec les éléments cartographiques nécessaires.

## Structure du projet
```
NRU_Plugin/

├── **init**.py

├── metadata.txt

├── nru_plugin.py

├── nru_dialog.py

├── nru_dialog.ui

├── resources.py

├── logic/

│   ├── **init**.py

│   ├── spatial_analysis.py

│   ├── nru_generator.py

│   └── map_export.py

└── icons/
  
    └── icon.png
```

## Données utilisées

Le plugin utilise la base de données :

* casa_urba.gpkg

Contenant notamment :

* Les communes
* Les équipements
* Les espaces verts
* Les limites des documents d'urbanisme
* Les couches de zonage

## Prérequis

* QGIS 3.x
* Python 3.x
* PyQGIS
* python-docx

Installation de python-docx :

```bash
pip install python-docx
```

## Installation

Copier le dossier `NRU_Plugin` dans :

```text
C:\Users\<Utilisateur>\AppData\Roaming\QGIS\QGIS3\profiles\default\python\plugins\
```

Ouvrir QGIS.

OU :
 Activer le plugin depuis :

```text
Extensions → Installer/Gérer les extensions
```

4. Cocher **NRU Generator**.

## Utilisation

1. Charger le Geopackage `casa_urba.gpkg`.
2. Ouvrir le plugin.
3. Renseigner les informations du demandeur.
4. Choisir le mode de localisation de la parcelle :
   * Coordonnées manuelles
   * Fichier texte
   * Shapefile
5. Lancer la génération de la NRU.
6. Le document Word et le plan de situation sont générés automatiquement.

## Résultat attendu

Le plugin produit :

* Un document Word (.docx)
* Un plan de situation cartographique
* Les informations urbanistiques correspondant à la parcelle analysée

## Auteur

EL MOUNIR Basma 
BAAIM Fatiha 

Encadrant : M. Fadil

## Licence

Projet académique réalisé dans le cadre du module GIS Programming.
