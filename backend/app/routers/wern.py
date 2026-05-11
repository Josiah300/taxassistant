"""WERN Argument Builder endpoints."""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from fpdf import FPDF
from pydantic import BaseModel

from app.auth import require_api_key
from app.config import settings
from app.db import get_session_messages, list_sessions
from rag_engine.llm import get_llm
from rag_engine.wern import build_wern_argument, is_deductibility_query, export_wern_to_document


def sanitize_for_pdf(text: str) -> str:
    """Sanitize text for PDF latin1 encoding by replacing problematic characters."""
    if not text:
        return ""
    # Replace common Unicode characters with ASCII equivalents
    replacements = {
        '\u2018': "'",  # Left single quote
        '\u2019': "'",  # Right single quote
        '\u201c': '"',  # Left double quote
        '\u201d': '"',  # Right double quote
        '\u2013': '-',  # En dash
        '\u2014': '--', # Em dash
        '\u2026': '...', # Ellipsis
        '\u00a0': ' ',  # Non-breaking space
    }
    for unicode_char, ascii_char in replacements.items():
        text = text.replace(unicode_char, ascii_char)

    # Remove any remaining characters that can't be encoded in latin1
    try:
        text.encode('latin1')
        return text
    except UnicodeEncodeError:
        # Replace any character that can't be encoded
        return ''.join(c if ord(c) < 256 else '?' for c in text)


router = APIRouter(prefix="/api/wern", tags=["wern"], dependencies=[Depends(require_api_key)])


class WernRequest(BaseModel):
    session_id: str
    query: str = ""  # Optional - will auto-detect from session if empty


class WernResponse(BaseModel):
    is_applicable: bool
    analysis: dict | None = None


@router.post("/analyze", response_model=WernResponse)
async def analyze_wern(request: WernRequest):
    """
    Analyze if a query requires WERN argument and generate the argument.

    Args:
        request: Contains session_id and optional current query

    Returns:
        WERN analysis if applicable
    """
    # Get conversation history
    messages = get_session_messages(request.session_id)
    if not messages:
        return WernResponse(is_applicable=False, analysis=None)

    # Find deductibility query - use provided query or auto-detect from session
    deductibility_query = request.query

    if not deductibility_query:
        # Auto-detect: find the last user query that involves deductibility
        for msg in reversed(messages):
            if msg["role"] == "user" and is_deductibility_query(msg["content"]):
                deductibility_query = msg["content"]
                break

    if not deductibility_query or not is_deductibility_query(deductibility_query):
        return WernResponse(is_applicable=False, analysis=None)

    # Build WERN argument
    try:
        llm = get_llm(
            settings.llm_provider,
            settings.gemini_api_key,
            settings.openai_api_key,
        )

        wern_analysis = await build_wern_argument(llm, deductibility_query, messages)

        if wern_analysis:
            return WernResponse(is_applicable=True, analysis=wern_analysis)
        else:
            return WernResponse(is_applicable=False, analysis=None)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"WERN analysis failed: {str(e)}")


@router.get("/{session_id}/export/markdown")
async def export_wern_markdown(session_id: str):
    """
    Export the latest WERN analysis as a Markdown document.

    Args:
        session_id: Session containing WERN analysis

    Returns:
        Markdown document download
    """
    # Get session messages
    messages = get_session_messages(session_id)
    if not messages:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get session title
    sessions = list_sessions(limit=1000)
    session = next((s for s in sessions if s["id"] == session_id), None)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Find the last user query that involves deductibility
    deductibility_query = None
    for msg in reversed(messages):
        if msg["role"] == "user" and is_deductibility_query(msg["content"]):
            deductibility_query = msg["content"]
            break

    if not deductibility_query:
        raise HTTPException(
            status_code=400,
            detail="No deductibility query found in this session"
        )

    # Generate WERN analysis
    try:
        llm = get_llm(
            settings.llm_provider,
            settings.gemini_api_key,
            settings.openai_api_key,
        )

        wern_analysis = await build_wern_argument(llm, deductibility_query, messages)

        if not wern_analysis:
            raise HTTPException(
                status_code=500,
                detail="Failed to generate WERN analysis"
            )

        # Export to document
        document_text = export_wern_to_document(wern_analysis, session["title"])

        # Return as downloadable file
        filename = f"wern_argument_{session_id[:8]}_{datetime.now().strftime('%Y%m%d')}.md"

        return Response(
            content=document_text,
            media_type="text/markdown",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


@router.get("/{session_id}/export/pdf")
async def export_wern_pdf(session_id: str):
    """
    Export the latest WERN analysis as a PDF document.

    Args:
        session_id: Session containing WERN analysis

    Returns:
        PDF document download
    """
    # Get session messages
    messages = get_session_messages(session_id)
    if not messages:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get session title
    sessions = list_sessions(limit=1000)
    session = next((s for s in sessions if s["id"] == session_id), None)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Find the last user query that involves deductibility
    deductibility_query = None
    for msg in reversed(messages):
        if msg["role"] == "user" and is_deductibility_query(msg["content"]):
            deductibility_query = msg["content"]
            break

    if not deductibility_query:
        raise HTTPException(
            status_code=400,
            detail="No deductibility query found in this session"
        )

    # Generate WERN analysis
    try:
        llm = get_llm(
            settings.llm_provider,
            settings.gemini_api_key,
            settings.openai_api_key,
        )

        wern_analysis = await build_wern_argument(llm, deductibility_query, messages)

        if not wern_analysis:
            raise HTTPException(
                status_code=500,
                detail="Failed to generate WERN analysis"
            )

        # Create PDF
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        # Header
        pdf.set_font("Helvetica", "B", 18)
        pdf.set_text_color(245, 158, 11)  # Amber/orange for WERN branding
        pdf.cell(0, 10, "WERN ARGUMENT FOR DEDUCTIBILITY", ln=True, align="C")
        pdf.ln(5)

        # Expense Description
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_text_color(10, 22, 40)
        pdf.multi_cell(0, 8, sanitize_for_pdf(wern_analysis.get("expense_description", "Business Expense")))
        pdf.ln(3)

        # Metadata
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(0, 6, f"Session: {sanitize_for_pdf(session['title'])}", ln=True)
        pdf.cell(0, 6, f"Date: {datetime.now().strftime('%B %d, %Y %I:%M %p')}", ln=True)
        pdf.cell(0, 6, "Generated by: TaxAssistant - AI-Powered Nigerian Tax Consultant", ln=True)
        pdf.ln(3)

        # Risk Assessment Box
        pdf.set_font("Helvetica", "B", 11)
        risk = wern_analysis.get("risk_assessment", "Medium")
        if risk.lower() == "low":
            pdf.set_text_color(16, 185, 129)  # Green
        elif risk.lower() == "high":
            pdf.set_text_color(239, 68, 68)  # Red
        else:
            pdf.set_text_color(245, 158, 11)  # Amber
        pdf.cell(0, 8, f"Risk Assessment: {risk}", ln=True)
        pdf.ln(5)

        # Horizontal line
        pdf.set_draw_color(51, 65, 85)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(8)

        # WERN Categories
        categories = [
            ("WHOLLY", "wholly", 6, 182, 212),  # Cyan
            ("EXCLUSIVELY", "exclusively", 6, 182, 212),
            ("REASONABLY", "reasonably", 6, 182, 212),
            ("NECESSARILY", "necessarily", 6, 182, 212),
        ]

        for title, key, r, g, b in categories:
            # Category header
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_text_color(r, g, b)
            pdf.cell(0, 8, title, ln=True)

            # Argument
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(30, 41, 59)
            pdf.cell(0, 6, "Argument:", ln=True)
            pdf.set_font("Helvetica", "", 10)
            pdf.multi_cell(0, 5, sanitize_for_pdf(wern_analysis.get(key, {}).get("argument", "N/A")))
            pdf.ln(2)

            # Supporting facts
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(0, 6, "Supporting Facts:", ln=True)
            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(100, 116, 139)
            for fact in wern_analysis.get(key, {}).get("supporting_facts", []):
                # Use left margin indent instead of cell
                pdf.set_x(15)  # Indent 5mm from left margin (10mm default)
                pdf.multi_cell(0, 5, sanitize_for_pdf(f"• {fact}"))

            pdf.ln(5)

        # Legal Basis
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(16, 185, 129)  # Green
        pdf.cell(0, 8, "LEGAL BASIS", ln=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(0, 5, sanitize_for_pdf(wern_analysis.get("legal_basis", "N/A")))
        pdf.ln(5)

        # Recommendations
        if wern_analysis.get("recommendations"):
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_text_color(245, 158, 11)  # Amber
            pdf.cell(0, 8, "RECOMMENDATIONS", ln=True)
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(30, 41, 59)
            for rec in wern_analysis.get("recommendations", []):
                # Use left margin indent instead of cell
                pdf.set_x(15)  # Indent 5mm from left margin (10mm default)
                pdf.multi_cell(0, 5, sanitize_for_pdf(f"• {rec}"))
            pdf.ln(5)

        # Conclusion
        pdf.set_draw_color(51, 65, 85)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)

        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(10, 22, 40)
        pdf.cell(0, 6, "CONCLUSION", ln=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(100, 116, 139)
        pdf.multi_cell(0, 5, "This WERN analysis provides a structured framework for defending the deductibility of the expense. All arguments should be supported by verifiable documentation and records.")
        pdf.ln(5)

        # Footer disclaimer
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(148, 163, 184)
        pdf.multi_cell(0, 5, "Generated by TaxAssistant - AI-Powered Nigerian Tax Consultant. This analysis is for guidance only and should be reviewed by a qualified tax professional.")

        # Generate PDF bytes
        pdf_output = pdf.output(dest="S").encode("latin1")

        # Return as downloadable file
        filename = f"wern_argument_{session_id[:8]}_{datetime.now().strftime('%Y%m%d')}.pdf"

        return Response(
            content=pdf_output,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_detail = f"PDF export failed: {str(e)}\n{traceback.format_exc()}"
        print(f"ERROR: {error_detail}")
        raise HTTPException(status_code=500, detail=f"PDF export failed: {str(e)}")
