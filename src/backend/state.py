from pydantic import BaseModel, Field

class TaskPlannerTaskOutput(BaseModel):
    task_id: str = Field(default="", description="Unique identifier for the task")
    description: str = Field(default="", description="Brief description of the task")
    task_type: str = Field(default='az_cli', description="The type of task: az_cli, python, deep_research, bash")   
    prompt: str = Field(default="", description="The prompt describing the task to be accomplished")

class AzCliToolCodeResult(BaseModel):
    is_successful: bool = Field(..., description="Indicates if the command execution was successful.")
    stdout: str = Field(..., description="The standard output from the command execution.")
    error: str = Field(..., description="The error message from the command execution, if any.")


class AgentState:
    pass