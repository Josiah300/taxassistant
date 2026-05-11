from datetime import datetime
from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from fpdf import FPDF

from app.auth import require_api_key
from app.db import list_sessions, get_session_messages, delete_session
from app.models.schemas import SessionSummary, SessionDetail

router = APIRouter(prefix="/api/sessions", tags=["sessions"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=list[SessionSummary])
async def get_sessions():
    """List all chat sessions, most recent first."""
    return list_sessions()


@router.get("/{session_id}", response_model=SessionDetail)
async def get_session(session_id: str):
    """Load a session with its full message history."""
    messages = get_session_messages(session_id)
    if not messages:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get session metadata from the list
    sessions = list_sessions(limit=1000)
    session = next((s for s in sessions if s["id"] == session_id), None)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return SessionDetail(
        id=session["id"],
        title=session["title"],
        messages=messages,
    )


@router.delete("/{session_id}")
async def remove_session(session_id: str):
    """Delete a session and all its messages."""
    delete_session(session_id)
    return {"status": "deleted"}


@router.get("/{session_id}/export/markdown")
async def export_session_markdown(session_id: str):
    """Export a session as Markdown."""
    messages = get_session_messages(session_id)
    if not messages:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get session metadata
    sessions = list_sessions(limit=1000)
    session = next((s for s in sessions if s["id"] == session_id), None)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Build markdown content
    title = session["title"]
    created_at = datetime.fromisoformat(session["created_at"]).strftime("%B %d, %Y %I:%M %p")

    markdown = f"""# {title}

**Session ID:** `{session_id}`
**Date:** {created_at}
**System:** TaxAssistant - AI-Powered Nigerian Tax Consultant

---

"""

    for i, msg in enumerate(messages, 1):
        role = "User" if msg["role"] == "user" else "TaxAssistant"
        markdown += f"### {role} (Message {i})\n\n"
        markdown += f"{msg['content']}\n\n"

        # Add citations if present
        if msg.get("citations"):
            markdown += "**Legal References:**\n\n"
            for j, citation in enumerate(msg["citations"], 1):
                source = citation.get("source", "Unknown")
                page = citation.get("page", "N/A")
                category = citation.get("category", "").replace("_", " ")
                excerpt = citation.get("excerpt", "")

                markdown += f"{j}. **{source}** (Page {page})\n"
                if category:
                    markdown += f"   - Category: {category}\n"
                markdown += f"   > {excerpt}\n\n"

        markdown += "---\n\n"

    markdown += f"\n*Exported from TaxAssistant on {datetime.now().strftime('%B %d, %Y %I:%M %p')}*\n"

    # Return as downloadable file
    filename = f"taxassistant_{session_id[:8]}_{datetime.now().strftime('%Y%m%d')}.md"
    return Response(
        content=markdown,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )


@router.get("/{session_id}/export/pdf")
async def export_session_pdf(session_id: str):
    """Export a session as PDF."""
    messages = get_session_messages(session_id)
    if not messages:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get session metadata
    sessions = list_sessions(limit=1000)
    session = next((s for s in sessions if s["id"] == session_id), None)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Create PDF
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(10, 22, 40)  # Navy blue
    pdf.cell(0, 10, session["title"], ln=True, align="L")

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 116, 139)  # Muted gray
    created_at = datetime.fromisoformat(session["created_at"]).strftime("%B %d, %Y %I:%M %p")
    pdf.cell(0, 6, f"Session ID: {session_id}", ln=True)
    pdf.cell(0, 6, f"Date: {created_at}", ln=True)
    pdf.cell(0, 6, "System: TaxAssistant - AI-Powered Nigerian Tax Consultant", ln=True)
    pdf.ln(5)

    # Horizontal line
    pdf.set_draw_color(51, 65, 85)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(8)

    # Messages
    for i, msg in enumerate(messages, 1):
        role = "User" if msg["role"] == "user" else "TaxAssistant"

        # Role header
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(6, 182, 212 if msg["role"] == "user" else 16, 185, 129)
        pdf.cell(0, 8, f"{role} (Message {i})", ln=True)

        # Message content
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(0, 5, msg["content"])
        pdf.ln(3)

        # Citations
        if msg.get("citations"):
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(16, 185, 129)
            pdf.cell(0, 6, "Legal References:", ln=True)

            pdf.set_font("Helvetica", "", 9)
            for j, citation in enumerate(msg["citations"][:5], 1):  # Limit to 5 citations
                source = citation.get("source", "Unknown")
                page = citation.get("page", "N/A")
                pdf.set_text_color(100, 116, 139)
                pdf.cell(0, 5, f"  [{j}] {source} (Page {page})", ln=True)

            pdf.ln(2)

        # Separator
        pdf.set_draw_color(51, 65, 85)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(6)

    # Footer
    pdf.ln(5)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(0, 5, f"Exported from TaxAssistant on {datetime.now().strftime('%B %d, %Y %I:%M %p')}", ln=True, align="C")

    # Generate PDF bytes
    pdf_bytes = pdf.output(dest="S").encode("latin1")

    # Return as downloadable file
    filename = f"taxassistant_{session_id[:8]}_{datetime.now().strftime('%Y%m%d')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )
