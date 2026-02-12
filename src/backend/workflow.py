"""
Workflow module using LangGraph to orchestrate 4 agents for Azure task processing.
"""

from typing import List, TypedDict
import os
from langchain_openai import AzureChatOpenAI
from langgraph.graph import StateGraph, START, END
from openai import azure_ad_token_provider
from util import Util
from prompt.prompt import PromptLoader
from state import AgentState
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from dotenv import load_dotenv
from state import Plan, Task, AzCliToolCodeResult
from az_cli import AzCliTool


load_dotenv()  # Load environment variables from .env file


# Initialize PromptLoader and LLM
prompt_loader = PromptLoader()



def prompt_optimizer_agent(state: AgentState) -> AgentState:
    """
    Optimize the user's input prompt.

    Loads the optimize_user_prompt system prompt and refines the user input.
    """
    system_prompt = prompt_loader.load_prompt("optimize_user_prompt")

    messages = ChatPromptTemplate.from_messages(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=state.user_prompt)
            ]
    )

    llm = Util.create_llm()

    chain = messages | llm

    llm_result: AIMessage = chain.invoke({})

    result = llm_result.content

    return {
        'optimized_prompt': result
    }


def planner_agent(state: AgentState) -> AgentState:
    """
    Create an execution plan from the optimized prompt.

    Loads the task_planner system prompt and creates a structured plan.
    """
    system_prompt = prompt_loader.load_prompt("task_planner")
    optimized_user_prompt = state.optimized_prompt

    messages = ChatPromptTemplate.from_messages(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=optimized_user_prompt)
            ]   
        )
    
    llm = Util.create_llm()
    
    llm = llm.with_structured_output(Plan)
    

    chain = messages | llm

    llm_result = chain.invoke({})

    tasks: List[Task] = llm_result.tasks if llm_result.tasks else Plan(tasks=[])
    
    plan = Plan(tasks=tasks)

    plan_json = plan.model_dump_json(indent=2)

    return {
        'plan': plan,
        'current_run_result': plan_json
    }



def task_runner_agent(state: AgentState) -> AgentState:
    """
    Execute the tasks based on the validated plan.

    Loads the fill_missing_values system prompt to guide task execution.
    """
    for task in state.plan.tasks:
            if task.task_type == "az_cli":
                
                azcli = AzCliTool()

                result: AzCliToolCodeResult = azcli.run(task.prompt)
                
                if result.is_successful:
                    state.current_run_result = result.stdout
                else:
                    state.current_run_result = result.error

            else:
                state.current_run_result = f"Unsupported task type: {task.task_type}"


def run_error_fix_loop_agent(state: AgentState):
    pass



def create_workflow():
    """
    Create and compile the LangGraph workflow with 4 agents.

    Returns:
        The compiled workflow graph.
    """
    # Create the state graph
    workflow = StateGraph(AgentState)

    # Add nodes for each agent
    workflow.add_node("prompt_optimizer", prompt_optimizer_agent)
    workflow.add_node("planner", planner_agent)
    # workflow.add_node("fill_missing_value", fill_missing_value_agent)
    workflow.add_node("task_runner", task_runner_agent)
    workflow.add_node("error_fix_loop", run_error_fix_loop_agent)

    # Define the flow: START → optimizer → planner → fill_missing → runner → END
    workflow.add_edge(START, "prompt_optimizer")
    workflow.add_edge("prompt_optimizer", "planner")
    # workflow.add_edge("planner", "fill_missing_value")
    # workflow.add_edge("fill_missing_value", "task_runner")
    workflow.add_edge("planner", "task_runner")
    workflow.add_edge("task_runner", "error_fix_loop")
    workflow.add_edge("error_fix_loop", END)

    # Compile the workflow
    return workflow.compile()



if __name__ == "__main__":
    workflow = create_workflow()
    initial_state = AgentState(user_prompt="Create a new Azure VM with Ubuntu 20.04 in the East US region.")

    for event in  workflow.stream(initial_state):
        print(event)

    pass




# def fill_missing_value_agent(state: AgentState) -> AgentState:
#     """
#     Identify and fill missing values in the plan.

#     Loads the fill_missing_values system prompt to validate and complete the plan.
#     """
#     system_prompt = prompt_loader.load_prompt("fill_missing_values")

#     messages = ChatPromptTemplate.from_messages(
#             [
#                 SystemMessage(content=system_prompt),
#                 HumanMessage(content=state.optimized_prompt)
#             ]
#     )

#     chain = messages | llm

#     return state
