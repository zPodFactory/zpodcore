import json
import logging
import typing

import httpx

logger = logging.getLogger(__name__)

# Prefect's non-terminal state types: a run in one of these is still doing something
# (or about to), CANCELLING included until the worker or runner confirms the kill.
ACTIVE_STATE_TYPES = ["SCHEDULED", "PENDING", "RUNNING", "PAUSED", "CANCELLING"]


def zpod_flow_tags(zpod) -> list[str]:
    """Prefect tags for a run working on a zPod. Prefect filters and groups runs by
    tag, not by parameter, and run names repeat when a zPod name is reused."""
    return [
        f"zpod:{zpod.id}",
        f"profile:{zpod.profile}",
        f"endpoint:{zpod.endpoint_id}",
    ]


class ZpodEngineBase:
    def _check_status(self, response) -> None:
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            logger.error(response.text)
            raise e

    def _json(self, response) -> typing.Any:
        self._check_status(response)
        try:
            return response.json()
        except json.JSONDecodeError:
            return {}


def _flow_run_summary(run: dict) -> dict:
    """The few fields callers need about a run: identity, state and Prefect's
    one-line state message (for a failed run, the exception text)."""
    state = run.get("state") or {}
    return {
        "id": run.get("id"),
        "name": run.get("name"),
        "state": state.get("type"),
        "message": state.get("message"),
        "parameters": run.get("parameters") or {},
        "tags": run.get("tags") or [],
        "start_time": run.get("start_time"),
        "end_time": run.get("end_time"),
    }


class ZpodEngineClientAsync(ZpodEngineBase):
    def __init__(self):
        self.aclient = httpx.AsyncClient(
            base_url="http://zpodengineserver:4200/api",
        )

    async def __aenter__(self):
        await self.aclient.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type=None,
        exc_value=None,
        traceback=None,
    ):
        await self.aclient.__aexit__(exc_type, exc_value, traceback)

    async def get_deployment(self, flow_name, deployment_name):
        response = await self.aclient.get(
            url=f"/deployments/name/{flow_name}/{deployment_name}"
        )
        return self._json(response)

    async def get_deployment_id(self, flow_name, deployment_name):
        data = await self.get_deployment(flow_name, deployment_name)
        return data.get("id")

    async def create_flow_run(
        self,
        deployment_id,
        *,
        run_name=None,
        tags=None,
        **parameters,
    ):
        response = await self.aclient.post(
            url=f"/deployments/{deployment_id}/create_flow_run",
            json={
                "name": run_name,
                "state": {"type": "SCHEDULED"},
                "parameters": parameters,
                "tags": tags or [],
            },
        )
        return self._json(response)

    async def get_flow_run(self, flow_run_id) -> dict | None:
        response = await self.aclient.get(url=f"/flow_runs/{flow_run_id}")
        if response.status_code == 404:
            return None
        return _flow_run_summary(self._json(response))

    async def create_flow_run_by_name(
        self,
        flow_name,
        deployment_name,
        *,
        run_name=None,
        tags=None,
        **parameters,
    ):
        deployment_id = await self.get_deployment_id(
            flow_name=flow_name,
            deployment_name=deployment_name,
        )
        return await self.create_flow_run(
            deployment_id=deployment_id,
            run_name=run_name,
            tags=tags,
            **parameters,
        )


class ZpodEngineClient(ZpodEngineBase):
    def __init__(self):
        self.client = httpx.Client(
            base_url="http://zpodengineserver:4200/api",
        )

    def __enter__(self):
        self.client.__enter__()
        return self

    def __exit__(
        self,
        exc_type=None,
        exc_value=None,
        traceback=None,
    ):
        self.client.__exit__(exc_type, exc_value, traceback)

    def get_deployment(self, flow_name, deployment_name):
        response = self.client.get(
            url=f"/deployments/name/{flow_name}/{deployment_name}"
        )
        return self._json(response)

    def get_deployment_id(self, flow_name, deployment_name):
        data = self.get_deployment(flow_name, deployment_name)
        return data.get("id")

    def create_flow_run(
        self,
        deployment_id,
        *,
        run_name=None,
        tags=None,
        **parameters,
    ):
        response = self.client.post(
            url=f"/deployments/{deployment_id}/create_flow_run",
            json={
                "name": run_name,
                "state": {"type": "SCHEDULED"},
                "parameters": parameters,
                "tags": tags or [],
            },
        )
        return self._json(response)

    def get_flow_run(self, flow_run_id) -> dict | None:
        """A run by id, or None when Prefect does not know it."""
        response = self.client.get(url=f"/flow_runs/{flow_run_id}")
        if response.status_code == 404:
            return None
        return _flow_run_summary(self._json(response))

    def get_zpod_flow_runs(self, zpod_id) -> list[dict]:
        """The top-level runs still working on a zPod: any flow with a ``zpod_id``
        parameter. Subflows are left out, they die with their parent's container."""
        response = self.client.post(
            url="/flow_runs/filter",
            json={
                "flow_runs": {
                    "state": {"type": {"any_": ACTIVE_STATE_TYPES}},
                    "parent_task_run_id": {"is_null_": True},
                },
                "limit": 200,
            },
        )
        return [
            _flow_run_summary(run)
            for run in self._json(response)
            if (run.get("parameters") or {}).get("zpod_id") == zpod_id
        ]

    def flow_run_states(
        self, flow_name: str, *, after=None, state_types=None, page: int = 200
    ) -> list[tuple[str, str]]:
        """(start_time, state type) of every run of ``flow_name`` that started after
        ``after`` (a datetime, None for all), oldest first, filtered to
        ``state_types``. Paged, since a year of deploys is a few hundred runs."""
        flow_runs: dict = {"start_time": {"is_null_": False}}
        if after is not None:
            flow_runs["start_time"] = {"after_": after.isoformat()}
        if state_types:
            flow_runs["state"] = {"type": {"any_": list(state_types)}}
        out: list[tuple[str, str]] = []
        offset = 0
        while True:
            response = self.client.post(
                url="/flow_runs/filter",
                json={
                    "flows": {"name": {"any_": [flow_name]}},
                    "flow_runs": flow_runs,
                    "sort": "START_TIME_ASC",
                    "limit": page,
                    "offset": offset,
                },
            )
            runs = self._json(response)
            out += [(r["start_time"], (r.get("state") or {}).get("type")) for r in runs]
            if len(runs) < page:
                return out
            offset += page

    def flow_runs_of(self, flow_names, *, page: int = 200) -> list[dict]:
        """Every finished top-level run of these flows, oldest first (paged)."""
        out, offset = [], 0
        while True:
            response = self.client.post(
                url="/flow_runs/filter",
                json={
                    "flows": {"name": {"any_": list(flow_names)}},
                    "flow_runs": {
                        "parent_task_run_id": {"is_null_": True},
                        "state": {
                            "type": {
                                "any_": ["COMPLETED", "FAILED", "CRASHED", "CANCELLED"]
                            }
                        },
                    },
                    "sort": "START_TIME_ASC",
                    "limit": page,
                    "offset": offset,
                },
            )
            runs = self._json(response)
            out += runs
            if len(runs) < page:
                return out
            offset += page

    def task_runs_of(self, flow_run_id) -> list[dict]:
        response = self.client.post(
            url="/task_runs/filter",
            json={
                "flow_runs": {"id": {"any_": [str(flow_run_id)]}},
                "sort": "EXPECTED_START_TIME_ASC",
                "limit": 200,
            },
        )
        return self._json(response)

    def flow_names(self) -> dict[str, str]:
        """flow id -> flow name."""
        response = self.client.post(url="/flows/filter", json={"limit": 200})
        return {f["id"]: f["name"] for f in self._json(response)}

    def runs_between(
        self, *, after=None, state_types=None, flows=None, page: int = 200
    ) -> list[dict]:
        """Top-level runs of every flow started after ``after`` (oldest first), as
        summaries with their flow id, start and end."""
        flow_runs: dict = {"parent_task_run_id": {"is_null_": True}}
        if after is not None:
            flow_runs["start_time"] = {"after_": after.isoformat()}
        if state_types:
            flow_runs["state"] = {"type": {"any_": list(state_types)}}
        out, offset = [], 0
        while True:
            body = {
                "flow_runs": flow_runs,
                "sort": "START_TIME_ASC",
                "limit": page,
                "offset": offset,
            }
            if flows:
                body["flows"] = {"name": {"any_": list(flows)}}
            response = self.client.post(url="/flow_runs/filter", json=body)
            runs = self._json(response)
            out += [
                _flow_run_summary(r)
                | {
                    "flow_id": r.get("flow_id"),
                    "start_time": r.get("start_time"),
                    "end_time": r.get("end_time"),
                    "expected_start_time": r.get("expected_start_time"),
                }
                for r in runs
            ]
            if len(runs) < page:
                return out
            offset += page

    def add_flow_run_tag(self, flow_run_id, tag: str) -> bool:
        """Add a tag to a run, finished ones included. Prefect's PATCH replaces the
        whole list, so the run's tags are read first. False: no such run."""
        response = self.client.get(url=f"/flow_runs/{flow_run_id}")
        if response.status_code == 404:
            return False
        tags = self._json(response).get("tags") or []
        if tag not in tags:
            self._check_status(
                self.client.patch(
                    url=f"/flow_runs/{flow_run_id}", json={"tags": [*tags, tag]}
                )
            )
        return True

    def workers(self, pool: str) -> list[dict]:
        response = self.client.post(url=f"/work_pools/{pool}/workers/filter", json={})
        if response.status_code == 404:
            return []
        return self._json(response)

    def delete_flow_run(self, flow_run_id) -> None:
        response = self.client.delete(url=f"/flow_runs/{flow_run_id}")
        if response.status_code != 404:
            self._check_status(response)

    def cancel_flow_run(self, flow_run_id, *, message=None, force=False) -> dict:
        """Ask Prefect to cancel a run: the worker kills a pending one, the runner
        in its container a running one. ``force`` writes CANCELLED outright,
        skipping orchestration, for a run whose container is already gone."""
        response = self.client.post(
            url=f"/flow_runs/{flow_run_id}/set_state",
            json={
                "state": {
                    "type": "CANCELLED" if force else "CANCELLING",
                    "message": message,
                },
                "force": force,
            },
        )
        return self._json(response)

    def create_flow_run_by_name(
        self,
        flow_name,
        deployment_name="default",
        *,
        run_name=None,
        tags=None,
        **parameters,
    ):
        deployment_id = self.get_deployment_id(
            flow_name=flow_name,
            deployment_name=deployment_name,
        )
        return self.create_flow_run(
            deployment_id=deployment_id,
            run_name=run_name,
            tags=tags,
            **parameters,
        )


def main():
    with ZpodEngineClient() as zpodengine:
        print(
            zpodengine.create_flow_run_by_name(
                flow_name="deploy-sample",
                deployment_name="deploy_sample",
            )
        )


if __name__ == "__main__":
    main()
