"""
MateBot core database models
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean, DateTime, Enum, Integer, String,
    CheckConstraint, FetchedValue, ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import Mapped, backref, mapped_column, relationship
from sqlalchemy.sql import func

from .database import Base
from .. import schemas


class User(Base):
    """
    Model representing one end-user of the MateBot via some client application
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    balance: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    """Globally unique name of the user for cross-application display purposes"""
    permission: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    """Flag indicating whether the user is allowed to take part in ballots"""
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    """Flag indicating a disabled user (treated as 'deleted'), since user models won't be removed"""
    special: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, default=None, unique=True)
    """Unique flag determining the special community user in the set of users"""
    external: Mapped[bool] = mapped_column(Boolean, nullable=False)
    voucher_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    created: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())
    modified: Mapped[Optional[datetime]] = mapped_column(
        DateTime, server_onupdate=FetchedValue(), server_default=func.now(), onupdate=func.now()
    )

    aliases: Mapped[List["Alias"]] = relationship("Alias", cascade="all,delete", backref="user")
    vouching_for: Mapped[List["User"]] = relationship("User", backref=backref("voucher_user", remote_side=[id]))

    __table_args__ = (
        CheckConstraint("special != false"),
    )

    @property
    def schema(self) -> schemas.User:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.User(
            id=self.id,
            balance=self.balance,
            name=self.name,
            permission=self.permission,
            active=self.active,
            external=self.external,
            voucher_id=self.voucher_id,
            aliases=[alias.schema for alias in self.aliases],
            created=self.created.timestamp(),
            modified=self.modified.timestamp()
        )

    def __repr__(self) -> str:
        return f"User(id={self.id}, balance={self.balance}, name={self.name}, aliases={self.aliases})"


class Application(Base):
    """
    Model representing a front-end (client) application to this backend service
    """

    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())

    callbacks: Mapped[List["Callback"]] = relationship("Callback", back_populates="app", cascade="all,delete")

    @property
    def schema(self) -> schemas.Application:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.Application(
            id=self.id,
            name=self.name,
            created=self.created.timestamp()
        )

    def __repr__(self) -> str:
        return f"Application(id={self.id}, name={self.name})"


class Alias(Base):
    """
    Model representing a unique user reference in a given application
    """

    __tablename__ = "aliases"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("applications.id", ondelete="CASCADE"), nullable=False
    )
    username: Mapped[str] = mapped_column(String(255), nullable=False)
    """User's unique username in the client application (may also be a user ID)"""
    confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    """Flag indicating whether the alias was confirmed by the user via another application"""

    application: Mapped[Application] = relationship("Application", foreign_keys=[application_id])

    __table_args__ = (
        UniqueConstraint("application_id", "username", name="single_username_per_app"),
    )

    @property
    def schema(self) -> schemas.Alias:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.Alias(
            id=self.id,
            user_id=self.user_id,
            application_id=self.application_id,
            username=self.username,
            confirmed=self.confirmed
        )

    def __repr__(self) -> str:
        return "Alias(id={}, user_id={}, application_id={}, username={})".format(
            self.id, self.user_id, self.application_id, self.username
        )


class Transaction(Base):
    """
    Model representing a single transaction record between exactly two users
    """

    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    sender_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    receiver_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    """Reason for the transaction which may be used as its description"""
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    multi_transaction_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("multi_transactions.id"), nullable=True, default=None
    )

    sender: Mapped[User] = relationship("User", foreign_keys=[sender_id])
    receiver: Mapped[User] = relationship("User", foreign_keys=[receiver_id])
    multi_transaction: Mapped[Optional["MultiTransaction"]] = relationship("MultiTransaction", backref="transactions")

    __table_args__ = (
        CheckConstraint("amount > 0"),
        CheckConstraint("sender_id != receiver_id")
    )

    @property
    def schema(self) -> schemas.Transaction:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.Transaction(
            id=self.id,
            sender=self.sender.schema,
            receiver=self.receiver.schema,
            amount=self.amount,
            reason=self.reason,
            multi_transaction_id=self.multi_transaction_id,
            timestamp=self.timestamp.timestamp()
        )

    def __repr__(self) -> str:
        return "Transaction(id={}, sender_id={}, receiver_id={}, amount={})".format(
            self.id, self.sender_id, self.receiver_id, self.amount
        )


class MultiTransaction(Base):
    """
    Model representing a series of transactions that are tied together via a group operation (e.g. communism)
    """

    __tablename__ = "multi_transactions"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    base_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    registered: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    @property
    def schema(self) -> schemas.MultiTransaction:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.MultiTransaction(
            id=self.id,
            base_amount=self.base_amount,
            total_amount=sum(t.amount for t in self.transactions),
            transactions=list(map(lambda x: x.schema, self.transactions)),
            timestamp=self.registered.timestamp()
        )

    def __repr__(self) -> str:
        return "MultiTransaction(id={}, base_amount={})".format(
            self.id, self.base_amount
        )


class Refund(Base):
    """
    Model representing a refund request which allows individual users to receive money from the community
    """

    __tablename__ = "refunds"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    modified: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    creator_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    ballot_id: Mapped[int] = mapped_column(Integer, ForeignKey("ballots.id"), nullable=False)
    transaction_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("transactions.id"), nullable=True)

    creator: Mapped[User] = relationship("User", backref="refunds")
    ballot: Mapped["Ballot"] = relationship("Ballot", backref="refunds")
    transaction: Mapped[Optional[Transaction]] = relationship("Transaction")

    __table_args__ = (
        CheckConstraint("amount > 0"),
    )

    @property
    def schema(self) -> schemas.Refund:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.Refund(
            id=self.id,
            amount=self.amount,
            description=self.description,
            creator=self.creator.schema,
            active=self.active,
            allowed=None if self.active else self.transaction is not None,
            ballot_id=self.ballot_id,
            votes=[vote.schema for vote in self.ballot.votes],
            transaction=self.transaction and self.transaction.schema,
            created=self.created.timestamp(),
            modified=self.modified.timestamp()
        )

    def __repr__(self) -> str:
        return "Refund(id={}, creator={}, amount={}, description={})".format(
            self.id, self.creator, self.amount, self.description
        )


class Poll(Base):
    """
    Model representing a membership request poll to allow external users to be promoted to internals
    """

    __tablename__ = "polls"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    accepted: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, default=None)
    """Flag indicating whether the membership poll was accepted by the community"""
    variant: Mapped[schemas.PollVariant] = mapped_column(Enum(schemas.PollVariant), nullable=False, default=None)
    """Enum indicating the type of poll (one of get/loose internal/permission)"""
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    creator_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    ballot_id: Mapped[int] = mapped_column(Integer, ForeignKey("ballots.id"), nullable=False)
    created: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    modified: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    user: Mapped[User] = relationship("User", backref="polls", foreign_keys=[user_id])
    creator: Mapped[User] = relationship("User", foreign_keys=[creator_id])
    ballot: Mapped["Ballot"] = relationship("Ballot", backref="polls")

    @property
    def schema(self) -> schemas.Poll:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.Poll(
            id=self.id,
            active=self.active,
            accepted=self.accepted,
            variant=self.variant,
            created=self.created.timestamp(),
            modified=self.modified.timestamp(),
            user=self.user.schema,
            creator_id=self.creator_id,
            ballot_id=self.ballot_id,
            votes=[v.schema for v in self.ballot.votes]
        )

    def __repr__(self) -> str:
        return "Poll(id={}, user={})".format(self.id, self.user)


class Ballot(Base):
    """
    Model representing a ballot with one vote per user (used by polls and refunds)
    """

    __tablename__ = "ballots"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    modified: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    @property
    def result(self) -> int:
        """
        Convenience property returning the sum of all votes (= result of the ballot)
        """

        return -len(self.votes) + 2 * sum(v.vote for v in self.votes)

    @property
    def schema(self) -> schemas.Ballot:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.Ballot(
            id=self.id,
            modified=self.modified.timestamp(),
            votes=[v.schema for v in self.votes]
        )

    def __repr__(self) -> str:
        return "Ballot(id={})".format(self.id)


class Vote(Base):
    """
    Model representing a unique vote in a ballot (with at most one vote per user)
    """

    __tablename__ = "votes"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    vote: Mapped[bool] = mapped_column(Boolean, nullable=False)
    ballot_id: Mapped[int] = mapped_column(Integer, ForeignKey("ballots.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    modified: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    ballot: Mapped[Ballot] = relationship("Ballot", backref="votes")
    user: Mapped[User] = relationship("User", backref="votes")

    __table_args__ = (
        UniqueConstraint("user_id", "ballot_id", name="single_vote_per_user"),
    )

    @property
    def schema(self) -> schemas.Vote:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.Vote(
            id=self.id,
            user_id=self.user_id,
            user_name=self.user.name,
            ballot_id=self.ballot_id,
            vote=self.vote,
            modified=self.modified.timestamp()
        )

    def __repr__(self) -> str:
        return "Vote(id={}, ballot_id={}, user_id={}, vote={})".format(
            self.id, self.ballot_id, self.user_id, self.vote
        )


class Communism(Base):
    """
    Model representing a collective payment, where multiple users pay fractions of a total amount
    """

    __tablename__ = "communisms"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    created: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    modified: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
    creator_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    multi_transaction_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("multi_transactions.id"), nullable=True, default=None
    )

    creator: Mapped[User] = relationship("User")
    participants: Mapped[List["CommunismUsers"]] = relationship(
        "CommunismUsers", cascade="all,delete", backref="communism"
    )
    multi_transaction: Mapped[Optional[MultiTransaction]] = relationship("MultiTransaction")

    __table_args__ = (
        CheckConstraint("amount >= 1"),
    )

    @property
    def schema(self) -> schemas.Communism:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.Communism(
            id=self.id,
            amount=self.amount,
            description=self.description,
            creator_id=self.creator_id,
            active=self.active,
            created=self.created.timestamp(),
            modified=self.modified.timestamp(),
            participants=[
                schemas.CommunismUserBinding(user_id=p.user_id, user_name=p.user.name, quantity=p.quantity)
                for p in self.participants
            ],
            multi_transaction=self.multi_transaction and self.multi_transaction.schema
        )

    def __repr__(self) -> str:
        return f"Communism(id={self.id}, amount={self.amount}, creator={self.creator})"


class CommunismUsers(Base):
    """
    Model representing a user that participates in one communism
    """

    __tablename__ = "communisms_users"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    communism_id: Mapped[int] = mapped_column(Integer, ForeignKey("communisms.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    """Number of times a user joined the communism, since users may decide to pay more than others"""

    user: Mapped[User] = relationship("User", backref="communisms")

    __table_args = (
        CheckConstraint("quantity >= 0"),
        UniqueConstraint("user_id", "communism_id", name="single_user_per_communism"),
    )

    @property
    def schema(self) -> schemas.CommunismUser:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.CommunismUser(
            communism=self.communism.schema,
            user=self.user.schema,
            quantity=self.quantity
        )

    def __repr__(self) -> str:
        return f"CommunismUsers(id={self.id}, user={self.user}, quantity={self.quantity})"


class Callback(Base):
    """
    Model representing a callback path to notify a client application about certain updates
    """

    __tablename__ = "callbacks"

    id: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True, autoincrement=True, unique=True)
    url: Mapped[str] = mapped_column(String(255), unique=False, nullable=False)
    """Callback URL used to notify the client application"""
    application_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("applications.id", ondelete="CASCADE"), nullable=True, unique=True
    )
    shared_secret: Mapped[Optional[str]] = mapped_column(String(2047), nullable=True)
    """Shared secret directly used in the HTTP Authorization header using the 'Bearer' scheme"""

    app: Mapped[Optional[Application]] = relationship("Application", back_populates="callbacks")

    @property
    def schema(self) -> schemas.Callback:
        """
        Pydantic schema representation of the database model that can be sent to clients
        """

        return schemas.Callback(
            id=self.id,
            url=self.url,
            application_id=self.application_id
        )

    def __repr__(self) -> str:
        return f"Callback(id={self.id}, url={self.url}, application_id={self.application_id})"


# Asserting that every database model has a `schema` attribute
assert not any(True for mapper in Base.registry.mappers if not hasattr(mapper.class_, "schema"))
