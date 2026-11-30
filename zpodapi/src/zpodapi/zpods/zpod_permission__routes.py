from fastapi import APIRouter, HTTPException, status

from zpodapi.lib import activity
from zpodapi.lib.route_logger import RouteLogger
from zpodapi.users.user__schemas import UserView
from zpodcommon.enums import ZpodPermission

from ..permission_groups.permission_group__dependencies import (
    PermissionGroupAnnotations,
)
from ..users.user__dependencies import UserAnnotations
from .zpod__dependencies import ZpodAnnotations, ZpodDepends
from .zpod_permission__dependencies import ZpodPermissionAnnotations
from .zpod_permission__schemas import (
    ZpodPermissionGroupAddRemove,
    ZpodPermissionMineView,
    ZpodPermissionUserAddRemove,
    ZpodPermissionView,
)

router = APIRouter(
    prefix="/zpods/{id}/permissions",
    tags=["zpods"],
    route_class=RouteLogger,
)


@router.get(
    "",
    summary="zPod Permission Get All",
    response_model=list[ZpodPermissionView],
)
def permissions_get_all(
    *,
    zpod: ZpodAnnotations.GetZpod,
):
    return zpod.permissions


@router.get(
    "/mine",
    summary="zPod Permission Get Mine",
    response_model=ZpodPermissionMineView,
)
def permissions_get_mine(
    *,
    zpod_user_permissions: ZpodAnnotations.GetUserZpodPermissions,
):
    for level in (ZpodPermission.ADMIN, ZpodPermission.OWNER, ZpodPermission.USER):
        if level in zpod_user_permissions:
            return ZpodPermissionMineView(permission=level)
    # Unreachable in practice: GetZpod 404s a non-superadmin with no grant, and a
    # superadmin always holds the virtual ADMIN. Defensive fallback only.
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="zPod not found",
    )


@router.post(
    "/{permission}/users",
    summary="zPod Permission User Add",
    status_code=status.HTTP_201_CREATED,
    response_model=list[UserView],
    dependencies=[ZpodDepends.ZpodMaintainer],
)
def permissions_users_add(
    zpod_permission_service: ZpodPermissionAnnotations.ZpodPermissionService,
    user_service: UserAnnotations.UserService,
    permission: ZpodPermission,
    zpod: ZpodAnnotations.GetZpod,
    permission_user_in: ZpodPermissionUserAddRemove,
):
    user = user_service.get_user_record(
        user_id=permission_user_in.user_id,
        username=permission_user_in.username,
    )
    activity.action(
        zpod_permission_service,
        zpod,
        "permission.user.add",
        f"User {user.username} granted {permission.value}",
        target=("user", user.username),
    )
    result = zpod_permission_service.user_add(
        zpod=zpod,
        permission=permission,
        user=user,
    )
    zpod_permission_service.session.commit()
    return result


@router.delete(
    "/{permission}/users",
    summary="zPod Permission User Remove",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[ZpodDepends.ZpodMaintainer],
)
def permissions_users_remove(
    zpod_permission_service: ZpodPermissionAnnotations.ZpodPermissionService,
    user_service: UserAnnotations.UserService,
    permission: ZpodPermission,
    zpod: ZpodAnnotations.GetZpod,
    permission_user_in: ZpodPermissionUserAddRemove,
):
    user = user_service.get_user_record(
        user_id=permission_user_in.user_id,
        username=permission_user_in.username,
    )
    activity.action(
        zpod_permission_service,
        zpod,
        "permission.user.remove",
        f"User {user.username} no longer {permission.value}",
        target=("user", user.username),
    )
    result = zpod_permission_service.user_remove(
        zpod=zpod,
        permission=permission,
        user=user,
    )
    zpod_permission_service.session.commit()
    return result


@router.post(
    "/{permission}/groups",
    summary="zPod Permission Group Add",
    status_code=status.HTTP_201_CREATED,
    response_model=list[UserView],
    dependencies=[ZpodDepends.ZpodMaintainer],
)
def permissions_groups_add(
    zpod_permission_service: ZpodPermissionAnnotations.ZpodPermissionService,
    permission_group_service: PermissionGroupAnnotations.PermissionGroupService,
    permission: ZpodPermission,
    zpod: ZpodAnnotations.GetZpod,
    permission_group_in: ZpodPermissionGroupAddRemove,
):
    group = permission_group_service.get_permission_group_record(
        group_id=permission_group_in.group_id,
        groupname=permission_group_in.groupname,
    )
    activity.action(
        zpod_permission_service,
        zpod,
        "permission.group.add",
        f"Group {group.name} granted {permission.value}",
        target=("group", group.name),
    )
    result = zpod_permission_service.group_add(
        zpod=zpod,
        permission=permission,
        group=group,
    )
    zpod_permission_service.session.commit()
    return result


@router.delete(
    "/{permission}/groups",
    summary="zPod Permission Group Remove",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[ZpodDepends.ZpodMaintainer],
)
def permissions_groups_remove(
    zpod_permission_service: ZpodPermissionAnnotations.ZpodPermissionService,
    permission_group_service: PermissionGroupAnnotations.PermissionGroupService,
    permission: ZpodPermission,
    zpod: ZpodAnnotations.GetZpod,
    permission_group_in: ZpodPermissionGroupAddRemove,
):
    group = permission_group_service.get_permission_group_record(
        group_id=permission_group_in.group_id,
        groupname=permission_group_in.groupname,
    )
    activity.action(
        zpod_permission_service,
        zpod,
        "permission.group.remove",
        f"Group {group.name} no longer {permission.value}",
        target=("group", group.name),
    )
    result = zpod_permission_service.group_remove(
        zpod=zpod,
        permission=permission,
        group=group,
    )
    zpod_permission_service.session.commit()
    return result
