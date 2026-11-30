from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.zpod_usage_view import ZpodUsageView
from ...types import UNSET, Response, Unset


class ZpodsUsageGet:
    def __init__(self, client: AuthenticatedClient | Client) -> None:
        self.client = client

    def _get_kwargs(
        self,
        id: str,
        *,
        refresh: bool | Unset = False,
    ) -> dict[str, Any]:

        params: dict[str, Any] = {}

        params["refresh"] = refresh

        params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

        _kwargs: dict[str, Any] = {
            "method": "get",
            "url": "/zpods/{id}/usage".format(
                id=quote(str(id), safe=""),
            ),
            "params": params,
        }

        return _kwargs

    def _parse_response(
        self, *, response: httpx.Response
    ) -> HTTPValidationError | ZpodUsageView | None:
        if response.status_code == 200:
            response_200 = ZpodUsageView.from_dict(response.json())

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
    ) -> Response[HTTPValidationError | ZpodUsageView]:
        return Response(
            status_code=HTTPStatus(response.status_code),
            content=response.content,
            headers=response.headers,
            parsed=self._parse_response(response=response),
        )

    def sync_detailed(
        self,
        id: str,
        *,
        refresh: bool | Unset = False,
    ) -> Response[HTTPValidationError | ZpodUsageView]:
        """zPod Usage

         The zPod's VMs as last collected; refresh=true reads its vApp from vCenter
        now (at most once every 30 s per zPod).

        Args:
            id (str):
            refresh (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | ZpodUsageView]
        """

        kwargs = self._get_kwargs(
            id=id,
            refresh=refresh,
        )

        response = self.client.get_httpx_client().request(
            **kwargs,
        )

        return self._build_response(response=response)

    def sync(
        self,
        id: str,
        *,
        refresh: bool | Unset = False,
    ) -> HTTPValidationError | ZpodUsageView | None:
        """zPod Usage

         The zPod's VMs as last collected; refresh=true reads its vApp from vCenter
        now (at most once every 30 s per zPod).

        Args:
            id (str):
            refresh (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | ZpodUsageView
        """

        return self.sync_detailed(
            id=id,
            refresh=refresh,
        ).parsed

    async def asyncio_detailed(
        self,
        id: str,
        *,
        refresh: bool | Unset = False,
    ) -> Response[HTTPValidationError | ZpodUsageView]:
        """zPod Usage

         The zPod's VMs as last collected; refresh=true reads its vApp from vCenter
        now (at most once every 30 s per zPod).

        Args:
            id (str):
            refresh (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | ZpodUsageView]
        """

        kwargs = self._get_kwargs(
            id=id,
            refresh=refresh,
        )

        response = await self.client.get_async_httpx_client().request(**kwargs)

        return self._build_response(response=response)

    async def asyncio(
        self,
        id: str,
        *,
        refresh: bool | Unset = False,
    ) -> HTTPValidationError | ZpodUsageView | None:
        """zPod Usage

         The zPod's VMs as last collected; refresh=true reads its vApp from vCenter
        now (at most once every 30 s per zPod).

        Args:
            id (str):
            refresh (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | ZpodUsageView
        """

        return (
            await self.asyncio_detailed(
                id=id,
                refresh=refresh,
            )
        ).parsed
