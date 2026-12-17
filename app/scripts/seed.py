import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.core.registery
from app.clients.models import ClientExpediteur
from app.core.database import SessionLocal
from app.core.logging import setup_logging
from app.destinataires.models import Destinataire
from app.zones.models import Zone
from app.livreurs.models import Livreur

logger = logging.getLogger("seed")

ZONES = [
    ("Casablanca Centre", "20000"),
    ("Rabat Agdal", "10000"),
    ("Marrakech Gueliz", "40000"),
    ("Tanger Centre", "90000"),
    ("Fes Centre", "30000"),
    ("Agadir Centre", "80000"),
]

LIVREURS = [
    ("Alaoui", "Youssef", "0600000001", "Moto", "Casablanca Centre"),
    ("Bennani", "Sara", "0600000002", "Camionnette", "Rabat Agdal"),
    ("Chraibi", "Omar", "0600000003", "Moto", "Marrakech Gueliz"),
    ("Idrissi", "Khadija", "0600000004", "Voiture", "Tanger Centre"),
]

def seed_zones(db:Session) -> dict[str,Zone]:
    zones:dict[str,Zone] = {}

    for nom,code in ZONES:
        zone = db.scalar(select(Zone).where(Zone.nom == nom))
        if zone is None:
            zone =  Zone(nom=nom,code_postal = code)
            db.add(zone)
            logger.info("Zone Added: %s",nom)
        zones[nom] = zone
    db.flush()
    return zones

def seed_livreurs(db:Session,zones:dict[str,Zone]) -> None:
    for nom,prenom,tel,vehicule,zone_nom in LIVREURS:
        if db.scalar(select(Livreur).where(Livreur.telephone==tel)) is None:
            db.add(Livreur(
                nom=nom,
                prenom=prenom,
                telephone=tel,
                vehicule=vehicule,
                zone_assignee_id=zones[zone_nom].id,
            ))

            logger.info("Livreur added: %s %s",prenom,nom)



def seed_contacts(db: Session) -> None:
    if db.scalar(select(ClientExpediteur).where(
            ClientExpediteur.email == "client.test@youexpress.ma")) is None:
        db.add(ClientExpediteur(nom="Test", prenom="Client",
                                email="client.test@youexpress.ma",
                                telephone="0611111111",
                                address="12 rue Hassan II, Casablanca"))
    if db.scalar(select(Destinataire).where(
            Destinataire.telephone == "0622222222")) is None:
        db.add(Destinataire(nom="Test", prenom="Destinataire",
                            email="dest.test@example.com",
                            telephone="0622222222"))


def main() -> None:
    setup_logging("INFO")
    with SessionLocal() as db:
        zones = seed_zones(db)
        seed_livreurs(db,zones)
        seed_contacts(db)
        db.commit()

    logger.info("Seed Done")


if __name__ == "__main__":
    main()
