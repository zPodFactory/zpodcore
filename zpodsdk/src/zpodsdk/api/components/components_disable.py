from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.component_view_full import ComponentViewFull
from ...models.http_validation_error import HTTPValidationError
from ...types import UNSET, Response, Unset


class ComponentsDisable:
    def __init__(self, client: AuthenticatedClient | Client) -> None:
        self.client = client

    def _get_kwargs(
        self,
        id: str,
        *,
        force: bool | Unset = False,
    ) -> dict[str, Any]:

        params: dict[str, Any] = {}

        params["force"] = force

        params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

        _kwargs: dict[str, Any] = {
            "method": "put",
            "url": "/components/{id}/disable".format(
                id=quote(str(id), safe=""),
            ),
            "params": params,
        }

        return _kwargs

    def _parse_response(
        self, *, response: httpx.Response
    ) -> ComponentViewFull | HTTPValidationError | None:
        if response.status_code == 201:
            response_201 = ComponentViewFull.from_dict(response.json())

            return response_201

        if response.status_code == 422 and not self.client.raise_on_unexpected_status:
            response_422 = HTTPValidationError.from_dict(response.json())

            return response_422

        if self.client.raise_on_unexpected_status:
            raise errors.UnexpectedStatus(response.status_code, response.content)
        else:
            return None

    def _build_response(
        self, *, response: httpx.Response
    ) -> Response[ComponentViewFull | HTTPValidationError]:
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
        force: bool | Unset = False,
    ) -> Response[ComponentViewFull | HTTPValidationError]:
        """Disable

         Disable a component and delete its downloaded file. Refused (409) while a
        profile names it or a zPod not DELETED holds it, unless force=true.

        Args:
            id (str):
            force (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[ComponentViewFull | HTTPValidationError]
        """

        kwargs = self._get_kwargs(
            id=id,
            force=force,
        )

        response = self.client.get_httpx_client().request(
            **kwargs,
        )

        return self._build_response(response=response)

    def sync(
        self,
        id: str,
        *,
        force: bool | Unset = False,
    ) -> ComponentViewFull | HTTPValidationError | None:
        """Disable

         Disable a component and delete its downloaded file. Refused (409) while a
        profile names it or a zPod not DELETED holds it, unless force=true.

        Args:
            id (str):
            force (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            ComponentViewFull | HTTPValidationError
        """

        return self.sync_detailed(
            id=id,
            force=force,
        ).parsed

    async def asyncio_detailed(
        self,
        id: str,
        *,
        force: bool | Unset = False,
    ) -> Response[ComponentViewFull | HTTPValidationError]:
        """Disable

         Disable a component and delete its downloaded file. Refused (409) while a
        profile names it or a zPod not DELETED holds it, unless force=true.

        Args:
            id (str):
            force (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[ComponentViewFull | HTTPValidationError]
        """

        kwargs = self._get_kwargs(
            id=id,
            force=force,
        )

        response = await self.client.get_async_httpx_client().request(**kwargs)

        return self._build_response(response=response)

    async def asyncio(
        self,
        id: str,
        *,
        force: bool | Unset = False,
    ) -> ComponentViewFull | HTTPValidationError | None:
        """Disable

         Disable a component and delete its downloaded file. Refused (409) while a
        profile names it or a zPod not DELETED holds it, unless force=true.

        Args:
            id (str):
            force (bool | Unset):  Default: False.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            ComponentViewFull | HTTPValidationError
        """

        return (
            await self.asyncio_detailed(
                id=id,
                force=force,
            )
        ).parsed
