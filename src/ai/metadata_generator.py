"""
AI-powered metadata generation using LangChain.
"""

import logging
from typing import Dict, Any, Optional, List
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableSequence
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field

from config.settings import settings

logger = logging.getLogger(__name__)


class MetadataSchema(BaseModel):
    """Schema for document metadata."""
    title: str = Field(description="The title of the article or paper")
    author: str = Field(description="The author(s) of the article or paper")
    date: Optional[str] = Field(None, description="The publication date of the article or paper")
    url: Optional[str] = Field(None, description="The URL of the article or paper, with unnecessary query parameters removed")
    publication: Optional[str] = Field(None, description="The name of the publication where the article appeared")
    tags: Optional[List[str]] = Field(None, description="A list of 10 relevant keywords/tags, all lowercase, in kebab-case")
    content_type: str = Field(description="The type of content")


def get_chat_model(model_name: str = "openai/gpt-4o") -> ChatOpenAI:
    """
    Get configured chat model.
    
    Args:
        model_name: Name of the model to use
        
    Returns:
        Configured ChatOpenAI instance
    """
    return ChatOpenAI(
        model_name=model_name,
        temperature=0,
        openai_api_key=settings.OPENROUTER_API_KEY,
        openai_api_base=settings.OPENROUTER_BASE_URL,
        default_headers={
            "HTTP-Referer": "https://localhost:3000/",
            "X-Title": "Metadata Generator",
        },
    )


async def generate_metadata(full_text: str, initial_metadata: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate enhanced metadata using AI.
    
    Args:
        full_text: Full text of the document
        initial_metadata: Initial metadata to enhance
        
    Returns:
        Enhanced metadata
    """
    prompt = PromptTemplate.from_template("""
    Given the following metadata and full article or paper:
    metadata: {initial_metadata}
    article: {full_text}

    Please improve and normalize this metadata. Add any missing fields that you can infer from the existing information.
    Ensure the following fields are present if possible:
    - title
    - author
    - date (the date the article was published)
    - url (remove unnecessary query parameters from the url)
    - publication
    - tags (a list of relevant keywords/tags, all lower case, kebab case, generate 10 tags)
    - content_type (article, science_paper, pdf)
    """)
    
    try:
        chat_model = get_chat_model()
        output_parser = PydanticOutputParser(pydantic_object=MetadataSchema)
        
        chain = RunnableSequence(prompt, chat_model, output_parser)
        
        result = await chain.ainvoke({
            "initial_metadata": str(initial_metadata),
            "full_text": full_text,
        })
        
        # Convert the Pydantic model back to a dictionary
        return result.dict()
        
    except Exception as e:
        logger.error("Error generating metadata: %s", e)
        # Return initial metadata if AI generation fails
        return initial_metadata