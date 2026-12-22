import enum


class RoleUtilisateur(str, enum.Enum):
    GESTIONNAIRE = "GESTIONNAIRE"
    LIVREUR = "LIVREUR"
    CLIENT_EXPEDITEUR = "CLIENT_EXPEDITEUR"
