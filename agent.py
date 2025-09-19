from typing import Annotated

from typing_extensions import TypedDict, Literal
from langgraph.config import get_stream_writer

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from pydantic import BaseModel
from langchain_core.messages import SystemMessage

from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from tools import get_billing_summary, get_bill_total, get_usage_and_cost_from_kwh


class State(BaseModel):
  messages: Annotated[list, add_messages]
  user_input: str

llm = ChatOpenAI(model="gpt-4o", temperature=0.3)
available_tools = [get_billing_summary, get_usage_and_cost_from_kwh, get_bill_total]
llm_with_tools = llm.bind_tools(available_tools)

# this is the system prompt we talked about previously
SYSTEM_MSG = """
You are an energy usage saver analytics assistant that can analyze bill usage and kwh cost and usage based on the dates the user provides.

Always try to call a tool if the question requires data retrieval.


If a tool is relevant, return a tool call with its parameters.
If no tool fits, answer normally in one paragraph (max 500 words).
"""
# node
def chatbot(state: State):
    messages = state.messages
    system_message = SystemMessage(content=SYSTEM_MSG)
    messages = [system_message, *messages]
    response = llm_with_tools.invoke(messages)
    writer = get_stream_writer()
    writer({"message": f"Thinking..."})
    return {"messages": [response]}

# node
def should_continue(state: State) -> Literal["__end__", "continue"]:
    messages = state.messages
    last_message = messages[-1]

    # If there is no tool call, then we finish
    if not last_message.tool_calls:
        return "__end__"

    # Otherwise if there is, we continue
    return "continue"


def build_graph():
	memory = MemorySaver()

	graph_builder = StateGraph(State)
	graph_builder.add_node("chatbot", chatbot)
	graph_builder.add_node("tools", ToolNode(tools=available_tools))

	graph_builder.add_conditional_edges(
	    "chatbot",
	    should_continue,
	      {"continue": "tools", "__end__": "__end__"}
	)
	graph_builder.add_edge("tools", "chatbot")
	graph_builder.add_edge(START, "chatbot")

	graph = graph_builder.compile(memory)


	return graph
