from typing import ClassVar

from pydantic import BaseModel, model_validator


class PartialUpdateSchema(BaseModel):
    """Base class for PUT bodies where every field is optional.

    A field that is explicitly sent as null is rejected (422), unless it is
    listed in `nullable_fields`.
    """

    nullable_fields: ClassVar[set[str]] = set()

    @model_validator(mode="after")
    def reject_explicit_null(self) -> "PartialUpdateSchema":
        for field in self.model_fields_set:
            if getattr(self, field) is None and field not in self.nullable_fields:
                raise ValueError(f"field: '{field}' must not be null")
        return self