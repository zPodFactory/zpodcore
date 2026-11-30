from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.retention_view import RetentionView
from ...types import UNSET, Response, Unset


class SettingsRetention:
    def __init__(self, client: AuthenticatedClient | Client) -> None:
        self.client = client

    def _get_kwargs(
        self,
        *,
        days: int | None | Unset = UNSET,
        name: None | str | Unset = UNSET,
    ) -> dict[str, Any]:

        params: dict[str, Any] = {}

        json_days: int | None | Unset
        if isinstance(days, Unset):
            json_days = UNSET
        else:
            json_days = days
        params["days"] = json_days

        json_name: None | str | Unset
        if isinstance(name, Unset):
            json_name = UNSET
        else:
            json_name = name
        params["name"] = json_name

        params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

        _kwargs: dict[str, Any] = {
            "method": "get",
            "url": "/settings/retention",
            "params": params,
        }

        return _kwargs

    def _parse_response(
        self, *, response: httpx.Response
    ) -> HTTPValidationError | list[RetentionView] | None:
        if response.status_code == 200:
            response_200 = []
            _response_200 = response.json()
            for response_200_item_data in _response_200:
                response_200_item = RetentionView.from_dict(response_200_item_data)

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
    ) -> Response[HTTPValidationError | list[RetentionView]]:
        return Response(
            status_code=HTTPStatus(response.status_code),
            content=response.content,
            headers=response.headers,
            parsed=self._parse_response(response=response),
        )

    def sync_detailed(
        self,
        *,
        days: int | None | Unset = UNSET,
        name: None | str | Unset = UNSET,
    ) -> Response[HTTPValidationError | list[RetentionView]]:
        """Retention

         What each retention setting keeps today: rows, their oldest time, the
        table's size; with name and days, how many rows that value would drop.

        Args:
            days (int | None | Unset):
            name (None | str | Unset):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | list[RetentionView]]
        """

        kwargs = self._get_kwargs(
            days=days,
            name=name,
        )

        response = self.client.get_httpx_client().request(
            **kwargs,
        )

        return self._build_response(response=response)

    def sync(
        self,
        *,
        days: int | None | Unset = UNSET,
        name: None | str | Unset = UNSET,
    ) -> HTTPValidationError | list[RetentionView] | None:
        """Retention

         What each retention setting keeps today: rows, their oldest time, the
        table's size; with name and days, how many rows that value would drop.

        Args:
            days (int | None | Unset):
            name (None | str | Unset):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | list[RetentionView]
        """

        return self.sync_detailed(
            days=days,
            name=name,
        ).parsed

    async def asyncio_detailed(
        self,
        *,
        days: int | None | Unset = UNSET,
        name: None | str | Unset = UNSET,
    ) -> Response[HTTPValidationError | list[RetentionView]]:
        """Retention

         What each retention setting keeps today: rows, their oldest time, the
        table's size; with name and days, how many rows that value would drop.

        Args:
            days (int | None | Unset):
            name (None | str | Unset):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | list[RetentionView]]
        """

        kwargs = self._get_kwargs(
            days=days,
            name=name,
        )

        response = await self.client.get_async_httpx_client().request(**kwargs)

        return self._build_response(response=response)

    async def asyncio(
        self,
        *,
        days: int | None | Unset = UNSET,
        name: None | str | Unset = UNSET,
    ) -> HTTPValidationError | list[RetentionView] | None:
        """Retention

         What each retention setting keeps today: rows, their oldest time, the
        table's size; with name and days, how many rows that value would drop.

        Args:
            days (int | None | Unset):
            name (None | str | Unset):

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | list[RetentionView]
        """

        return (
            await self.asyncio_detailed(
                days=days,
                name=name,
            )
        ).parsed
