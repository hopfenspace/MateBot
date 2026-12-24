"""
MateBot extra schemas

This module contains the special schemas for updates and the status.
"""

import time
import datetime
from typing import Annotated, List, Optional

import pydantic

from . import types


class Versions(pydantic.BaseModel):
    class Version(pydantic.BaseModel):
        version: types.PositiveInt
        prefix: Annotated[types.String, pydantic.Field(min_length=2)]

    latest: types.PositiveInt
    versions: List[Version]


class VersionInfo(pydantic.BaseModel):
    major: types.NonNegativeInt
    minor: types.NonNegativeInt
    micro: types.NonNegativeInt


class Callback(pydantic.BaseModel):
    id: types.NonNegativeInt
    url: Annotated[types.HttpUrl, pydantic.Field(max_length=255)]
    application_id: Optional[types.NonNegativeInt] = None


class CallbackCreation(pydantic.BaseModel):
    url: Annotated[types.HttpUrl, pydantic.Field(max_length=255)]
    application_id: Optional[types.NonNegativeInt] = None
    shared_secret: Optional[types.ShortString] = None
