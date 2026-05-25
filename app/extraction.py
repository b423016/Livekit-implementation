import io
import logging
from typing import Tuple, List, Dict

logger = logging.getLogger(__name__)

# Known resume top-level section headers.
# Sub-headers (company names, project titles) should be grouped UNDER these.
KNOWN_SECTIONS = {
    "EDUCATION", "EXPERIENCE", "WORK EXPERIENCE", "PROFESSIONAL EXPERIENCE",
    "PROJECTS", "SKILLS", "TECHNICAL SKILLS", "SOFT SKILLS",
    "SUMMARY", "OBJECTIVE", "PROFILE",
    "CERTIFICATIONS", "AWARDS", "ACHIEVEMENTS", "HONORS",
    "PUBLICATIONS", "LANGUAGES", "VOLUNTEER", "INTERESTS",
    "COURSES", "COURSEWORK", "EXTRACURRICULARS", "LEADERSHIP",
    "REFERENCES", "PORTFOLIO", "ACTIVITIES", "EMPLOYMENT",
    "EMPLOYMENT HISTORY",
}


def _is_known_section(text: str) -> bool:
    """Check if text matches a known resume section header."""
    cleaned = text.strip().upper().rstrip(":")
    return cleaned in KNOWN_SECTIONS


def is_structural_header(text: str, is_bold: bool, is_heading_style: bool = False) -> bool:
    """
    Heuristic to determine if a block of text acts as a structural header.
    """
    if not text or len(text) > 60:
        return False
        
    if is_heading_style:
        return True
        
    # All caps, short, not just numbers
    is_all_caps = text.isupper() and len(text.split()) <= 5 and any(c.isalpha() for c in text)
    
    # Bold and short
    if is_bold and len(text.split()) <= 5:
        return True
        
    if is_all_caps:
        return True
        
    return False


def _is_top_level_section(text: str, is_bold: bool, is_heading_style: bool = False) -> bool:
    """
    Returns True only for known resume section headers (PROJECTS, EXPERIENCE, etc.)
    Bold sub-headers like company or project names return False.
    """
    if not is_structural_header(text, is_bold, is_heading_style):
        return False
    return _is_known_section(text)


def extract_pdf_structural(contents: bytes) -> Tuple[str, List[Dict[str, str]]]:
    import fitz  # PyMuPDF
    
    doc = fitz.open(stream=contents, filetype="pdf")
    raw_text_parts = []
    chunks = []
    
    current_section = "GENERAL INFO"
    current_text = []
    
    for page in doc:
        raw_text_parts.append(page.get_text())
        
        blocks = page.get_text("dict").get("blocks", [])
        for b in blocks:
            if b.get("type") == 0:  # text block
                for line in b.get("lines", []):
                    for span in line.get("spans", []):
                        text = span.get("text", "").strip()
                        if not text:
                            continue
                        
                        flags = span.get("flags", 0)
                        # PyMuPDF flag 16 (2**4) indicates bold
                        is_bold = bool(flags & 16)
                        
                        if _is_top_level_section(text, is_bold):
                            # Save previous section if it has content
                            if current_text:
                                chunks.append({"section": current_section, "text": "\n".join(current_text)})
                                current_text = []
                            current_section = text.strip().upper().rstrip(":")
                        else:
                            # Everything else (including bold sub-headers like
                            # company/project names) stays within the current section
                            current_text.append(text)
                            
    if current_text:
        chunks.append({"section": current_section, "text": "\n".join(current_text)})
        
    doc.close()
    return "\n".join(raw_text_parts), chunks

def extract_docx_structural(contents: bytes) -> Tuple[str, List[Dict[str, str]]]:
    import docx
    
    document = docx.Document(io.BytesIO(contents))
    raw_text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
    
    chunks = []
    current_section = "GENERAL INFO"
    current_text = []
    
    for p in document.paragraphs:
        text = p.text.strip()
        if not text:
            continue
            
        style_name = p.style.name.lower()
        is_heading_style = 'heading' in style_name
        is_bold = any(run.bold for run in p.runs)
        
        if _is_top_level_section(text, is_bold, is_heading_style):
            if current_text:
                chunks.append({"section": current_section, "text": "\n".join(current_text)})
                current_text = []
            current_section = text.strip().upper().rstrip(":")
        else:
            current_text.append(text)
            
    if current_text:
        chunks.append({"section": current_section, "text": "\n".join(current_text)})
        
    return raw_text, chunks
