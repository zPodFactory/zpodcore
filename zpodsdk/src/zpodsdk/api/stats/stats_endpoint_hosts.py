from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.stats_endpoint_hosts_view import StatsEndpointHostsView
from ...types import Response


class StatsEndpointHosts:
    def __init__(self, client: AuthenticatedClient | Client) -> None:
        self.client = client

    def _get_kwargs(
        self,
        endpoint_id: int,
    ) -> dict[str, Any]:

        _kwargs: dict[str, Any] = {
            "method": "get",
            "url": "/stats/endpoints/{endpoint_id}/hosts".format(
                endpoint_id=quote(str(endpoint_id), safe=""),
            ),
        }

        return _kwargs

    def _parse_response(
        self, *, response: httpx.Response
    ) -> HTTPValidationError | StatsEndpointHostsView | None:
        if response.status_code == 200:
            response_200 = StatsEndpointHostsView.from_dict(response.json())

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
    ) -> Response[HTTPValidationError | StatsEndpointHostsView]:
        return Response(
            status_code=HTTPStatus(response.status_code),
            content=response.content,
            headers=response.headers,
            parsed=self._parse_response(response=response),
        )

    def sync_detailed(
        self,
        endpoint_id: int,
    ) -> Response[HTTPValidationError | StatsEndpointHostsView]:
        """Endpoint Hosts

         Each ESXi host of the endpoint's cluster as last collected (load, VMs, TPS,
        reclaim, contention), the cluster's DRS state, and how evenly the load sits.

        Args:
            endpoint_id (int):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | StatsEndpointHostsView]
        """

        kwargs = self._get_kwargs(
            endpoint_id=endpoint_id,
        )

        response = self.client.get_httpx_client().request(
            **kwargs,
        )

        return self._build_response(response=response)

    def sync(
        self,
        endpoint_id: int,
    ) -> HTTPValidationError | StatsEndpointHostsView | None:
        """Endpoint Hosts

         Each ESXi host of the endpoint's cluster as last collected (load, VMs, TPS,
        reclaim, contention), the cluster's DRS state, and how evenly the load sits.

        Args:
            endpoint_id (int):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | StatsEndpointHostsView
        """

        return self.sync_detailed(
            endpoint_id=endpoint_id,
        ).parsed

    async def asyncio_detailed(
        self,
        endpoint_id: int,
    ) -> Response[HTTPValidationError | StatsEndpointHostsView]:
        """Endpoint Hosts

         Each ESXi host of the endpoint's cluster as last collected (load, VMs, TPS,
        reclaim, contention), the cluster's DRS state, and how evenly the load sits.

        Args:
            endpoint_id (int):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | StatsEndpointHostsView]
        """

        kwargs = self._get_kwargs(
            endpoint_id=endpoint_id,
        )

        response = await self.client.get_async_httpx_client().request(**kwargs)

        return self._build_response(response=response)

    async def asyncio(
        self,
        endpoint_id: int,
    ) -> HTTPValidationError | StatsEndpointHostsView | None:
        """Endpoint Hosts

         Each ESXi host of the endpoint's cluster as last collected (load, VMs, TPS,
        reclaim, contention), the cluster's DRS state, and how evenly the load sits.

        Args:
            endpoint_id (int):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | StatsEndpointHostsView
        """

        return (
            await self.asyncio_detailed(
                endpoint_id=endpoint_id,
            )
        ).parsed
