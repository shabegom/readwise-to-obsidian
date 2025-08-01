"""
Blurb generation pipeline for newsletter-style summaries.
"""

import logging
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableSequence, RunnablePassthrough

from config.settings import settings

logger = logging.getLogger(__name__)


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
            "X-Title": "Blurb Generator",
        },
    )


async def blurbify(summary: str) -> str:
    """
    Generate a newsletter-style blurb from a summary.
    
    Args:
        summary: Summary to create blurb from
        
    Returns:
        Generated blurb
    """
    logger.info("Running blurbify function")
    
    blurb_prompt = """
    Imagine you are writing an email newsletter that contains links to various interesting articles and scientific papers. The goal is to share links that the audience would value reading. You didn't write the linked articles, but are sharing them.

    %% Instructions %%
    Given an article, write a very short, one sentence blurb to be used in an email newsletter. The blurb should include the context of the article and highlight why this article is interesting. It should be no longer than a single sentence. It does not need to include all the information in the article. Use this summary to craft the blurb:
    {summary}

    %% Rules %%
    - Do not invent information, use only information provided to write the newsletter blurb. Make the text factual.
    - Do not sensationalize or try to encourage readers to view the article or paper. Use simple, factual information.
    - Do not reference the name of the article or paper in the blurb. For example, do not include: as discussed in the article "The Future of Influence", A recent paper or the paper explorers.
    - Only output the blurb content, do not include any additional text. for example, do not include: Here is an example of a good blurb for the article.
    - The blurb should only include the article context and why it is interesting. It should not include any suggestion that a person reads the article.
    """
    
    blurb_template = PromptTemplate.from_template(blurb_prompt)
    
    chat_model = get_chat_model()
    output_parser = StrOutputParser()
    
    blurb_chain = RunnableSequence(blurb_template, chat_model, output_parser)
    
    critique_prompt = """
    ensure the following blurb follows these rules:
    - Blurb should be one sentence.
    - Do not invent information, use only information provided to write the blurb. Make the text factual.
    - Do not sensationalize or try to encourage readers to view the article or paper. Use simple, factual information.
    - Do not reference the name of the article or paper in the blurb. For example, do not include: as discussed in the article "The Future of Influence", A recent paper or the paper explorers.
    - Only output the blurb content, do not include any additional text. for example, do not include: Here is an example of a good blurb for the article.
    - The blurb should only include the article context and why it is interesting. It should not include any suggestion that a person reads the article.
    - The blurb should be the most important information from the article.
    - Do not include "Discover", "Read", "Learn" or any other verbs at the start of the blurb.

    %% Examples %%
    - The US Congress is holding closed-door forums on AI regulation, bringing together top experts to discuss the risks and opportunities of AI advancements, including topics such as IP issues, workforce issues, privacy, and security. The outcomes of the forums remain uncertain, but they are expected to provide insights for future legislation.
    - Fashion week is now embracing social commerce platforms like Emcee and Basic.Space to tap into the growing interest among Gen Z consumers who desire exclusive drops and the ability to buy directly from their social feeds, reflecting the influence of social media on the fashion industry's marketing and promotion.
    - Faith and spirituality play a crucial role in enhancing the mental health of Rural Appalachian Older Adults (RAOAs), providing them with a sense of peace and calm, while also exploring potential harmful effects and the importance of spiritual care training for healthcare professionals.
    - This study explores the detection and analysis of personality traits using Twitter data, focusing on the four categories of Myers-Briggs Type Indicator (MBTI) and how these traits manifest in online behavior. The researchers utilized various methods, including data processing and machine learning models, to categorize users into their respective personality types, providing insights into online-user behavior based on inherent personality traits.

    the blurb: {blurb}
    summary the blurb is based on: {summary}

    revise the blurb so that it adheres to the rules provided.

    Blurb:
    """
    
    critique_template = PromptTemplate.from_template(critique_prompt)
    
    critique_chain = RunnableSequence(critique_template, get_chat_model("openai/gpt-4o"), output_parser)
    
    overall_chain = RunnableSequence(
        {
            "blurb": blurb_chain,
            "summary": RunnablePassthrough(),
        },
        critique_chain,
    )
    
    try:
        res = await overall_chain.ainvoke({"summary": summary})
        logger.info("Blurb created")
        return res.strip()
    except Exception as e:
        logger.error("Error generating blurb: %s", e)
        return "Error generating blurb"