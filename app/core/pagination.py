import enum
import math
from dataclasses import dataclass
from typing import Generic,TypeVar

from fastapi import Query
from pydantic import BaseModel

T = TypeVar("T")

class SortOrder(str,enum.Enum):
    ASC = "asc"
    DESC = "desc"

@dataclass(frozen=True)
class PaginationParams:
    page:int
    size:int

    @property
    def offset(self)->int:
        return (self.page-1) * self.size

def get_pagination(
        page:int = Query(1,ge=1,description="Number of the page (from 1)"),
        size:int = Query(20,ge=1,le=100,description="elemenets per page (max 100)")
        )->PaginationParams:

    return PaginationParams(page=page,size=size)


class Page(BaseModel,Generic[T]):
    items:list[T]
    total:int
    page:int
    size:int
    pages:int

def build_page(
        items:list[T],
        total:int,
        params:PaginationParams
) -> "Page[T]":

    return Page[T](
        items=items,
        total=total,
        page = params.page,
        size = params.size,
        pages=math.ceil(total/params.size) if total else 0,
    )

    

