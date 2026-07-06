from langgraph.graph import END, START, StateGraph

from app.agent.nodes import (
    analyze_email_node,
    create_todo,
    detect_task,
    fetch_email,
    route_analysis,
    route_email,
    route_task,
    save_summary,
)
from app.agent.state import GmailAgentState


def build_gmail_agent_graph():
    graph = StateGraph(GmailAgentState)

    graph.add_node("fetch_email", fetch_email)
    graph.add_node("analyze_email", analyze_email_node)
    graph.add_node("detect_task", detect_task)
    graph.add_node("create_todo", create_todo)
    graph.add_node("save_summary", save_summary)

    graph.add_edge(START, "fetch_email")
    graph.add_conditional_edges(
        "fetch_email",
        route_email,
        {
            "email": "analyze_email",
            "no_email": END,
        },
    )
    graph.add_conditional_edges(
        "analyze_email",
        route_analysis,
        {
            "analyzed": "detect_task",
            "stop": END,
        },
    )
    graph.add_conditional_edges(
        "detect_task",
        route_task,
        {
            "task": "create_todo",
            "summary": "save_summary",
            "error": END,
        },
    )
    graph.add_edge("create_todo", END)
    graph.add_edge("save_summary", END)

    return graph.compile()


gmail_agent_graph = build_gmail_agent_graph()
