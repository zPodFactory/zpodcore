from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import EmailStr
from sqlmodel import AutoString, Field, Relationship

from zpodcommon.models.model_base import ModelBase

if TYPE_CHECKING:
    from .endpoint_models import EndpointPermission
    from .permission_group_models import PermissionGroup
    from .zpod_models import ZpodPermission

from .mixins import CommonDatesMixin


class User(CommonDatesMixin, ModelBase, table=True):
    __tablename__ = "users"

    id: int | None = Field(
        default=None,
        primary_key=True,
        nullable=False,
    )
    username: str = Field(
        default=...,
        unique=True,
        index=True,
        nullable=False,
    )
    email: EmailStr = Field(
        default=...,
        unique=True,
        index=True,
        nullable=False,
        sa_type=AutoString,
    )
    description: str = Field(
        default="",
        nullable=False,
    )
    api_token: str = Field(
        default="",
        index=True,
        nullable=False,
    )
    ssh_key: str = Field(
        default="",
        nullable=False,
    )
    last_connection_date: datetime = Field(
        default=None,
        nullable=True,
    )
    superadmin: bool = Field(
        default=False,
        nullable=False,
    )
    status: str = Field(
        default=...,
        nullable=False,
    )
    # zPods this user may own at once: None follows ff_max_zpods_per_user, 0 is no
    # limit (superadmins have none either)
    max_zpods: int | None = Field(
        default=None,
        nullable=True,
    )

    zpod_permissions: list["ZpodPermission"] = Relationship(
        back_populates="users",
        sa_relationship_kwargs={
            "secondary": "zpod_permission_user_link",
        },
    )
    endpoint_permissions: list["EndpointPermission"] = Relationship(
        back_populates="users",
        sa_relationship_kwargs={
            "secondary": "endpoint_permission_user_link",
        },
    )
    permission_groups: list["PermissionGroup"] = Relationship(
        back_populates="users",
        sa_relationship_kwargs={
            "secondary": "permission_group_user_link",
        },
    )
