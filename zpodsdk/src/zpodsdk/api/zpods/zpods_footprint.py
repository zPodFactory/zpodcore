from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.zpod_footprint_view import ZpodFootprintView
from ...types import Response


class ZpodsFootprint:
    def __init__(self, client: AuthenticatedClient | Client) -> None:
        self.client = client

    def _get_kwargs(
        self,
    ) -> dict[str, Any]:

        _kwargs: dict[str, Any] = {
            "method": "get",
            "url": "/zpods/footprint",
        }

        return _kwargs

    def _parse_response(
        self, *, response: httpx.Response
    ) -> HTTPValidationError | list[ZpodFootprintView] | None:
        if response.status_code == 200:
            response_200 = []
            _response_200 = response.json()
            for response_200_item_data in _response_200:
                response_200_item = ZpodFootprintView.from_dict(response_200_item_data)

                response_200.append(response_200_item)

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
    ) -> Response[HTTPValidationError | list[ZpodFootprintView]]:
        return Response(
            status_code=HTTPStatus(response.status_code),
            content=response.content,
            headers=response.headers,
            parsed=self._parse_response(response=response),
        )

    def sync_detailed(
        self,
    ) -> Response[HTTPValidationError | list[ZpodFootprintView]]:
        """Footprint

         What each visible zPod's VMs hold now, from the last usage collect: vCPU and
        memory of the powered-on VMs, memory consumed on the host. zPods without
        collected VMs are left out.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | list[ZpodFootprintView]]
        """

        kwargs = self._get_kwargs()

        response = self.client.get_httpx_client().request(
            **kwargs,
        )

        return self._build_response(response=response)

    def sync(
        self,
    ) -> HTTPValidationError | list[ZpodFootprintView] | None:
        """Footprint

         What each visible zPod's VMs hold now, from the last usage collect: vCPU and
        memory of the powered-on VMs, memory consumed on the host. zPods without
        collected VMs are left out.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | list[ZpodFootprintView]
        """

        return self.sync_detailed().parsed

    async def asyncio_detailed(
        self,
    ) -> Response[HTTPValidationError | list[ZpodFootprintView]]:
        """Footprint

         What each visible zPod's VMs hold now, from the last usage collect: vCPU and
        memory of the powered-on VMs, memory consumed on the host. zPods without
        collected VMs are left out.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | list[ZpodFootprintView]]
        """

        kwargs = self._get_kwargs()

        response = await self.client.get_async_httpx_client().request(**kwargs)

        return self._build_response(response=response)

    async def asyncio(
        self,
    ) -> HTTPValidationError | list[ZpodFootprintView] | None:
        """Footprint

         What each visible zPod's VMs hold now, from the last usage collect: vCPU and
        memory of the powered-on VMs, memory consumed on the host. zPods without
        collected VMs are left out.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | list[ZpodFootprintView]
        """

        return (await self.asyncio_detailed()).parsed
