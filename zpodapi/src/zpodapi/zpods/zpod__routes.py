from fastapi import APIRouter, HTTPException, status

from zpodapi.lib import activity
from zpodapi.lib.global_dependencies import GlobalAnnotations
from zpodapi.lib.route_logger import RouteLogger

from .zpod__dependencies import ZpodAnnotations, ZpodDepends
from .zpod__schemas import ZpodCreate, ZpodFootprintView, ZpodUpdate, ZpodView

router = APIRouter(
    prefix="/zpods",
    tags=["zpods"],
    route_class=RouteLogger,
)


@router.get(
    "",
    response_model=list[ZpodView],
    response_model_exclude_unset=True,
)
def get_all(
    *,
    zpod_service: ZpodAnnotations.ZpodService,
):
    return zpod_service.get_all()


@router.get("/footprint", response_model=list[ZpodFootprintView])
def footprint(
    *,
    zpod_service: ZpodAnnotations.ZpodService,
):
    """What each visible zPod's VMs hold now, from the last usage collect: vCPU and
    memory of the powered-on VMs, memory consumed on the host. zPods without
    collected VMs are left out."""
    return zpod_service.footprint()


@router.get(
    "/{id}",
    response_model=ZpodView,
    response_model_exclude_unset=True,
)
def get(
    *,
    zpod: ZpodAnnotations.GetZpod,
):
    return zpod


@router.post(
    "",
    response_model=ZpodView,
    status_code=status.HTTP_201_CREATED,
    response_model_exclude_unset=True,
)
def create(
    *,
    zpod_service: ZpodAnnotations.ZpodService,
    current_user: GlobalAnnotations.GetCurrentUser,
    zpod_in: ZpodCreate,
):
    if zpod_service.is_zpod_name_used(name=zpod_in.name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="zPod already exists",
        )

    zpod_service.validate_profile(
        profile_name=zpod_in.profile,
        zpod_name=zpod_in.name,
        domain=zpod_in.domain,
    )
    return zpod_service.create(
        current_user=current_user,
        item_in=zpod_in,
    )


@router.patch(
    "/{id}",
    response_model=ZpodView,
    status_code=status.HTTP_201_CREATED,
    response_model_exclude_unset=True,
    dependencies=[ZpodDepends.ZpodMaintainer],
)
def update(
    *,
    zpod_service: ZpodAnnotations.ZpodService,
    zpod: ZpodAnnotations.GetZpod,
    zpod_in: ZpodUpdate,
):
    activity.action(
        zpod_service,
        zpod,
        "zpod.update",
        f"zPod {zpod.name} updated: {', '.join(zpod_in.model_dump(exclude_unset=True)) or 'nothing'}",
        target=("zpod", zpod.name),
        details=zpod_in,
    )
    result = zpod_service.crud.update(
        item=zpod,
        item_in=zpod_in,
    )
    zpod_service.session.commit()
    return result


@router.delete(
    "/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[ZpodDepends.ZpodMaintainer],
)
def delete(
    *,
    zpod_service: ZpodAnnotations.ZpodService,
    zpod: ZpodAnnotations.GetZpod,
):
    return zpod_service.delete(zpod=zpod)
