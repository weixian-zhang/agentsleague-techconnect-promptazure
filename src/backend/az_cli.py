
from langchain_mcp_adapters.tools import load_mcp_tools
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_core.tools import BaseTool
from contextlib import asynccontextmanager
import json
import os
from state import AzCliToolCodeResult
import subprocess
from typing import AsyncGenerator, List

class AzCliTool:

    async def execute(self, prompt: str) -> AzCliToolCodeResult:
        """Asynchronously generate Azure CLI command from the given prompt."""

        az_cli_mcp_tool_name = "extension_cli_generate"

        # get az_cli tool only from the loaded MCP tools
        async with self.az_mcp_session() as session:

            # Load the MCP tools into a list of LangChain BaseTool objects
            langchain_tools: list[BaseTool] = await load_mcp_tools(session)

            # Format tools for Azure OpenAI
            tools = [tool for tool in langchain_tools if tool.name == az_cli_mcp_tool_name]

            assert tools, "Error at Azure MCP tools, no Azure CLI generation tool found."
            assert len(tools) == 1, "Error at Azure MCP tools, expected exactly one Azure CLI generation tool."

            azcli = tools[0]

            cmd_result = await azcli.ainvoke(input={
                    "intent": prompt,
                    "cli-type": "az"
                })
            

            ok, stdout, stderr = self.execute_cmd(cmd_result)


            if not ok:
                return AzCliToolCodeResult(is_successful=False, stdout=stdout, error=stderr)
            

            return AzCliToolCodeResult(is_successful=True, stdout=stdout, error=stderr)

        
        
    @asynccontextmanager
    async def az_mcp_session(self) -> AsyncGenerator[ClientSession, None]:
        """
        Context manager that provides an MCP ClientSession.
        
        Usage:
            async with az_mcp_session() as session:
                # Use the session here
        
        Yields:
            ClientSession: The MCP ClientSession
        """
        
        server_params = StdioServerParameters(
                command="npx",
                args=["-y", "@azure/mcp@latest", "server", "start"],
                env=None
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session



    def execute_cmd(self, command: str) -> List[bool, str, str]:
        """Execute the given Azure CLI command and return the result."""

        try:

           # Azure authn with service principal
            client_id = os.getenv("AZURE_CLIENT_ID")
            client_secret = os.getenv("AZURE_CLIENT_SECRET")
            tenant_id = os.getenv("AZURE_TENANT_ID")
            
            # subscription_id = os.getenv("AZURE_SUBSCRIPTION_ID")
            az_login = f"az login --service-principal -u {client_id} -p {client_secret} --tenant {tenant_id} --output none"

            command_to_run = az_login + ';' + command

            # Start an interactive bash shell
            process = subprocess.Popen(
                command_to_run,
                shell=True,
                executable='/bin/bash',
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = process.communicate(timeout=5)

            is_successful = True if not stderr else False

            return [is_successful, stdout, stderr]
        
        except Exception as e:
            return [False, "", str(e)]



if __name__ == "__main__":
    import asyncio

    async def main():
        az_cli_tool = AzCliTool()

        prompt_1 = "create a new Function app named <function_app_name> in resource group <resource_group_name> with Docker container using existing Storage account name 'strgcwhd' "
        prompt_2 = "create new VM name <vm_name_1> in virtual network <virtual_network_name_1> in subnet <subnet_name_1> in resource group 'rg-production-eastus' with VM size <vm_size> and vm image <vm_image>"

        result: AzCliToolCodeResult = await az_cli_tool.ainvoke({
            "prompt": prompt_2
        })
        # azcli: 'az vm create --resource-group rg-production-eastus --name <vm_name_1> --vnet-name <virtual_network_name_1> --subnet <subnet_name_1> --image <vm_image> --size <vm_size> --generate-ssh-keys'
        result.commands[0]

        az_shell = AzShell()
        result = await az_shell.ainvoke(result.commands[0], timeout=1)
        print(result)

    asyncio.run(main())