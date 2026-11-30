from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.stats_bucket import StatsBucket
from ...models.stats_range import StatsRange
from ...types import UNSET, Response, Unset


class StatsEngineFailureDismiss:
    def __init__(self, client: AuthenticatedClient | Client) -> None:
        self.client = client

    def _get_kwargs(
        self,
        run_id: str,
        *,
        same_flow: bool | Unset = False,
        range_: StatsRange | Unset = UNSET,
        bucket: None | StatsBucket | Unset = UNSET,
        tz: str | Unset = "UTC",
        include_excluded: bool | Unset = False,
    ) -> dict[str, Any]:

        params: dict[str, Any] = {}

        params["same_flow"] = same_flow

        json_range_: str | Unset = UNSET
        if not isinstance(range_, Unset):
            json_range_ = range_.value

        params["range"] = json_range_

        json_bucket: None | str | Unset
        if isinstance(bucket, Unset):
            json_bucket = UNSET
        elif isinstance(bucket, StatsBucket):
            json_bucket = bucket.value
        else:
            json_bucket = bucket
        params["bucket"] = json_bucket

        params["tz"] = tz

        params["include_excluded"] = include_excluded

        params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

        _kwargs: dict[str, Any] = {
            "method": "post",
            "url": "/stats/engine/failures/{run_id}/dismiss".format(
                run_id=quote(str(run_id), safe=""),
            ),
            "params": params,
        }

        return _kwargs

    def _parse_response(
        self, *, response: httpx.Response
    ) -> Any | HTTPValidationError | None:
        if response.status_code == 204:
            response_204 = cast(Any, None)
            return response_204

        if response.status_code == 422 and not self.client.raise_on_unexpected_status:
            response_422 = HTTPValidationError.from_dict(response.json())

            return response_422

        if self.client.raise_on_unexpected_status:
            raise errors.UnexpectedStatus(response.status_code, response.content)
        else:
            return None

    def _build_response(
        self, *, response: httpx.Response
    ) -> Response[Any | HTTPValidationError]:
        return Response(
            status_code=HTTPStatus(response.status_code),
            content=response.content,
            headers=response.headers,
            parsed=self._parse_response(response=response),
        )

    def sync_detailed(
        self,
        run_id: str,
        *,
        same_flow: bool | Unset = False,
        range_: StatsRange | Unset = UNSET,
        bucket: None | StatsBucket | Unset = UNSET,
        tz: str | Unset = "UTC",
        include_excluded: bool | Unset = False,
    ) -> Response[Any | HTTPValidationError]:
        r"""Engine Failure Dismiss

         Hide a failed run from the latest failures: tags the Prefect run
        \"dismissed\" (its other tags kept). same_flow: also every open failed or crashed
        run of its flow in the range (same query as GET
        /stats/engine), the whole top_failures entry. Superadmin only.

        Args:
            run_id (str):
            same_flow (bool | Unset):  Default: False.
            range_ (StatsRange | Unset):
            bucket (None | StatsBucket | Unset):
            tz (str | Unset): IANA timezone for bucket edges Default: 'UTC'.
            include_excluded (bool | Unset): Count the zPods (and users)
                zpodfactory_stats_exclude_prefixes leaves out Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[Any | HTTPValidationError]
        """

        kwargs = self._get_kwargs(
            run_id=run_id,
            same_flow=same_flow,
            range_=range_,
            bucket=bucket,
            tz=tz,
            include_excluded=include_excluded,
        )

        response = self.client.get_httpx_client().request(
            **kwargs,
        )

        return self._build_response(response=response)

    def sync(
        self,
        run_id: str,
        *,
        same_flow: bool | Unset = False,
        range_: StatsRange | Unset = UNSET,
        bucket: None | StatsBucket | Unset = UNSET,
        tz: str | Unset = "UTC",
        include_excluded: bool | Unset = False,
    ) -> Any | HTTPValidationError | None:
        r"""Engine Failure Dismiss

         Hide a failed run from the latest failures: tags the Prefect run
        \"dismissed\" (its other tags kept). same_flow: also every open failed or crashed
        run of its flow in the range (same query as GET
        /stats/engine), the whole top_failures entry. Superadmin only.

        Args:
            run_id (str):
            same_flow (bool | Unset):  Default: False.
            range_ (StatsRange | Unset):
            bucket (None | StatsBucket | Unset):
            tz (str | Unset): IANA timezone for bucket edges Default: 'UTC'.
            include_excluded (bool | Unset): Count the zPods (and users)
                zpodfactory_stats_exclude_prefixes leaves out Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Any | HTTPValidationError
        """

        return self.sync_detailed(
            run_id=run_id,
            same_flow=same_flow,
            range_=range_,
            bucket=bucket,
            tz=tz,
            include_excluded=include_excluded,
        ).parsed

    async def asyncio_detailed(
        self,
        run_id: str,
        *,
        same_flow: bool | Unset = False,
        range_: StatsRange | Unset = UNSET,
        bucket: None | StatsBucket | Unset = UNSET,
        tz: str | Unset = "UTC",
        include_excluded: bool | Unset = False,
    ) -> Response[Any | HTTPValidationError]:
        r"""Engine Failure Dismiss

         Hide a failed run from the latest failures: tags the Prefect run
        \"dismissed\" (its other tags kept). same_flow: also every open failed or crashed
        run of its flow in the range (same query as GET
        /stats/engine), the whole top_failures entry. Superadmin only.

        Args:
            run_id (str):
            same_flow (bool | Unset):  Default: False.
            range_ (StatsRange | Unset):
            bucket (None | StatsBucket | Unset):
            tz (str | Unset): IANA timezone for bucket edges Default: 'UTC'.
            include_excluded (bool | Unset): Count the zPods (and users)
                zpodfactory_stats_exclude_prefixes leaves out Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[Any | HTTPValidationError]
        """

        kwargs = self._get_kwargs(
            run_id=run_id,
            same_flow=same_flow,
            range_=range_,
            bucket=bucket,
            tz=tz,
            include_excluded=include_excluded,
        )

        response = await self.client.get_async_httpx_client().request(**kwargs)

        return self._build_response(response=response)

    async def asyncio(
        self,
        run_id: str,
        *,
        same_flow: bool | Unset = False,
        range_: StatsRange | Unset = UNSET,
        bucket: None | StatsBucket | Unset = UNSET,
        tz: str | Unset = "UTC",
        include_excluded: bool | Unset = False,
    ) -> Any | HTTPValidationError | None:
        r"""Engine Failure Dismiss

         Hide a failed run from the latest failures: tags the Prefect run
        \"dismissed\" (its other tags kept). same_flow: also every open failed or crashed
        run of its flow in the range (same query as GET
        /stats/engine), the whole top_failures entry. Superadmin only.

        Args:
            run_id (str):
            same_flow (bool | Unset):  Default: False.
            range_ (StatsRange | Unset):
            bucket (None | StatsBucket | Unset):
            tz (str | Unset): IANA timezone for bucket edges Default: 'UTC'.
            include_excluded (bool | Unset): Count the zPods (and users)
                zpodfactory_stats_exclude_prefixes leaves out Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Any | HTTPValidationError
        """

        return (
            await self.asyncio_detailed(
                run_id=run_id,
                same_flow=same_flow,
                range_=range_,
                bucket=bucket,
                tz=tz,
                include_excluded=include_excluded,
            )
        ).parsed
