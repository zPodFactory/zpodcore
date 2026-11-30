from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.stats_zpods_usage_view import StatsZpodsUsageView
from ...types import UNSET, Response, Unset


class StatsZpodsUsage:
    def __init__(self, client: AuthenticatedClient | Client) -> None:
        self.client = client

    def _get_kwargs(
        self,
        *,
        include_excluded: bool | Unset = False,
    ) -> dict[str, Any]:

        params: dict[str, Any] = {}

        params["include_excluded"] = include_excluded

        params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

        _kwargs: dict[str, Any] = {
            "method": "get",
            "url": "/stats/zpods/usage",
            "params": params,
        }

        return _kwargs

    def _parse_response(
        self, *, response: httpx.Response
    ) -> HTTPValidationError | StatsZpodsUsageView | None:
        if response.status_code == 200:
            response_200 = StatsZpodsUsageView.from_dict(response.json())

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
    ) -> Response[HTTPValidationError | StatsZpodsUsageView]:
        return Response(
            status_code=HTTPStatus(response.status_code),
            content=response.content,
            headers=response.headers,
            parsed=self._parse_response(response=response),
        )

    def sync_detailed(
        self,
        *,
        include_excluded: bool | Unset = False,
    ) -> Response[HTTPValidationError | StatsZpodsUsageView]:
        """Zpods Usage

         The heaviest zPods now, and the footprint per profile.

        Args:
            include_excluded (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | StatsZpodsUsageView]
        """

        kwargs = self._get_kwargs(
            include_excluded=include_excluded,
        )

        response = self.client.get_httpx_client().request(
            **kwargs,
        )

        return self._build_response(response=response)

    def sync(
        self,
        *,
        include_excluded: bool | Unset = False,
    ) -> HTTPValidationError | StatsZpodsUsageView | None:
        """Zpods Usage

         The heaviest zPods now, and the footprint per profile.

        Args:
            include_excluded (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | StatsZpodsUsageView
        """

        return self.sync_detailed(
            include_excluded=include_excluded,
        ).parsed

    async def asyncio_detailed(
        self,
        *,
        include_excluded: bool | Unset = False,
    ) -> Response[HTTPValidationError | StatsZpodsUsageView]:
        """Zpods Usage

         The heaviest zPods now, and the footprint per profile.

        Args:
            include_excluded (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | StatsZpodsUsageView]
        """

        kwargs = self._get_kwargs(
            include_excluded=include_excluded,
        )

        response = await self.client.get_async_httpx_client().request(**kwargs)

        return self._build_response(response=response)

    async def asyncio(
        self,
        *,
        include_excluded: bool | Unset = False,
    ) -> HTTPValidationError | StatsZpodsUsageView | None:
        """Zpods Usage

         The heaviest zPods now, and the footprint per profile.

        Args:
            include_excluded (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | StatsZpodsUsageView
        """

        return (
            await self.asyncio_detailed(
                include_excluded=include_excluded,
            )
        ).parsed
