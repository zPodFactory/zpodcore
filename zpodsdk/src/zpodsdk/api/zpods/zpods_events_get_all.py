from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.zpod_event_view import ZpodEventView
from ...types import UNSET, Response, Unset


class ZpodsEventsGetAll:
    def __init__(self, client: AuthenticatedClient | Client) -> None:
        self.client = client

    def _get_kwargs(
        self,
        id: str,
        *,
        after_id: int | None | Unset = UNSET,
        before_id: int | None | Unset = UNSET,
        kind: None | str | Unset = UNSET,
        action: None | str | Unset = UNSET,
        limit: int | Unset = 500,
    ) -> dict[str, Any]:

        params: dict[str, Any] = {}

        json_after_id: int | None | Unset
        if isinstance(after_id, Unset):
            json_after_id = UNSET
        else:
            json_after_id = after_id
        params["after_id"] = json_after_id

        json_before_id: int | None | Unset
        if isinstance(before_id, Unset):
            json_before_id = UNSET
        else:
            json_before_id = before_id
        params["before_id"] = json_before_id

        json_kind: None | str | Unset
        if isinstance(kind, Unset):
            json_kind = UNSET
        else:
            json_kind = kind
        params["kind"] = json_kind

        json_action: None | str | Unset
        if isinstance(action, Unset):
            json_action = UNSET
        else:
            json_action = action
        params["action"] = json_action

        params["limit"] = limit

        params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

        _kwargs: dict[str, Any] = {
            "method": "get",
            "url": "/zpods/{id}/events".format(
                id=quote(str(id), safe=""),
            ),
            "params": params,
        }

        return _kwargs

    def _parse_response(
        self, *, response: httpx.Response
    ) -> HTTPValidationError | list[ZpodEventView] | None:
        if response.status_code == 200:
            response_200 = []
            _response_200 = response.json()
            for response_200_item_data in _response_200:
                response_200_item = ZpodEventView.from_dict(response_200_item_data)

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
    ) -> Response[HTTPValidationError | list[ZpodEventView]]:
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
        after_id: int | None | Unset = UNSET,
        before_id: int | None | Unset = UNSET,
        kind: None | str | Unset = UNSET,
        action: None | str | Unset = UNSET,
        limit: int | Unset = 500,
    ) -> Response[HTTPValidationError | list[ZpodEventView]]:
        """zPod Events Get All

        Args:
            id (str):
            after_id (int | None | Unset): Only events with a higher id (polling)
            before_id (int | None | Unset): Only events with a lower id (paging back)
            kind (None | str | Unset): action, operation or step
            action (None | str | Unset): Action prefix, e.g. network or disk.add
            limit (int | Unset):  Default: 500.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | list[ZpodEventView]]
        """

        kwargs = self._get_kwargs(
            id=id,
            after_id=after_id,
            before_id=before_id,
            kind=kind,
            action=action,
            limit=limit,
        )

        response = self.client.get_httpx_client().request(
            **kwargs,
        )

        return self._build_response(response=response)

    def sync(
        self,
        id: str,
        *,
        after_id: int | None | Unset = UNSET,
        before_id: int | None | Unset = UNSET,
        kind: None | str | Unset = UNSET,
        action: None | str | Unset = UNSET,
        limit: int | Unset = 500,
    ) -> HTTPValidationError | list[ZpodEventView] | None:
        """zPod Events Get All

        Args:
            id (str):
            after_id (int | None | Unset): Only events with a higher id (polling)
            before_id (int | None | Unset): Only events with a lower id (paging back)
            kind (None | str | Unset): action, operation or step
            action (None | str | Unset): Action prefix, e.g. network or disk.add
            limit (int | Unset):  Default: 500.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | list[ZpodEventView]
        """

        return self.sync_detailed(
            id=id,
            after_id=after_id,
            before_id=before_id,
            kind=kind,
            action=action,
            limit=limit,
        ).parsed

    async def asyncio_detailed(
        self,
        id: str,
        *,
        after_id: int | None | Unset = UNSET,
        before_id: int | None | Unset = UNSET,
        kind: None | str | Unset = UNSET,
        action: None | str | Unset = UNSET,
        limit: int | Unset = 500,
    ) -> Response[HTTPValidationError | list[ZpodEventView]]:
        """zPod Events Get All

        Args:
            id (str):
            after_id (int | None | Unset): Only events with a higher id (polling)
            before_id (int | None | Unset): Only events with a lower id (paging back)
            kind (None | str | Unset): action, operation or step
            action (None | str | Unset): Action prefix, e.g. network or disk.add
            limit (int | Unset):  Default: 500.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            Response[HTTPValidationError | list[ZpodEventView]]
        """

        kwargs = self._get_kwargs(
            id=id,
            after_id=after_id,
            before_id=before_id,
            kind=kind,
            action=action,
            limit=limit,
        )

        response = await self.client.get_async_httpx_client().request(**kwargs)

        return self._build_response(response=response)

    async def asyncio(
        self,
        id: str,
        *,
        after_id: int | None | Unset = UNSET,
        before_id: int | None | Unset = UNSET,
        kind: None | str | Unset = UNSET,
        action: None | str | Unset = UNSET,
        limit: int | Unset = 500,
    ) -> HTTPValidationError | list[ZpodEventView] | None:
        """zPod Events Get All

        Args:
            id (str):
            after_id (int | None | Unset): Only events with a higher id (polling)
            before_id (int | None | Unset): Only events with a lower id (paging back)
            kind (None | str | Unset): action, operation or step
            action (None | str | Unset): Action prefix, e.g. network or disk.add
            limit (int | Unset):  Default: 500.

        Raises:
            errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
            httpx.TimeoutException: If the request takes longer than Client.timeout.

        Returns:
            HTTPValidationError | list[ZpodEventView]
        """

        return (
            await self.asyncio_detailed(
                id=id,
                after_id=after_id,
                before_id=before_id,
                kind=kind,
                action=action,
                limit=limit,
            )
        ).parsed
