from prefect import task

from zpodcommon import models as M
from zpodcommon.enums import ZpodNetworkRouting, ZpodStatus
from zpodcommon.lib.zpod_status import set_zpod_status
from zpodengine.lib import database


@task
def zpod_destroy_finalize(zpod_id: int):
    with database.get_session_ctx() as session:
        zpod = session.get(M.Zpod, zpod_id)
        set_zpod_status(zpod, ZpodStatus.DELETED, destroy=True)
        # The zPod is soft-deleted: its network rows outlive it. The T1 (and its
        # static routes) and zcore (and its masquerade rules) are gone, so no
        # user network may keep looking advertised or masqueraded.
        for network in zpod.user_networks:
            network.routing = ZpodNetworkRouting.LOCAL
            network.masquerade = False
            session.add(network)
        # The disks went with the zcore VM; their rows describe nothing any more.
        for disk in list(zpod.disks):
            session.delete(disk)
        session.add(zpod)
        session.commit()
