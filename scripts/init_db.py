"""Étape 2 : création et alimentation de la base SQL (SQLite, 3 tables avec FK).

Schéma :
    documents (PK id)
      ├── maintenance_levels (FK doc_id -> documents.id)
      │     └── interventions (FK maintenance_level_id -> maintenance_levels.id)
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "agentic.db"

SCHEMA = """
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS interventions;
DROP TABLE IF EXISTS maintenance_levels;
DROP TABLE IF EXISTS documents;

CREATE TABLE documents (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    filename    TEXT NOT NULL UNIQUE,
    title       TEXT NOT NULL,
    publisher   TEXT NOT NULL,
    year        INTEGER,
    pages_count INTEGER
);

CREATE TABLE maintenance_levels (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    level         INTEGER NOT NULL CHECK (level BETWEEN 1 AND 5),
    name          TEXT NOT NULL,
    description   TEXT NOT NULL,
    typical_actor TEXT NOT NULL,
    doc_id        INTEGER NOT NULL,
    FOREIGN KEY (doc_id) REFERENCES documents(id)
);

CREATE TABLE interventions (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    code                 TEXT NOT NULL UNIQUE,
    label                TEXT NOT NULL,
    risk_category        TEXT NOT NULL,
    prevention_measures  TEXT NOT NULL,
    maintenance_level_id INTEGER NOT NULL,
    FOREIGN KEY (maintenance_level_id) REFERENCES maintenance_levels(id)
);
"""

DOCUMENTS = [
    ("TI-ED-4337.pdf", "TutoPrév' Accueil — Maintenance industrielle", "INRS", 2024, 24),
    ("ed123.pdf", "Fiche pratique de sécurité ED 123 — Niveaux de maintenance", "INRS", 2023, 5),
    ("ed129.pdf", "Fiche pratique de sécurité ED 129 — Étapes d'une intervention de maintenance", "INRS", 2023, 5),
]

LEVELS = [
    (1, "Niveau 1 — Maintenance de routine",
     "Opérations simples et courantes : nettoyage, lubrification, contrôle visuel, réglages accessibles sans démontage.",
     "Opérateur / utilisateur de l'équipement", 2),
    (2, "Niveau 2 — Maintenance mineure",
     "Petites réparations et remplacements d'éléments consommables (filtres, courroies, ampoules) sans intervention spécialisée.",
     "Technicien de maintenance", 2),
    (3, "Niveau 3 — Maintenance spécialisée",
     "Diagnostics et réparations nécessitant des compétences techniques avancées, outillages spécifiques et procédures dédiées.",
     "Technicien spécialisé / constructeur", 1),
    (4, "Niveau 4 — Maintenance complexe",
     "Interventions lourdes : remise en état, modifications, réparations structurelles sur l'équipement.",
     "Équipe technique / constructeur", 1),
    (5, "Niveau 5 — Maintenance stratégique",
     "Remise en cause de la conception, améliorations majeures, rénovation complète ou remplacement de l'équipement.",
     "Ingénierie / direction technique", 1),
]

INTERVENTIONS = [
    ("INT-CONSIGN", "Consignation / déconsignation d'une installation",
     "Risque électrique et mécanique",
     "Procédure LOTO : séparation, condamnation, identification, vérification d'absence de tension, mise à la terre.",
     2),
    ("INT-HAUTEUR", "Intervention en hauteur",
     "Risque de chute de hauteur",
     "Garde-corps, harnais antichute, ligne de vie, nacelle, formation et autorisation d'accès.",
     3),
    ("INT-PLAINPIED", "Déplacement en zone de plain-pied",
     "Risque de chute de plain-pied",
     "Rangement des zones, signalisation, revêtements antidérapants, éclairage suffisant, chaussures de sécurité.",
     1),
    ("INT-ELECTRIQUE", "Intervention sur équipement sous tension",
     "Risque électrique",
     "Habilitation électrique, EPI isolants, outillage isolé, consignation, respect des distances.",
     3),
    ("INT-MECANIQUE", "Démontage / remontage d'organes mécaniques",
     "Risque mécanique (écrasement, coupure)",
     "Blocage en position, EPI (gants, lunettes), outillage adapté, procédure de démontage constructeur.",
     2),
    ("INT-CHIMIQUE", "Remplacement de fluides et produits chimiques",
     "Risque chimique",
     "Fiche de données de sécurité, ventilation, EPI, stockage adapté, rétention.",
     4),
]

def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO documents (filename, title, publisher, year, pages_count) VALUES (?,?,?,?,?)",
        DOCUMENTS,
    )
    cur.executemany(
        "INSERT INTO maintenance_levels (level, name, description, typical_actor, doc_id) VALUES (?,?,?,?,?)",
        LEVELS,
    )
    cur.executemany(
        "INSERT INTO interventions (code, label, risk_category, prevention_measures, maintenance_level_id) VALUES (?,?,?,?,?)",
        INTERVENTIONS,
    )
    conn.commit()

    # Vérification
    for table in ("documents", "maintenance_levels", "interventions"):
        n = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table:<22} : {n} lignes")
    conn.close()
    print(f"\n✅ Base créée : {DB_PATH}")

if __name__ == "__main__":
    main()
