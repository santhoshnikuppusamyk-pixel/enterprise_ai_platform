from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from pydantic import BaseModel, Field

from app.auth.routes import get_current_user

from app.connectors.jira import JiraConnector, JiraConnectorError

from app.db.models import User

router = APIRouter(prefix="/connectors/jira", tags=["Jira Integration"])

class JiraCredentials(BaseModel):

    cloud_id: str = Field(min_length=1)

    access_token: str = Field(min_length=1)

class JiraIssueRequest(JiraCredentials):

    jql: str = "ORDER BY created DESC"

    page_size: int = Field(default=100, ge=1, le=100)

def create_connector(credentials: JiraCredentials) -> JiraConnector:

    return JiraConnector(

        cloud_id=credentials.cloud_id,

        access_token=credentials.access_token,

    )

@router.post("/test")

async def test_jira_connection(

    credentials: JiraCredentials,

    current_user: User = Depends(get_current_user),

) -> dict[str, Any]:

    try:

        connector = create_connector(credentials)

        result = await connector.test_connection()

        return {

            "tenant_id": str(current_user.tenant_id),

            "provider": "jira",

            **result,

        }

    except JiraConnectorError as exc:

        raise HTTPException(status_code=502, detail=str(exc))

@router.post("/projects")

async def get_jira_projects(

    credentials: JiraCredentials,

    current_user: User = Depends(get_current_user),

) -> dict[str, Any]:

    try:

        connector = create_connector(credentials)

        projects = await connector.get_projects()

        return {

            "tenant_id": str(current_user.tenant_id),

            "provider": "jira",

            "total": len(projects),

            "projects": projects,

        }

    except JiraConnectorError as exc:

        raise HTTPException(status_code=502, detail=str(exc))

@router.post("/issues")

async def get_jira_issues(

    request: JiraIssueRequest,

    current_user: User = Depends(get_current_user),

) -> dict[str, Any]:

    try:

        connector = create_connector(request)

        issues = await connector.get_issues(

            jql=request.jql,

            page_size=request.page_size,

        )

        return {

            "tenant_id": str(current_user.tenant_id),

            "provider": "jira",

            "total": len(issues),

            "issues": issues,

        }

    except JiraConnectorError as exc:

        raise HTTPException(status_code=502, detail=str(exc))