import logging
import chromadb
from app.config import BASE_DIR

logger = logging.getLogger(__name__)

# Initialize ChromaDB client to store data locally
chroma_client = chromadb.PersistentClient(path=str(BASE_DIR / "chroma_db"))

# Create or get the collection. ChromaDB's default embedding function
# is all-MiniLM-L6-v2, which will be downloaded and used automatically.
collection = chroma_client.get_or_create_collection(name="resume_chunks")

import re

def split_text_into_chunks(text: str) -> list[str]:
    """
    Splits resume text by semantic sections (e.g. Education, Experience, Projects).
    It looks for common resume headers or falls back to paragraph splits.
    """
    # Common resume section headers
    section_keywords = [
        "EDUCATION", "EXPERIENCE", "WORK EXPERIENCE", "PROJECTS", 
        "SKILLS", "SUMMARY", "OBJECTIVE", "CERTIFICATIONS", 
        "AWARDS", "PUBLICATIONS", "LANGUAGES", "PROFESSIONAL EXPERIENCE",
        "VOLUNTEER", "INTERESTS", "COURSES", "COURSEWORK", 
        "EXTRACURRICULARS", "LEADERSHIP", "REFERENCES", "TECHNICAL SKILLS",
        "SOFT SKILLS", "PORTFOLIO", "ACHIEVEMENTS", "HONORS", "ACTIVITIES",
        "PROFILE", "EMPLOYMENT", "EMPLOYMENT HISTORY"
    ]
    
    lines = text.split('\n')
    chunks = []
    current_chunk = []
    current_header = "GENERAL INFO"
    
    for line in lines:
        cleaned_line = line.strip()
        if not cleaned_line:
            continue
            
        # Check if the line is a header
        upper_line = cleaned_line.upper()
        is_header = False
        header_name = ""
        
        # Check markdown headers
        if cleaned_line.startswith('#'):
            is_header = True
            header_name = cleaned_line.lstrip('#').strip().upper()
        # Check exact matches against common keywords
        elif any(keyword == upper_line for keyword in section_keywords):
            is_header = True
            header_name = upper_line
        # Check short ALL CAPS lines that might be custom headers
        elif len(cleaned_line.split()) <= 4 and len(cleaned_line) > 2 and not any(char.isdigit() for char in cleaned_line):
            if upper_line == cleaned_line and not cleaned_line.endswith(('.', ',', ';')):
                is_header = True
                header_name = upper_line
            
        if is_header:
            # Save the previous chunk if it has content (or if we had a previous header with no body, save that)
            if current_chunk:
                chunks.append(f"[{current_header}]\n" + "\n".join(current_chunk))
            elif current_header != "GENERAL INFO" and current_header != header_name:
                # Keep empty header sections just in case
                chunks.append(f"[{current_header}]")
            current_chunk = []
            current_header = header_name
        else:
            current_chunk.append(line)
            
    # Add the last chunk
    if current_chunk:
        chunks.append(f"[{current_header}]\n" + "\n".join(current_chunk))
        
    # Fallback: if we didn't find any headers, just split by double newlines
    if len(chunks) <= 1:
        chunks = [chunk.strip() for chunk in re.split(r'\n\s*\n', text) if chunk.strip()]
        
    return chunks

def _extract_section_from_chunk(chunk: str) -> tuple[str, str]:
    """
    split_text_into_chunks() prefixes each chunk with '[SECTION_NAME]\\n'.
    This helper strips that prefix and returns (section_name, body_text).
    Falls back to ('GENERAL', chunk) if no prefix is found.
    """
    if chunk.startswith('['):
        end = chunk.find(']')
        if end != -1:
            section = chunk[1:end]
            body = chunk[end + 1:].lstrip('\n')
            return section, body
    return 'GENERAL', chunk

def ingest_resume(session_id: str, raw_text: str, structured_chunks: list = None):
    """
    Chunks the resume and ingests it into ChromaDB, tagging it with the session_id and section metadata.
    The section name is prepended to the document text so it participates in embedding similarity.
    """
    try:
        # First, delete any existing chunks for this session to avoid duplicates
        try:
            existing = collection.get(where={"session_id": session_id})
            if existing["ids"]:
                collection.delete(ids=existing["ids"])
                logger.info(f"Deleted {len(existing['ids'])} existing chunks for session {session_id}")
        except Exception:
            pass  # Collection might be empty
        
        if structured_chunks:
            documents = []
            metadatas = []
            for chunk in structured_chunks:
                section = chunk.get("section", "GENERAL")
                text = chunk["text"]
                # Prepend section name so it's part of the embedding
                documents.append(f"[{section}]\n{text}")
                metadatas.append({"session_id": session_id, "section": section})
            ids = [f"{session_id}_chunk_{i}" for i in range(len(structured_chunks))]
        else:
            chunks = split_text_into_chunks(raw_text)
            documents = []
            metadatas = []
            for i, chunk in enumerate(chunks):
                section, body = _extract_section_from_chunk(chunk)
                # Prepend section name so it's part of the embedding
                documents.append(f"[{section}]\n{body}")
                metadatas.append({"session_id": session_id, "section": section})
            ids = [f"{session_id}_chunk_{i}" for i in range(len(chunks))]
        
        logger.info(f"Ingesting {len(documents)} chunks into ChromaDB for session {session_id}")
        
        collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
    except Exception as e:
        logger.exception(f"Failed to ingest resume for session {session_id}")

def search_resume(session_id: str, query: str, n_results: int = 5) -> str:
    """
    Searches ChromaDB for the most relevant resume chunks for the given session.
    If the query matches a known resume section name, filters by that section first.
    Returns results with their section labels so the agent knows context.
    """
    # Known resume sections to detect section-specific queries
    SECTION_MAP = {
        "project": "PROJECTS", "projects": "PROJECTS",
        "experience": "WORK EXPERIENCE", "work experience": "WORK EXPERIENCE",
        "work": "WORK EXPERIENCE", "jobs": "WORK EXPERIENCE", "job": "WORK EXPERIENCE",
        "education": "EDUCATION", "school": "EDUCATION", "university": "EDUCATION",
        "college": "EDUCATION", "degree": "EDUCATION",
        "skills": "TECHNICAL SKILLS", "technical skills": "TECHNICAL SKILLS",
        "achievement": "ACHIEVEMENTS", "achievements": "ACHIEVEMENTS",
        "award": "ACHIEVEMENTS", "awards": "ACHIEVEMENTS",
        "summary": "SUMMARY", "objective": "SUMMARY", "profile": "SUMMARY",
        "certification": "CERTIFICATIONS", "certifications": "CERTIFICATIONS",
    }
    
    try:
        query_lower = query.lower().strip()
        
        # Clean up the query to match exactly if the agent passes something like "project section"
        cleaned_query = query_lower.replace(" section", "").replace(" details", "").strip()
        
        # Check if the query is about a specific section
        target_section = SECTION_MAP.get(cleaned_query)
        
        if target_section:
            # Try section-filtered search first
            section_results = collection.query(
                query_texts=[query],
                n_results=n_results,
                where={"$and": [{"session_id": session_id}, {"section": target_section}]},
                include=["documents", "metadatas", "distances"]
            )
            section_docs = section_results.get("documents", [[]])[0]
            section_metas = section_results.get("metadatas", [[]])[0]
            
            if section_docs:
                parts = []
                for doc, meta in zip(section_docs, section_metas):
                    section = meta.get("section", "GENERAL")
                    parts.append(f"[{section}]\n{doc}")
                return "\n\n---\n\n".join(parts)
        
        # Fall back to general semantic search
        results = collection.query(
            query_texts=[query],
            n_results=n_results,
            where={"session_id": session_id},
            include=["documents", "metadatas", "distances"]
        )
        
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        
        if not documents:
            return "No relevant information found in the resume."
        
        # Combine chunks with their section labels for clear context
        parts = []
        for doc, meta in zip(documents, metadatas):
            section = meta.get("section", "GENERAL")
            parts.append(f"[{section}]\n{doc}")
            
        context = "\n\n---\n\n".join(parts)
        return context
        
    except Exception as e:
        logger.exception(f"Failed to search resume for session {session_id}")
        return "An error occurred while searching the resume."
