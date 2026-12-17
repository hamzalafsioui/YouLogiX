from typing import Annotated

from pydantic import AfterValidator, EmailStr, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=255)]

# Moroccan numbers: 0612345678 or +212612345678
PhoneMa = Annotated[
    str,
    StringConstraints(strip_whitespace=True, pattern=r"^(?:\+212|0)[5-7]\d{8}$"),
    Field(examples=["0612345678"]),
]

# Email normalised to lower case (avoids "A@x.ma" vs "a@x.ma" duplicates)
Email = Annotated[EmailStr, AfterValidator(str.lower)]