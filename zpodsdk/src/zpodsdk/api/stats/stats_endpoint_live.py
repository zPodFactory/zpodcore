from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.stats_endpoint_live_view import StatsEndpointLiveView
from ...types import Response


class StatsEndpointLive:
    def __init__(self, client: AuthenticatedClient | Client) -> None:
        self.client = client

    def _get_kwargs(
        self,
        endpoint_id: int,
    ) -> dict[str, Any]:

        _kwargs: dict[str, Any] = {
            "method": "get",
            "url": "/stats/endpoints/{endpoint_id}/live".format(
                endpoint_id=quote(str(endpoint_id), safe=""),
            ),
        }

        return _kwargs

    def _parse_response(
        self, *, response: httpx.Response
    ) -> HTTPValidationError | StatsEndpointLiveView | None:
        if response.status_code == 200:
            response_200 = StatsEndpointLiveView.from_dict(response.json())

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
    ) -> Response[HTTPValidationError | StatsEndpointLiveView]:
        return Response(
            status_code=HTTPStatus(response.status_code),
            content=response.content,
            headers=response.headers,
            parsed=self._parse_response(response=response),
        )

    def sync_detailed(
        self,
        endpoint_id: int,
    ) -> Response[HTTPValidationError | StatsEndpointLiveView]:
        """Endpoint Live

         The latest sample of the endpoint's cluster and datastore, its age, the ratios.

        Args:
            endpoint_id (int):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | StatsEndpointLiveView]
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
    ) -> HTTPValidationError | StatsEndpointLiveView | None:
        """Endpoint Live

         The latest sample of the endpoint's cluster and datastore, its age, the ratios.

        Args:
            endpoint_id (int):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | StatsEndpointLiveView
        """

        return self.sync_detailed(
            endpoint_id=endpoint_id,
        ).parsed

    async def asyncio_detailed(
        self,
        endpoint_id: int,
    ) -> Response[HTTPValidationError | StatsEndpointLiveView]:
        """Endpoint Live

         The latest sample of the endpoint's cluster and datastore, its age, the ratios.

        Args:
            endpoint_id (int):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | StatsEndpointLiveView]
        """

        kwargs = self._get_kwargs(
            endpoint_id=endpoint_id,
        )

        response = await self.client.get_async_httpx_client().request(**kwargs)

        return self._build_response(response=response)

    async def asyncio(
        self,
        endpoint_id: int,
    ) -> HTTPValidationError | StatsEndpointLiveView | None:
        """Endpoint Live

         The latest sample of the endpoint's cluster and datastore, its age, the ratios.

        Args:
            endpoint_id (int):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | StatsEndpointLiveView
        """

        return (
            await self.asyncio_detailed(
                endpoint_id=endpoint_id,
            )
        ).parsed
