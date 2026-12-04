from fastapi import HTTPException, status
from sqlalchemy import func
from sqlmodel import or_, select

from zpodapi import settings
from zpodapi.lib.maintenance import refuse_if_maintenance
from zpodapi.lib.service_base import ServiceBase
from zpodcommon import enums
from zpodcommon import models as M
from zpodcommon.lib import events
from zpodcommon.lib.dbutils import DBUtils
from zpodcommon.lib.zpodengine_client import ZpodEngineClient, zpod_flow_tags

from ..profiles.profile__utils import validate_fqdn_length
from ..profiles.profile__utils import validate_profile as validate_profile_util
from . import zpod__utils
from .zpod__schemas import ZpodCreate


def _parse_positive_int(raw: str | None) -> int:
    if raw is None:
        return 0
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return 0
    return value if value > 0 else 0


class ZpodService(ServiceBase):
    base_model: M.Zpod = M.Zpod

    def get_all(self):
        return self.get_zpod_records(
            where=[M.Zpod.status.not_in([enums.ZpodStatus.DELETED.value])],
        ).all()

    def footprint(self):
        ids = [z.id for z in self.get_all()]
        if not ids:
            return []
        on = M.ZpodVmCurrent.power_state == "on"
        rows = self.session.exec(
            select(
                M.ZpodVmCurrent.zpod_id,
                func.count(),
                func.count().filter(on),
                func.coalesce(func.sum(M.ZpodVmCurrent.vcpu).filter(on), 0),
                func.coalesce(func.sum(M.ZpodVmCurrent.vmem_mb).filter(on), 0),
                func.coalesce(func.sum(M.ZpodVmCurrent.mem_host_mb), 0),
                func.coalesce(func.sum(M.ZpodVmCurrent.mem_guest_mb), 0),
                func.coalesce(
                    func.sum(
                        M.ZpodVmCurrent.mem_balloon_mb
                        + M.ZpodVmCurrent.mem_swapped_mb
                        + M.ZpodVmCurrent.mem_compressed_mb
                    ),
                    0,
                ),
                func.max(M.ZpodVmCurrent.updated_at),
            )
            .where(M.ZpodVmCurrent.zpod_id.in_(ids))
            .group_by(M.ZpodVmCurrent.zpod_id)
        ).all()
        keys = (
            "zpod_id",
            "vms",
            "vms_on",
            "vcpu",
            "vmem_mb",
            "mem_host_mb",
            "mem_guest_mb",
            "mem_reclaimed_mb",
            "updated_at",
        )
        return [dict(zip(keys, r, strict=True)) for r in rows]

    def get(self, *, id=None, name=None, name_insensitive=None):
        where = []
        if id:
            where.append(M.Zpod.id == id)
        elif name or name_insensitive:
            if name:
                where.append(M.Zpod.name == name)
            else:
                where.append(func.lower(M.Zpod.name) == name_insensitive.lower())
            where.append(M.Zpod.status.not_in([enums.ZpodStatus.DELETED.value]))
        else:
            return None
        return self.get_zpod_records(where=where).one_or_none()

    def create(
        self,
        *,
        item_in: ZpodCreate,
        current_user: M.User,
    ):
        # FF (Feature Flag) support for unique password
        zpod_password = (
            DBUtils.get_setting_value("ff_unique_zpod_password")
            or zpod__utils.gen_password()
        )

        if DBUtils.get_setting_value("ff_reuse_zpod_password") == "true":
            old_zpod = self.session.exec(
                select(M.Zpod)
                .where(
                    M.Zpod.name == item_in.name,
                    M.Zpod.status == enums.ZpodStatus.DELETED,
                )
                .order_by(M.Zpod.creation_date.desc())
            ).first()
            if old_zpod is not None:
                zpod_password = old_zpod.password

        # FF (Feature Flag) support for restricting zPod name with username prefix
        if DBUtils.get_setting_value("ff_restrict_zpod_with_username_prefix") == "true":
            if (
                not item_in.name.startswith(current_user.username + "-")
                and not current_user.superadmin
            ):
                raise HTTPException(
                    status_code=status.HTTP_406_NOT_ACCEPTABLE,
                    detail=f"zPod name must start with '{current_user.username}-'",
                )

        endpoint = self.session.exec(
            select(M.Endpoint).where(
                M.Endpoint.id == item_in.endpoint_id,
                M.Endpoint.status != enums.EndpointStatus.DELETED,
            )
        ).first()

        if not endpoint:
            raise HTTPException(
                status_code=status.HTTP_406_NOT_ACCEPTABLE,
                detail="Endpoint not found or not active",
            )
        refuse_if_maintenance(endpoint, "a new zPod")

        features = item_in.features
        if not features:
            features = {}
        if not features.get("config-scripts"):
            default_config_scripts = DBUtils.get_setting_value(
                "ff_default_config_scripts"
            )
            if default_config_scripts:
                features["config-scripts"] = default_config_scripts.split(",")

        if not item_in.name.isascii():
            raise HTTPException(
                status_code=status.HTTP_406_NOT_ACCEPTABLE,
                detail="Name contains non-ASCII characters",
            )
        if not item_in.name[0].isalpha():
            raise HTTPException(
                status_code=status.HTTP_406_NOT_ACCEPTABLE,
                detail="Name must start with a letter",
            )

        # Max zPods per user: the user's own max_zpods fully overrides the global
        # ff_max_zpods_per_user (0 meaning no limit). Superadmins are exempt.
        if not current_user.superadmin:
            if current_user.max_zpods is not None:
                max_allowed = _parse_positive_int(str(current_user.max_zpods))
            else:
                max_allowed = _parse_positive_int(
                    DBUtils.get_setting_value("ff_max_zpods_per_user")
                )

            if max_allowed > 0:
                owned_count = self.session.exec(
                    select(func.count(M.Zpod.id))
                    .join(M.ZpodPermission)
                    .join(M.ZpodPermissionUserLink)
                    .where(
                        M.ZpodPermissionUserLink.user_id == current_user.id,
                        M.ZpodPermission.permission == enums.ZpodPermission.OWNER,
                        M.Zpod.status != enums.ZpodStatus.DELETED,
                    )
                ).one()
                if owned_count >= max_allowed:
                    raise HTTPException(
                        status_code=status.HTTP_406_NOT_ACCEPTABLE,
                        detail=(
                            f"Maximum number of zPods reached for user "
                            f"'{current_user.username}' ({max_allowed})"
                        ),
                    )

        zpod = M.Zpod(
            name=item_in.name,
            description=item_in.description,
            domain=item_in.domain,
            endpoint_id=item_in.endpoint_id,
            profile=item_in.profile,
            status=enums.ZpodStatus.PENDING,
            password=zpod_password,
            features=features,
            permissions=[
                M.ZpodPermission(
                    permission=enums.ZpodPermission.OWNER,
                    users=[current_user],
                )
            ],
        )

        self.session.add(zpod)
        self.session.flush()

        zpod_engine = ZpodEngineClient()
        run = zpod_engine.create_flow_run_by_name(
            flow_name="zpod_deploy",
            deployment_name="zpod_deploy",
            run_name=f"Deploy {zpod.name}",
            tags=zpod_flow_tags(zpod),
            zpod_id=zpod.id,
            enet_name=(
                f"{settings.SITE_ID}-{item_in.enet_name}-enet-project"
                if item_in.enet_name
                else None
            ),
            profile=zpod.profile,
            zpod_name=zpod.name,
        )

        events.record(
            self.session,
            zpod.id,
            action="zpod.create",
            actor=current_user,
            target=("zpod", zpod.name),
            message=f"zPod {zpod.name} created on endpoint {zpod.endpoint_id}, profile {zpod.profile}",
            details={"profile": zpod.profile, "endpoint_id": zpod.endpoint_id},
        )
        events.open_operation(
            self.session,
            zpod.id,
            action="zpod.deploy",
            flow_run_id=(run or {}).get("id"),
            actor=current_user,
            target=("zpod", zpod.name),
            message=f"Deploy {zpod.name}, profile {zpod.profile}",
        )
        # Only commit if zpodengine flow scheduled properly
        self.session.commit()
        return zpod

    def validate_profile(self, *, profile_name, zpod_name, domain):
        if profile := self.session.exec(
            select(M.Profile).where(
                M.Profile.name == profile_name.lower(),
            )
        ).one_or_none():
            validate_profile_util(session=self.session, profile_obj=profile.profile)
            validate_fqdn_length(
                session=self.session,
                profile_obj=profile.profile,
                zpod_name=zpod_name,
                domain=domain,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_406_NOT_ACCEPTABLE,
                detail=f"Profile not found for name: {profile_name}",
            )

    def delete(self, *, zpod: M.Zpod):
        refuse_if_maintenance(zpod.endpoint, f"destroying zPod {zpod.name}")
        zpod_engine = ZpodEngineClient()
        run = zpod_engine.create_flow_run_by_name(
            flow_name="zpod_destroy",
            deployment_name="zpod_destroy",
            run_name=f"Destroy {zpod.name}",
            tags=zpod_flow_tags(zpod),
            zpod_id=zpod.id,
            zpod_name=zpod.name,
        )
        events.open_operation(
            self.session,
            zpod.id,
            action="zpod.destroy",
            flow_run_id=(run or {}).get("id"),
            actor=self.current_user,
            target=("zpod", zpod.name),
            message=f"Destroy {zpod.name}",
        )
        self.session.commit()
        return None

    def get_zpod_records(
        self,
        select_fields=M.Zpod,
        where=None,
        order_by=M.Zpod.name,
    ):
        # First get distinct IDs based on non-JSON fields
        base_query = select(M.Zpod.id).select_from(M.Zpod)
        if not self.is_superadmin:
            base_query = (
                base_query.join(M.ZpodPermission)
                .outerjoin(M.ZpodPermissionUserLink)
                .outerjoin(M.ZpodPermissionGroupLink)
                .outerjoin(M.PermissionGroup)
                .outerjoin(M.PermissionGroupUserLink)
                .where(
                    or_(
                        M.ZpodPermissionUserLink.user_id == self.current_user.id,
                        M.PermissionGroupUserLink.user_id == self.current_user.id,
                    )
                )
            ).distinct()

        if where:
            if isinstance(where, list):
                where = [
                    w
                    for w in where
                    if not isinstance(w.left, M.Zpod.features.__class__)
                ]
            else:
                where = [where]
            base_query = base_query.where(*where)

        # Then get all fields for those IDs
        stmt = (
            select(select_fields).select_from(M.Zpod).where(M.Zpod.id.in_(base_query))
        )

        if order_by:
            stmt = stmt.order_by(order_by)
        return self.session.exec(stmt)

    def is_zpod_name_used(self, name: str) -> bool:
        """Check if a zpod name is already in use, regardless of permissions.

        Args:
            name: The zpod name to check

        Returns:
            bool: True if the name is already in use, False otherwise
        """
        stmt = select(M.Zpod).where(
            M.Zpod.name == name,
            M.Zpod.status.not_in([enums.ZpodStatus.DELETED.value]),
        )
        return self.session.exec(stmt).one_or_none() is not None
