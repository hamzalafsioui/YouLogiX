import enum

class StatutColis(str,enum.Enum):
    CREE = "cree",
    COLLECTE = "collect",
    EN_STOCK = "en_stock",
    EN_TRANSIT = "en_transit",
    LIVRE = "livre"

class PrioriteColis(str,enum.Enum):
    NORMAL = "normale",
    URGENTE = "urgente"