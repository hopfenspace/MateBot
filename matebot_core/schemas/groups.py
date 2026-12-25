"""
MateBot schemas for group actions

This module contains schemas for refunds
and its votes as well as communisms.
"""

import enum
from typing import List, Optional

import pydantic

from . import types
from .bases import MultiTransaction as _MultiTransaction, Transaction as _Transaction, User as _User


class Vote(pydantic.BaseModel):
    id: types.NonNegativeInt
    user_id: types.NonNegativeInt
    user_name: types.ShortString
    ballot_id: types.NonNegativeInt
    vote: bool
    modified: types.NonNegativeInt


class VoteCreation(pydantic.BaseModel):
    user: types.UserSpec
    ballot_id: types.NonNegativeInt
    vote: bool


class Ballot(pydantic.BaseModel):
    id: types.NonNegativeInt
    modified: types.NonNegativeInt
    votes: List[Vote]


@enum.unique
class PollVariant(str, enum.Enum):
    GET_INTERNAL = "get_internal"
    LOOSE_INTERNAL = "loose_internal"
    GET_PERMISSION = "get_permission"
    LOOSE_PERMISSION = "loose_permission"


class Poll(pydantic.BaseModel):
    id: types.NonNegativeInt
    active: bool
    accepted: Optional[bool] = None
    variant: PollVariant
    user: _User
    creator_id: types.NonNegativeInt
    ballot_id: types.NonNegativeInt
    votes: List[Vote]
    created: types.NonNegativeInt
    modified: types.NonNegativeInt


class PollCreation(pydantic.BaseModel):
    user: types.UserSpec
    issuer: types.UserSpec
    variant: PollVariant


class PollVoteResponse(pydantic.BaseModel):
    poll: Poll
    vote: Vote


class Refund(pydantic.BaseModel):
    id: types.NonNegativeInt
    amount: types.PositiveInt
    description: types.ShortString
    creator: _User
    active: bool
    allowed: Optional[bool] = None
    ballot_id: types.NonNegativeInt
    votes: List[Vote]
    transaction: Optional[_Transaction] = None
    created: Optional[types.NonNegativeInt] = None
    modified: Optional[types.NonNegativeInt] = None


class RefundCreation(pydantic.BaseModel):
    amount: types.PositiveInt
    description: types.ShortString
    creator: types.UserSpec


class RefundVoteResponse(pydantic.BaseModel):
    refund: Refund
    vote: Vote


class CommunismUserBinding(pydantic.BaseModel):
    user_id: types.NonNegativeInt
    user_name: types.ShortString
    quantity: types.NonNegativeInt


class Communism(pydantic.BaseModel):
    id: types.NonNegativeInt
    amount: types.PositiveInt
    description: types.ShortString
    creator_id: types.NonNegativeInt
    active: bool
    created: types.NonNegativeInt
    modified: types.NonNegativeInt
    participants: List[CommunismUserBinding]
    multi_transaction: Optional[_MultiTransaction] = None


class CommunismCreation(pydantic.BaseModel):
    amount: types.PositiveInt
    description: types.ShortString
    creator: types.UserSpec


class CommunismParticipationUpdate(pydantic.BaseModel):
    id: types.NonNegativeInt
    user: types.UserSpec


class CommunismUser(pydantic.BaseModel):
    communism: Communism
    user: _User
    quantity: types.NonNegativeInt
