"""
Main document processing pipeline.
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

import aiohttp

from config.settings import settings
from core.cache import fetch_cache, update_cache
from api.newsletter_utils import get_newsletter_url
from content.article_parser import parse_article
from content.pdf_processor import process_pdf_content
from api.raindrop_client import send_documents_to_raindrop
from export.obsidian_exporter import send_to_obsidian

# AI Components
from ai.text_processor import split_text, clean_text, flatten_metadata
from ai.summarizer import summarize
from ai.blurb_generator import blurbify
from ai.highlight_extractor import extract_highlights, process_highlights
from ai.metadata_generator import generate_metadata
from ai.qdrant_client import store_documents_in_qdrant

# API Clients
from api.readwise_client import ReadwiseClient

logger = logging.getLogger(__name__)


async def fetch_reader_state() -> Dict[str, Any]:
    """
    Fetch the current state from Readwise Reader API.
    
    Returns:
        Dictionary containing API response
    """
    timestamp = int(datetime.now().timestamp() * 1000)  # Current timestamp in ms
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"https://readwise.io/reader/api/state/?schemaVersion=7&filter%5Bupdated_at%5D%5Bgt%5D={timestamp}",
                headers={"Cookie": settings.RW_COOKIE or ""}
            ) as response:
                if response.ok:
                    data = await response.json()
                    return data
                else:
                    logger.error("Failed to fetch reader state: %s", response.reason)
                    return {"documents": {}}
    except Exception as e:
        logger.error("Error fetching reader state: %s", e)
        return {"documents": {}}


def gather_new_document_keys(
    documents: Dict[str, Any], 
    existing_ids: List[str]
) -> List[str]:
    """
    Gather keys for new documents not in cache.
    
    Args:
        documents: Dictionary of all documents
        existing_ids: List of existing document IDs
        
    Returns:
        List of new document keys
    """
    document_keys = list(documents.keys())
    new_keys = [key for key in document_keys if key not in existing_ids]
    return new_keys


async def validate_and_enrich_documents(
    new_keys: List[str], 
    documents: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Validate and enrich new documents.
    
    Args:
        new_keys: List of new document keys
        documents: Dictionary of all documents
        
    Returns:
        List of validated and enriched documents
    """
    new_docs = [documents[key] for key in new_keys]
    
    # Filter archived documents
    filtered_docs = [
        doc for doc in new_docs 
        if doc.get("triage_status") == "archive"
    ]
    
    # Process each document
    processed_docs = []
    for doc in filtered_docs:
        # Process tags
        tags = list(doc.get("tags", {}).keys()) if doc.get("tags") else []
        doc["tags"] = tags
        
        category = doc.get("category", "")
        
        # Handle newsletters
        if category == "email":
            parsed_doc_id = doc.get("parsed_doc_id", "")
            logger.info("Processing newsletter with id: %s", parsed_doc_id)
            
            # Try to get actual URL
            url = await get_newsletter_url(parsed_doc_id)
            if url:
                doc["url"] = url
                doc["site_name"] = doc.get("author", "")
        
        # Handle PDFs
        elif category in ["pdf", "epub"]:
            parsed_doc_id = doc.get("parsed_doc_id", "")
            logger.info("Processing PDF with id: %s", parsed_doc_id)
            doc["pdfUrl"] = f"https://readwise.io/reader/api/documents/content?filter%5Bid%5D={parsed_doc_id}"
            doc["site_name"] = doc.get("author", "")
        
        processed_docs.append(doc)
    
    return processed_docs


async def process_documents_for_tana(docs: List[Dict[str, Any]]) -> None:
    """
    Process documents with full AI pipeline and export to Obsidian.
    
    Args:
        docs: List of documents to process
    """
    logger.info("Processing %d documents with AI pipeline", len(docs))
    
    for doc in docs:
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            title = doc.get("title", "")
            
            logger.info("Processing article: %s", title)
            
            # Fetch article content
            reader_article = None
            category = doc.get("category", "")
            
            if category in ["pdf", "epub"]:
                reader_article = await process_pdf_content(doc)
            else:
                reader_article = await parse_article(doc.get("url", ""))
            
            if not reader_article or not reader_article.get("content"):
                logger.warning("No content found for document: %s", title)
                continue
            
            full_text = "\n\n".join(reader_article["content"])
            
            # Split text for processing
            split_docs = split_text(full_text)
            logger.info("Text split into %d chunks", len(split_docs))
            
            # Create initial metadata
            initial_metadata = {
                "title": doc.get("title", ""),
                "site_name": doc.get("site_name", ""),
                "url": doc.get("url", ""),
                "uploaded": datetime.now().isoformat(),
                "author": doc.get("author", ""),
                "date": doc.get("date", ""),
                "content_type": "pdf" if category in ["pdf", "epub"] else "article",
            }
            
            # Generate enhanced metadata using AI
            logger.info("Generating enhanced metadata")
            improved_metadata = await generate_metadata(full_text, initial_metadata)
            logger.info("Enhanced metadata generated")
            
            # Store in Qdrant vector database
            try:
                logger.info("Storing documents in Qdrant")
                # Prepare documents with metadata
                docs_with_metadata = []
                for i, split_doc in enumerate(split_docs):
                    # Apply metadata to chunk
                    chunk_metadata = improved_metadata.copy()
                    chunk_metadata.update({
                        "chunk_index": i,
                        "total_chunks": len(split_docs),
                        "loc": split_doc.metadata.get("loc", {}) if hasattr(split_doc, 'metadata') else {}
                    })
                    
                    # Clean and flatten metadata
                    cleaned_content = clean_text(split_doc.page_content)
                    flattened_metadata = flatten_metadata(chunk_metadata)
                    
                    # Create document with processed content and metadata
                    from langchain_core.documents import Document
                    docs_with_metadata.append(Document(
                        page_content=cleaned_content,
                        metadata=flattened_metadata
                    ))
                
                # Store in Qdrant
                store_documents_in_qdrant(docs_with_metadata)
                logger.info("Documents stored in Qdrant successfully")
            except Exception as e:
                logger.error("Error storing documents in Qdrant: %s", e)
            
            # Extract highlights using AI
            try:
                logger.info("Extracting highlights")
                extracted_highlights = await extract_highlights(full_text, improved_metadata)
                processed_highlights = process_highlights(extracted_highlights)
                
                if processed_highlights:
                    logger.info("Sending %d highlights to Readwise", len(processed_highlights))
                    async with ReadwiseClient() as readwise_client:
                        await readwise_client.create_highlights_with_retry(processed_highlights)
                    logger.info("Highlights successfully sent to Readwise")
                else:
                    logger.info("No valid highlights extracted")
            except Exception as e:
                logger.error("Error in highlight extraction/sending process: %s", e)
                # Continue with the rest of the processing even if highlight extraction fails
            
            # Generate summary using AI
            logger.info("Generating summary")
            summary = await summarize(split_docs)
            
            # Generate blurb using AI
            blurb = ""
            if summary not in ["InsufficientQuotaError", "TypeError"]:
                logger.info("Summary written: %s", summary)
                logger.info("Generating blurb")
                blurb = await blurbify(summary)
                logger.info("Blurb written: %s", blurb)
            else:
                # Fallback summary
                summary = f"- {reader_article['content'][0]} \n - {reader_article['content'][1]} \n - {reader_article['content'][2]} "
            
            # Send to Obsidian
            await send_to_obsidian(doc, today, summary, blurb, improved_metadata)
            logger.info("Document processed and sent to Obsidian successfully: %s", title)
            
        except Exception as e:
            logger.error("Error processing document %s: %s", doc.get("title", ""), e)
            # Continue with other documents


async def reader_to_raindrop() -> None:
    """
    Main function to process reader documents and send to Raindrop.
    """
    logger.info("Starting readerToRaindrop function")
    
    # Get cached document IDs
    existing_ids = fetch_cache()
    
    # Fetch current state from Readwise
    state = await fetch_reader_state()
    documents = state.get("documents", {})
    
    # Check if we have documents to process
    if not documents:
        logger.info("No new documents from reader")
        return
    
    if len(documents) == 0:
        logger.info("No documents found")
        return
    
    # Find new documents
    new_keys = gather_new_document_keys(documents, existing_ids)
    
    if not new_keys:
        logger.info("No new docs found")
        return
    
    logger.info("Found %d new documents", len(new_keys))
    
    # Validate and enrich documents
    validated_docs = await validate_and_enrich_documents(new_keys, documents)
    
    if not validated_docs:
        logger.info("No validated documents to process")
        return
    
    logger.info("Processing %d validated documents", len(validated_docs))
    
    # Log document titles
    for doc in validated_docs:
        logger.info("Document: %s", doc.get("title", "Unknown"))
    
    # Send to Raindrop
    await send_documents_to_raindrop(validated_docs, existing_ids)
    logger.info("Raindrop creation completed")
    
    # Update cache with new document IDs
    doc_keys = [doc.get("id", "") for doc in validated_docs]
    update_cache(doc_keys)
    
    # Process for Tana/Obsidian export with full AI pipeline
    await process_documents_for_tana(validated_docs)