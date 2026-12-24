"""
Special schemas for the configuration file and its properties
"""

from typing import Dict, List, Optional, Union

import pydantic

from . import types
from .bases import Consumable


class GeneralConfig(pydantic.BaseModel):
    min_refund_approves: types.PositiveInt = 2
    min_refund_disapproves: types.PositiveInt = 2
    min_membership_approves: types.PositiveInt = 2
    min_membership_disapproves: types.PositiveInt = 2
    max_parallel_debtors: types.PositiveInt = 10
    max_simultaneous_consumption: pydantic.conint(gt=2) = 100
    max_transaction_amount: pydantic.conint(gt=100) = 50000


class ServerConfig(pydantic.BaseModel):
    allow_weak_insecure_password_hashes: bool = False
    host: types.String = "127.0.0.1"
    port: pydantic.conint(gt=0, lt=65536) = 8000
    public_base_url: Optional[types.HttpUrl] = None


class DatabaseConfig(pydantic.BaseModel):
    connection: types.String = "sqlite://"
    debug_sql: bool = False


class LoggingConfig(pydantic.BaseModel):
    version: pydantic.conint(ge=1, le=1) = 1
    disable_existing_loggers: bool = False
    incremental: bool = False
    filters: Dict[str, Dict[str, Union[types.String, list]]] = {
        "multipart_no_debug": {
            "()": "matebot_core.misc.logger.NoDebugFilter",
            "name": "multipart.multipart"
        }
    }
    formatters: Dict[str, Dict[str, types.String]] = {
        "default": {
            "style": "{",
            "format": "{asctime}: MateBot {process}: [{levelname}] {name}: {message}",
            "datefmt": "%d.%m.%Y %H:%M:%S"
        },
        "file": {
            "style": "{",
            "format": "{asctime} ({process}): [{levelname}] {name}: {message}",
            "datefmt": "%d.%m.%Y %H:%M"
        },
        "access": {
            "()": "uvicorn.logging.AccessFormatter",
            "fmt": "%(asctime)s %(client_addr)s - \"%(request_line)s\" %(status_code)s"
        }
    }
    loggers: Dict[str, dict] = {}
    handlers: Dict[str, Dict[str, Union[types.String, list]]] = {
        "default": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "default"
        },
        "file": {
            "level": "DEBUG",
            "class": "logging.FileHandler",
            "filename": "./matebot.log",
            "formatter": "file"
        },
        "access": {
            "level": "INFO",
            "class": "logging.FileHandler",
            "filename": "./access.log",
            "formatter": "access"
        }
    }
    root: dict = {
        "level": "INFO",
        "handlers": ["default", "file"]
    }


class CoreConfig(pydantic.BaseModel):
    general: GeneralConfig
    server: ServerConfig
    consumables: List[Consumable] = []
    database: DatabaseConfig
    logging: LoggingConfig

    @pydantic.field_validator("consumables")
    @classmethod
    def enforce_consumable_constraints(cls, value: List[Consumable]) -> List[Consumable]:
        if len({v.name.lower() for v in value}) != len(value):
            raise ValueError("Field 'name' must be unique")
        return value
