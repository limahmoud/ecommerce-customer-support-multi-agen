from typing import TypedDict, NotRequired
from langgraph.graph import MessagesState


class SupportState(MessagesState):
    """
    Shared state for the customer support multi-agent system.

    User identity must come from the authenticated API user,
    never from LLM-generated tool arguments.
    """

    customer_id: int
    actor_user_id: NotRequired[int]
    actor_role: NotRequired[str]
    actor_email: NotRequired[str]
