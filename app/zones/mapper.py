from collections.abc import Sequence

from app.core.pagination import Page, PaginationParams,build_page
from app.zones.models import Zone
from app.zones.schemas import ZoneOut

def to_zone_out(zone:Zone) -> ZoneOut:
    return ZoneOut(id=zone.id,nom=zone.nom,code_postal=zone.code_postal)

def to_zone_page(
        zones:Sequence[Zone],total:int,params:PaginationParams
) -> Page[ZoneOut]:
    return build_page([to_zone_out(z) for z in zones],total,params)