"""
Workflow module using LangGraph to orchestrate 4 agents for Azure task processing.
"""

from typing import TypedDict
import os
from langchain_openai import AzureChatOpenAI
from langgraph.graph import StateGraph, START, END
from prompt.prompt import PromptLoader
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file

# Define the state structure for the workflow
class WorkflowState(TypedDict):
    """State object passed through the workflow."""

    user_input: str
    optimized_prompt: str
    plan: str
    missing_values: str
    execution_result: str


# Initialize PromptLoader and LLM
prompt_loader = PromptLoader()
llm = AzureChatOpenAI(
                    deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
                    model=os.getenv("AZURE_OPENAI_MODEL_NAME"),
                    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
                    temperature=0.0
                )


def prompt_optimizer_agent(state: WorkflowState) -> WorkflowState:
    """
    Optimize the user's input prompt.

    Loads the optimize_user_prompt system prompt and refines the user input.
    """
    system_prompt = prompt_loader.load_prompt("optimize_user_prompt")

    response = llm.invoke(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": state["user_input"]},
        ]
    )

    state["optimized_prompt"] = response.content
    return state


def planner_agent(state: WorkflowState) -> WorkflowState:
    """
    Create an execution plan from the optimized prompt.

    Loads the task_planner system prompt and creates a structured plan.
    """
    system_prompt = prompt_loader.load_prompt("task_planner")

    response = llm.invoke(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": state["optimized_prompt"]},
        ]
    )

    state["plan"] = response.content
    return state


def fill_missing_value_agent(state: WorkflowState) -> WorkflowState:
    """
    Identify and fill missing values in the plan.

    Loads the fill_missing_values system prompt to validate and complete the plan.
    """
    system_prompt = prompt_loader.load_prompt("fill_missing_values")

    response = llm.invoke(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": state["plan"]},
        ]
    )

    state["missing_values"] = response.content
    return state


def task_runner_agent(state: WorkflowState) -> WorkflowState:
    """
    Execute the tasks based on the validated plan.

    Loads the fill_missing_values system prompt to guide task execution.
    """
    system_prompt = prompt_loader.load_prompt("fill_missing_values")

    response = llm.invoke(
        [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"Execute the following validated plan:\n{state['missing_values']}",
            },
        ]
    )

    state["execution_result"] = response.content
    return state


def create_workflow():
    """
    Create and compile the LangGraph workflow with 4 agents.

    Returns:
        The compiled workflow graph.
    """
    # Create the state graph
    workflow = StateGraph(WorkflowState)

    # Add nodes for each agent
    workflow.add_node("prompt_optimizer", prompt_optimizer_agent)
    workflow.add_node("planner", planner_agent)
    workflow.add_node("fill_missing_value", fill_missing_value_agent)
    workflow.add_node("task_runner", task_runner_agent)

    # Define the flow: START → optimizer → planner → fill_missing → runner → END
    workflow.add_edge(START, "prompt_optimizer")
    workflow.add_edge("prompt_optimizer", "planner")
    workflow.add_edge("planner", "fill_missing_value")
    workflow.add_edge("fill_missing_value", "task_runner")
    workflow.add_edge("task_runner", END)

    # Compile the workflow
    return workflow.compile()


# Initialize the workflow
workflow_graph = create_workflow()


def run_workflow(user_input: str) -> WorkflowState:
    """
    Run the workflow with the given user input.

    Args:
        user_input: The user's task description.

    Returns:
        The final workflow state with all results.
    """
    initial_state = WorkflowState(
        user_input=user_input,
        optimized_prompt="",
        plan="",
        missing_values="",
        execution_result="",
    )

    return workflow_graph.invoke(initial_state)
