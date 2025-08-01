"""
Document summarization pipeline using LangChain.
"""

import asyncio
import logging
from typing import List, Optional
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate

from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableSequence

from config.settings import settings

logger = logging.getLogger(__name__)

# Rate limiting constants
API_CALL_TIMESTAMPS: List[float] = []
MAX_CALLS_PER_MINUTE = 500
ONE_MINUTE = 60


async def enforce_rate_limit() -> None:
    """Enforce rate limiting for API calls."""
    now = asyncio.get_event_loop().time()
    one_minute_ago = now - ONE_MINUTE
    
    # Remove timestamps older than 1 minute
    while API_CALL_TIMESTAMPS and API_CALL_TIMESTAMPS[0] < one_minute_ago:
        API_CALL_TIMESTAMPS.pop(0)
    
    # If we've hit the rate limit, wait until we can make another request
    if len(API_CALL_TIMESTAMPS) >= MAX_CALLS_PER_MINUTE:
        oldest_timestamp = API_CALL_TIMESTAMPS[0]
        time_to_wait = ONE_MINUTE - (now - oldest_timestamp)
        await asyncio.sleep(time_to_wait)
    
    API_CALL_TIMESTAMPS.append(now)


def get_chat_model(model_name: str = "openai/gpt-4o-mini") -> ChatOpenAI:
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
            "X-Title": "Langchain Summarizer",
        },
    )


async def summarize_single_document(text: str) -> str:
    """
    Summarize a single document.
    
    Args:
        text: Text to summarize
        
    Returns:
        Summary of the text
    """
    template = """
    Using the provided context information, write a comprehensive reply to the given query. If the provided context information refer to multiple subjects with the same name, write separate answers for each subject. Use prior knowledge only if the given context didn't provide enough information.

    Summarize the purpose, key points and main findings of the article in point form. 

    The summary should include all relevant contextual information a person would need to know about the article. Use simple language that a non-expert could understand. 

    Only output the summary with no additional text or commentary.

    {text}

    Summary:
    """
    
    prompt = PromptTemplate.from_template(template)
    
    chat_model = get_chat_model()
    output_parser = StrOutputParser()
    
    chain = RunnableSequence(prompt, chat_model, output_parser)
    
    try:
        response = await chain.ainvoke({"text": text})
        return response.strip()
    except Exception as e:
        logger.error("Error summarizing document: %s", e)
        return f"Error: {type(e).__name__}"


async def combine_summaries(summaries: List[str]) -> str:
    """
    Combine multiple summaries into a single final summary.
    
    Args:
        summaries: List of summaries to combine
        
    Returns:
        Combined summary
    """
    logger.info("Combining summaries")
    
    combined_summaries = "\n\n".join(summaries)
    
    template = """
    The following text is summaries from sections of an article. Please combine these summaries into a single final summary that includes the key points from the article and any outcomes or conclusions. Focus on generating a comprehensive summary that a non-expert can understand. Explain any complex terms. Only output the final summary with no additional text or commentary. Here are the summaries:

    {text}

    Final Summary:
    """
    
    prompt = PromptTemplate.from_template(template)
    
    chat_model = get_chat_model("openai/gpt-4o")
    output_parser = StrOutputParser()
    
    chain = RunnableSequence(prompt, chat_model, output_parser)
    
    try:
        response = await chain.ainvoke({"text": combined_summaries})
        return response.strip()
    except Exception as e:
        logger.error("Error combining summaries: %s", e)
        return "Error combining summaries"


async def summarize(docs: List[Document]) -> str:
    """
    Main summarization function that handles both single and multiple documents.
    
    Args:
        docs: List of documents to summarize
        
    Returns:
        Summary of the documents
    """
    try:
        if len(docs) > 1:
            summaries = []
            for i, doc in enumerate(docs):
                logger.info("Summarizing doc %d of %d", i + 1, len(docs))
                await enforce_rate_limit()
                summary = await summarize_single_document(doc.page_content)
                summaries.append(summary)
            return await combine_summaries(summaries)
        else:
            logger.info("Summarizing single doc")
            await enforce_rate_limit()
            return await summarize_single_document(docs[0].page_content)
    except Exception as e:
        logger.error("Error in summarization: %s", e)
        return type(e).__name__