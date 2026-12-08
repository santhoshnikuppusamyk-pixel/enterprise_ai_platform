from typing import Any

import httpx

class CRMConnectorError(Exception):

    pass

class BaseCRMConnector:

    def __init__(

        self,

        access_token: str,

        base_url: str,

        timeout: float = 20.0,

    ):

        if not access_token:

            raise ValueError("Access token is required")

        self.access_token = access_token

        self.base_url = base_url.rstrip("/")

        self.timeout = timeout

    async def get(

        self,

        endpoint: str,

        params: dict[str, Any] | None = None,

    ) -> dict[str, Any]:

        headers = {

            "Authorization": f"Bearer {self.access_token}",

            "Accept": "application/json",

        }

        try:

            async with httpx.AsyncClient(timeout=self.timeout) as client:

                response = await client.get(

                    f"{self.base_url}/{endpoint.lstrip('/')}",

                    headers=headers,

                    params=params,

                )

                response.raise_for_status()

                return response.json()

        except httpx.HTTPStatusError as exc:

            raise CRMConnectorError(

                f"CRM API returned HTTP {exc.response.status_code}"

            ) from exc

        except httpx.RequestError as exc:

            raise CRMConnectorError(

                "Unable to connect to CRM provider"

            ) from exc

class HubSpotConnector(BaseCRMConnector):

    def __init__(self, access_token: str):

        super().__init__(

            access_token=access_token,

            base_url="https://api.hubapi.com",

        )

    async def get_contacts(

        self,

        limit: int = 100,

    ) -> dict[str, Any]:

        return await self.get(

            "/crm/v3/objects/contacts",

            params={"limit": min(max(limit, 1), 100)},

        )

    async def get_companies(

        self,

        limit: int = 100,

    ) -> dict[str, Any]:

        return await self.get(

            "/crm/v3/objects/companies",

            params={"limit": min(max(limit, 1), 100)},

        )

class SalesforceConnector(BaseCRMConnector):

    def __init__(

        self,

        access_token: str,

        instance_url: str,

    ):

        if not instance_url.startswith("https://"):

            raise ValueError("A valid HTTPS Salesforce instance URL is required")

        super().__init__(

            access_token=access_token,

            base_url=f"{instance_url.rstrip('/')}/services/data/v59.0",

        )

    async def query(self, soql: str) -> dict[str, Any]:

        if not soql.strip():

            raise ValueError("SOQL query cannot be empty")

        return await self.get(

            "/query",

            params={"q": soql},

        )

    async def get_accounts(self, limit: int = 100) -> dict[str, Any]:

        safe_limit = min(max(limit, 1), 200)

        soql = (

            "SELECT Id, Name, Type, Industry "

            f"FROM Account LIMIT {safe_limit}"

        )

        return await self.query(soql)

    async def get_contacts(self, limit: int = 100) -> dict[str, Any]:

        safe_limit = min(max(limit, 1), 200)

        soql = (

            "SELECT Id, FirstName, LastName, Email, AccountId "

            f"FROM Contact LIMIT {safe_limit}"

        )

        return await self.query(soql)