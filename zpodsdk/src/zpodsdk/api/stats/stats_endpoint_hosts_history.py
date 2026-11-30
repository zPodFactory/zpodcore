from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.stats_bucket import StatsBucket
from ...models.stats_endpoint_hosts_history_view import StatsEndpointHostsHistoryView
from ...models.stats_range import StatsRange
from ...types import UNSET, Response, Unset


class StatsEndpointHostsHistory:
    def __init__(self, client: AuthenticatedClient | Client) -> None:
        self.client = client

    def _get_kwargs(
        self,
        endpoint_id: int,
        *,
        range_: StatsRange | Unset = UNSET,
        bucket: None | StatsBucket | Unset = UNSET,
        tz: str | Unset = "UTC",
        include_excluded: bool | Unset = False,
    ) -> dict[str, Any]:

        params: dict[str, Any] = {}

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
            "method": "get",
            "url": "/stats/endpoints/{endpoint_id}/hosts/history".format(
                endpoint_id=quote(str(endpoint_id), safe=""),
            ),
            "params": params,
        }

        return _kwargs

    def _parse_response(
        self, *, response: httpx.Response
    ) -> HTTPValidationError | StatsEndpointHostsHistoryView | None:
        if response.status_code == 200:
            response_200 = StatsEndpointHostsHistoryView.from_dict(response.json())

            return response_200

        if response.status_code == 422 and not self.client.raise_on_unexpected_status:
            response_422 = HTTPValidationError.from_dict(response.json())

            return response_422

        if self.client.raise_on_unexpected_status:
            raise errors.UnexpectedStatus(response.status_code, response.content)
        else:
            return None

    def _build_response(
        self, *, response: httpx.Response
    ) -> Response[HTTPValidationError | StatsEndpointHostsHistoryView]:
        return Response(
            status_code=HTTPStatus(response.status_code),
            content=response.content,
            headers=response.headers,
            parsed=self._parse_response(response=response),
        )

    def sync_detailed(
        self,
        endpoint_id: int,
        *,
        range_: StatsRange | Unset = UNSET,
        bucket: None | StatsBucket | Unset = UNSET,
        tz: str | Unset = "UTC",
        include_excluded: bool | Unset = False,
    ) -> Response[HTTPValidationError | StatsEndpointHostsHistoryView]:
        """Endpoint Hosts History

         Each host's load, TPS and contention over the range: 5-minute samples for
        24h, hourly rollups up to 90 days, daily ones for 12m and all.

        Args:
            endpoint_id (int):
            range_ (StatsRange | Unset):
            bucket (None | StatsBucket | Unset):
            tz (str | Unset): IANA timezone for bucket edges Default: 'UTC'.
            include_excluded (bool | Unset): Count the zPods (and users)
                zpodfactory_stats_exclude_prefixes leaves out Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | StatsEndpointHostsHistoryView]
        """

        kwargs = self._get_kwargs(
            endpoint_id=endpoint_id,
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
        endpoint_id: int,
        *,
        range_: StatsRange | Unset = UNSET,
        bucket: None | StatsBucket | Unset = UNSET,
        tz: str | Unset = "UTC",
        include_excluded: bool | Unset = False,
    ) -> HTTPValidationError | StatsEndpointHostsHistoryView | None:
        """Endpoint Hosts History

         Each host's load, TPS and contention over the range: 5-minute samples for
        24h, hourly rollups up to 90 days, daily ones for 12m and all.

        Args:
            endpoint_id (int):
            range_ (StatsRange | Unset):
            bucket (None | StatsBucket | Unset):
            tz (str | Unset): IANA timezone for bucket edges Default: 'UTC'.
            include_excluded (bool | Unset): Count the zPods (and users)
                zpodfactory_stats_exclude_prefixes leaves out Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | StatsEndpointHostsHistoryView
        """

        return self.sync_detailed(
            endpoint_id=endpoint_id,
            range_=range_,
            bucket=bucket,
            tz=tz,
            include_excluded=include_excluded,
        ).parsed

    async def asyncio_detailed(
        self,
        endpoint_id: int,
        *,
        range_: StatsRange | Unset = UNSET,
        bucket: None | StatsBucket | Unset = UNSET,
        tz: str | Unset = "UTC",
        include_excluded: bool | Unset = False,
    ) -> Response[HTTPValidationError | StatsEndpointHostsHistoryView]:
        """Endpoint Hosts History

         Each host's load, TPS and contention over the range: 5-minute samples for
        24h, hourly rollups up to 90 days, daily ones for 12m and all.

        Args:
            endpoint_id (int):
            range_ (StatsRange | Unset):
            bucket (None | StatsBucket | Unset):
            tz (str | Unset): IANA timezone for bucket edges Default: 'UTC'.
            include_excluded (bool | Unset): Count the zPods (and users)
                zpodfactory_stats_exclude_prefixes leaves out Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | StatsEndpointHostsHistoryView]
        """

        kwargs = self._get_kwargs(
            endpoint_id=endpoint_id,
            range_=range_,
            bucket=bucket,
            tz=tz,
            include_excluded=include_excluded,
        )

        response = await self.client.get_async_httpx_client().request(**kwargs)

        return self._build_response(response=response)

    async def asyncio(
        self,
        endpoint_id: int,
        *,
        range_: StatsRange | Unset = UNSET,
        bucket: None | StatsBucket | Unset = UNSET,
        tz: str | Unset = "UTC",
        include_excluded: bool | Unset = False,
    ) -> HTTPValidationError | StatsEndpointHostsHistoryView | None:
        """Endpoint Hosts History

         Each host's load, TPS and contention over the range: 5-minute samples for
        24h, hourly rollups up to 90 days, daily ones for 12m and all.

        Args:
            endpoint_id (int):
            range_ (StatsRange | Unset):
            bucket (None | StatsBucket | Unset):
            tz (str | Unset): IANA timezone for bucket edges Default: 'UTC'.
            include_excluded (bool | Unset): Count the zPods (and users)
                zpodfactory_stats_exclude_prefixes leaves out Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | StatsEndpointHostsHistoryView
        """

        return (
            await self.asyncio_detailed(
                endpoint_id=endpoint_id,
                range_=range_,
                bucket=bucket,
                tz=tz,
                include_excluded=include_excluded,
            )
        ).parsed
