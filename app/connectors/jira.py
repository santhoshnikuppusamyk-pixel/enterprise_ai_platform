import asyncio

from typing import Any

import httpx

class JiraConnectorError(Exception):

    """Raised when Jira API operations fail."""

class JiraConnector:

    """

    Jira Cloud REST API connector.

    Uses an OAuth 2.0 access token and Atlassian cloud ID.

    Supports project retrieval, issue pagination and rate-limit retries.

    """

    def __init__(

        self,

        cloud_id: str,

        access_token: str,

        timeout: float = 30.0,

        max_retries: int = 3,

    ):

        if not cloud_id or not access_token:

            raise ValueError("Jira cloud_id and access_token are required")

        self.base_url = (

            f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3"

        )

        self.access_token = access_token

        self.timeout = timeout

        self.max_retries = max_retries

    async def _get(

        self,

        endpoint: str,

        params: dict | None = None,

    ) -> dict[str, Any]:

        headers = {

            "Authorization": f"Bearer {self.access_token}",

            "Accept": "application/json",

        }

        async with httpx.AsyncClient(

            timeout=self.timeout,

            headers=headers,

        ) as client:

            for attempt in range(self.max_retries + 1):

                try:

                    response = await client.get(

                        f"{self.base_url}{endpoint}",

                        params=params,

                    )

                    if response.status_code == 429:

                        if attempt == self.max_retries:

                            raise JiraConnectorError(

                                "Jira rate limit exceeded after retries"

                            )

                        retry_after = response.headers.get(

                            "Retry-After", "2"

                        )

                        try:

                            delay = min(float(retry_after), 30.0)

                        except ValueError:

                            delay = 2.0

                        await asyncio.sleep(delay)

                        continue

                    if response.status_code in (500, 502, 503, 504):

                        if attempt == self.max_retries:

                            raise JiraConnectorError(

                                "Jira service unavailable after retries"

                            )

                        await asyncio.sleep(min(2 ** attempt, 10))

                        continue

                    if response.status_code in (401, 403):

                        raise JiraConnectorError(

                            "Jira authentication or permission failed"

                        )

                    response.raise_for_status()

                    return response.json()

                except httpx.TimeoutException as exc:

                    if attempt == self.max_retries:

                        raise JiraConnectorError(

                            "Jira request timed out"

                        ) from exc

                    await asyncio.sleep(min(2 ** attempt, 10))

                except httpx.HTTPStatusError as exc:

                    raise JiraConnectorError(

                        f"Jira API returned HTTP {exc.response.status_code}"

                    ) from exc

                except httpx.RequestError as exc:

                    if attempt == self.max_retries:

                        raise JiraConnectorError(

                            "Unable to connect to Jira"

                        ) from exc

                    await asyncio.sleep(min(2 ** attempt, 10))

        raise JiraConnectorError("Jira request failed")

    async def get_projects(self) -> list[dict[str, Any]]:

        """Retrieve accessible Jira projects."""

        result = await self._get(

            "/project/search",

            params={"maxResults": 100},

        )

        return result.get("values", [])

    async def get_issues(

        self,

        jql: str = "ORDER BY created DESC",

        page_size: int = 100,

    ) -> list[dict[str, Any]]:

        """

        Retrieve Jira issues using nextPageToken pagination.

        """

        issues = []

        next_page_token = None

        while True:

            params = {

                "jql": jql,

                "maxResults": min(page_size, 100),

                "fields": (

                    "summary,description,status,assignee,reporter,"

                    "created,updated,project,issuetype,priority"

                ),

            }

            if next_page_token:

                params["nextPageToken"] = next_page_token

            result = await self._get("/search/jql", params=params)

            issues.extend(result.get("issues", []))

            if result.get("isLast", True):

                break

            next_page_token = result.get("nextPageToken")

            if not next_page_token:

                break

        return issues

    async def test_connection(self) -> dict[str, Any]:

        """Check whether the Jira connection is working."""

        result = await self._get("/myself")

        return {

            "connected": True,

            "account_id": result.get("accountId"),

            "display_name": result.get("displayName"),

        }

