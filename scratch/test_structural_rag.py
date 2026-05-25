import os
import sys
import io

# Add parent directory to path so we can import app modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.extraction import extract_pdf_structural
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

def create_test_pdf() -> bytes:
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    
    # Header: GENERAL INFO (Implied)
    c.setFont("Helvetica", 12)
    c.drawString(100, 750, "John Doe")
    c.drawString(100, 735, "john@example.com")
    
    # Header: EXPERIENCE (Large font, bold equivalent by font name)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, 700, "EXPERIENCE")
    
    # Body text
    c.setFont("Helvetica", 12)
    c.drawString(100, 680, "Software Engineer at Google")
    c.drawString(100, 665, "Did a lot of cool things with Python.")
    
    # Header: EDUCATION (All caps, bold)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, 620, "EDUCATION")
    
    # Body text
    c.setFont("Helvetica", 12)
    c.drawString(100, 600, "B.S. Computer Science")
    c.drawString(100, 585, "University of Example, 2020")
    
    c.showPage()
    c.save()
    
    return buffer.getvalue()

def test_structural_extraction():
    print("Generating test PDF...")
    pdf_bytes = create_test_pdf()
    
    print(f"Generated PDF size: {len(pdf_bytes)} bytes")
    
    print("\nExtracting structural chunks...")
    raw_text, chunks = extract_pdf_structural(pdf_bytes)
    
    print("\n--- CHUNKS ---")
    for i, chunk in enumerate(chunks):
        print(f"\nChunk {i+1}:")
        print(f"Section: {chunk['section']}")
        print(f"Text: {chunk['text']}")
        
    assert len(chunks) == 3, f"Expected 3 chunks, got {len(chunks)}"
    assert "EXPERIENCE" in chunks[1]["section"], "Chunk 1 should be EXPERIENCE"
    assert "Google" in chunks[1]["text"], "Chunk 1 text should mention Google"
    assert "EDUCATION" in chunks[2]["section"], "Chunk 2 should be EDUCATION"
    assert "B.S." in chunks[2]["text"], "Chunk 2 text should mention B.S."
    
    print("\nSUCCESS! All assertions passed.")

if __name__ == "__main__":
    test_structural_extraction()
