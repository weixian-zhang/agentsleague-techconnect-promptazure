

from langchain_openai import AzureChatOpenAI
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
import os

class Util:

    def create_llm():
        # Use DefaultAzureCredential to automatically manage authentication flow
        credential = DefaultAzureCredential()
        # Get a token provider for the Azure OpenAI scope
        # The specific scope for Azure AI services is "https://cognitiveservices.azure.com/.default"
        token_provider = get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")

        return AzureChatOpenAI(
                    azure_ad_token_provider=token_provider,
                    deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
                    model=os.getenv("AZURE_OPENAI_MODEL_NAME"),
                    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
                    temperature=0.0
                )