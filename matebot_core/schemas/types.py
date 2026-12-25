"""
Special field types used by the schemas

The types for integers and strings convert numbers and strings into each other
as long as this is possible, since clients of the API as well as existing
configuration files may rely on it, but pydantic doesn't do it on its own.
"""

import re
from typing import Annotated, Any, Union

import pydantic
from pydantic_core import PydanticCustomError, PydanticKnownError


_HTTP_URL_PATTERN = re.compile(r"https?://[^\s/?#\\][^\s#]*(#[^\s#]+)?", re.IGNORECASE)
_http_url_adapter = pydantic.TypeAdapter(pydantic.AnyHttpUrl)


def _convert_to_int(value: Any) -> Any:
    if isinstance(value, (float, str)):
        try:
            return int(value)
        except (OverflowError, ValueError):
            raise PydanticKnownError("int_parsing") from None
    return value


def _convert_to_str(value: Any) -> Any:
    return str(value) if isinstance(value, (int, float)) else value


def _check_url(value: str) -> str:
    # The value is returned as is, since clients shouldn't get back another URL (e.g. with an added trailing slash)
    try:
        _http_url_adapter.validate_python(value)
    except pydantic.ValidationError as exc:
        error = exc.errors()[0]
        raise PydanticCustomError(error["type"], error["msg"]) from None
    if not _HTTP_URL_PATTERN.fullmatch(value):
        raise PydanticKnownError("url_parsing", {"error": "invalid characters or missing slashes"})
    return value


Integer = Annotated[int, pydantic.BeforeValidator(_convert_to_int)]
NonNegativeInt = Annotated[pydantic.NonNegativeInt, pydantic.BeforeValidator(_convert_to_int)]
PositiveInt = Annotated[pydantic.PositiveInt, pydantic.BeforeValidator(_convert_to_int)]

String = Annotated[str, pydantic.BeforeValidator(_convert_to_str)]
ShortString = Annotated[str, pydantic.Field(max_length=255), pydantic.BeforeValidator(_convert_to_str)]

HttpUrl = Annotated[
    str,
    pydantic.StringConstraints(strip_whitespace=True, min_length=1),
    pydantic.AfterValidator(_check_url),
    pydantic.Field(json_schema_extra={"format": "uri"})
]

UserSpec = Annotated[
    Union[Annotated[NonNegativeInt, pydantic.Tag("int")], Annotated[ShortString, pydantic.Tag("str")]],
    pydantic.Field(union_mode="left_to_right")
]
