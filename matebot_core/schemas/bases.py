"""
MateBot schemas for the base system

This module contains schemas for users, their aliases,
applications and the transactions between the users as
well as the schemas needed for managing and consuming goods.
"""

from typing import Annotated, List, Optional

import pydantic

from . import types


class IdBody(pydantic.BaseModel):
    id: types.NonNegativeInt


class IssuerIdBody(pydantic.BaseModel):
    id: types.NonNegativeInt
    issuer: types.UserSpec


class Token(pydantic.BaseModel):
    access_token: types.String
    token_type: types.String


class Alias(pydantic.BaseModel):
    id: types.NonNegativeInt
    user_id: types.NonNegativeInt
    application_id: types.NonNegativeInt
    username: types.ShortString
    confirmed: bool


class AliasCreation(pydantic.BaseModel):
    user_id: types.NonNegativeInt
    application_id: types.NonNegativeInt
    username: types.ShortString
    confirmed: bool = False


class AliasDeletion(pydantic.BaseModel):
    user_id: types.NonNegativeInt
    aliases: List[Alias]


class Application(pydantic.BaseModel):
    id: types.NonNegativeInt
    name: types.ShortString
    created: types.NonNegativeInt


class User(pydantic.BaseModel):
    id: types.NonNegativeInt
    balance: types.Integer
    name: types.ShortString
    permission: bool
    active: bool
    external: bool
    voucher_id: Optional[types.NonNegativeInt] = None
    aliases: List[Alias]
    created: types.NonNegativeInt
    modified: types.NonNegativeInt


class UserCreation(pydantic.BaseModel):
    name: types.ShortString


class UserPrivilegeDrop(pydantic.BaseModel):
    user: types.UserSpec
    issuer: Optional[types.UserSpec] = None


class UsernameUpdateRequest(pydantic.BaseModel):
    name: types.ShortString
    issuer: types.UserSpec


class Transaction(pydantic.BaseModel):
    id: types.NonNegativeInt
    sender: User
    receiver: User
    amount: types.NonNegativeInt
    reason: Optional[types.ShortString] = None
    multi_transaction_id: Optional[types.NonNegativeInt] = None
    timestamp: types.NonNegativeInt


class TransactionCreation(pydantic.BaseModel):
    sender: types.UserSpec
    receiver: types.UserSpec
    amount: types.PositiveInt
    reason: types.ShortString


class MultiTransaction(pydantic.BaseModel):
    id: types.NonNegativeInt
    base_amount: types.NonNegativeInt
    total_amount: types.NonNegativeInt
    transactions: List[Transaction]
    timestamp: types.NonNegativeInt


class Consumable(pydantic.BaseModel):
    name: types.ShortString
    description: types.ShortString
    price: types.PositiveInt
    emoji: Annotated[types.String, pydantic.Field(max_length=2)]


class Consumption(pydantic.BaseModel):
    user: types.UserSpec
    amount: types.PositiveInt
    consumable: types.ShortString


class VoucherUpdateResponse(pydantic.BaseModel):
    debtor: User
    voucher: Optional[User] = None
    transaction: Optional[Transaction] = None


class VoucherUpdateRequest(pydantic.BaseModel):
    debtor: types.UserSpec
    voucher: Optional[types.UserSpec] = None
    issuer: types.UserSpec
