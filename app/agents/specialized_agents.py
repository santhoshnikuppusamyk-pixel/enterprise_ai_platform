


from typing import Any, Awaitable, Callable




class KnowledgeAgent:



    def __init__(


        self,


        search_handler: Callable[..., Awaitable[Any]],


    ):


        self.search_handler = search_handler



    async def __call__(


        self,


        message: str,


        context: dict[str, Any],


    ) -> dict[str, Any]:



        tenant_id = context.get("tenant_id")



        if not tenant_id:


            raise ValueError("Tenant context is required")



        results = await self.search_handler(


            query=message,


            tenant_id=tenant_id,


        )



        return {


            "task": "knowledge_search",


            "query": message,


            "sources": results,


        }




class OperationsAgent:



    def __init__(self, approval_manager):


        self.approval_manager = approval_manager



    async def __call__(


        self,


        message: str,


        context: dict[str, Any],


    ) -> dict[str, Any]:



        tenant_id = context.get("tenant_id")


        user_id = context.get("user_id")


        db = context.get("db")



        if not tenant_id or not user_id:


            raise ValueError("Tenant and user context are required")



        if db is None:


            raise ValueError("Database session is required")



        approval = await self.approval_manager.request(


            db=db,


            tenant_id=str(tenant_id),


            requested_by=str(user_id),


            action="enterprise_operation",


            details={"request": message},


        )



        return {


            "task": "operation_requires_approval",


            "approval": approval,


        }




class GeneralAgent:



    async def __call__(


        self,


        message: str,


        context: dict[str, Any],


    ) -> dict[str, Any]:



        return {


            "task": "general",


            "message": message,


            "answer": (


                "This request has been received. "


                "Connect a configured knowledge or operations agent "


                "for further processing."


            )
        }