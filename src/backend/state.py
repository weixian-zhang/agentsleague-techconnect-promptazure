from pydantic import BaseModel, Field
from typing import Any

class Task(BaseModel):
    task_id: str = Field(default="", description="Unique identifier for the task")
    description: str = Field(default="", description="Brief description of the task")
    task_type: str = Field(default='az_cli', description="The type of task: az_cli, python, deep_research, bash")   
    prompt: str = Field(default="", description="The prompt describing the task to be accomplished")


class Plan(BaseModel):
    tasks: list[Task] = Field(default_factory=list, description="List of tasks that form the plan")


class AzCliToolCodeResult(BaseModel):
    is_successful: bool = Field(..., description="Indicates if the command execution was successful.")
    stdout: str = Field(..., description="The standard output from the command execution.")
    error: str = Field(..., description="The error message from the command execution, if any.")


class AgentState(BaseModel):
    user_prompt: str = Field(default="", description="The original user input describing the task")
    optimized_prompt: str = Field(default="", description="The optimized prompt after processing the user input")
    plan: Plan = Field(default=Plan(), description="The plan generated from the optimized prompt")
    current_run_result: Any = Field(default=None, description="The result of the most recently executed task, can be of any type depending on the task")