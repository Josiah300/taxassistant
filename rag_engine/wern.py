"""WERN Argument Builder for expense deductibility analysis."""

from typing import Optional
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

WERN_SYSTEM_PROMPT = """You are TaxAssistant, a Nigerian tax expert specializing in expense deductibility analysis.

Your task is to analyze conversations about business expenses and build structured arguments using the WERN test:
- **Wholly**: The entire expenditure was for business purposes
- **Exclusively**: No personal benefit component
- **Reasonably**: The amount is reasonable/market rate
- **Necessarily**: Required for income generation

Extract relevant facts from the conversation and organize them under each WERN category."""

WERN_ANALYSIS_PROMPT = """Based on the following conversation about a business expense, build a WERN argument for deductibility.

**Conversation:**
{conversation}

**Expense Query:**
{query}

Please provide a structured WERN analysis in the following JSON format:

{{
  "expense_description": "Brief description of the expense",
  "wholly": {{
    "argument": "Explanation of why the entire expenditure was for business",
    "supporting_facts": ["Fact 1", "Fact 2", ...]
  }},
  "exclusively": {{
    "argument": "Explanation of why there's no personal benefit",
    "supporting_facts": ["Fact 1", "Fact 2", ...]
  }},
  "reasonably": {{
    "argument": "Justification that the amount is reasonable/market rate",
    "supporting_facts": ["Fact 1", "Fact 2", ...]
  }},
  "necessarily": {{
    "argument": "Demonstration that expense was required for income generation",
    "supporting_facts": ["Fact 1", "Fact 2", ...]
  }},
  "legal_basis": "Relevant section from Nigeria Tax Act",
  "risk_assessment": "Low/Medium/High - likelihood of challenge by FIRS/SIRS",
  "recommendations": ["Action item 1", "Action item 2", ...]
}}

Ensure all facts are specific and verifiable."""


def is_deductibility_query(query: str) -> bool:
    """
    Detect if a query is about expense deductibility.

    Args:
        query: User's tax query

    Returns:
        True if query involves deductibility analysis
    """
    query_lower = query.lower()

    deductibility_keywords = [
        "deduct", "deductible", "deduction", "allowable",
        "expense", "wholly", "exclusively", "reasonably", "necessarily",
        "wern", "business purpose", "tax-deductible",
        "claim", "disallow", "capital allowance",
    ]

    return any(keyword in query_lower for keyword in deductibility_keywords)


async def build_wern_argument(
    llm: BaseChatModel,
    query: str,
    conversation_history: list[dict],
) -> Optional[dict]:
    """
    Build a WERN argument for expense deductibility.

    Args:
        llm: Language model for analysis
        query: Current deductibility query
        conversation_history: Previous messages in session

    Returns:
        WERN analysis dict or None if not applicable
    """
    # Format conversation for context
    conversation_text = "\n".join([
        f"{msg['role'].upper()}: {msg['content']}"
        for msg in conversation_history[-5:]  # Last 5 messages for context
    ])

    prompt = WERN_ANALYSIS_PROMPT.format(
        conversation=conversation_text,
        query=query,
    )

    try:
        response = llm.invoke([
            SystemMessage(content=WERN_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])

        # Parse JSON response
        import json
        content = response.content.strip()

        # Handle markdown code blocks
        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        wern_analysis = json.loads(content)
        return wern_analysis

    except Exception as e:
        print(f"WERN analysis error: {e}")
        return None


def export_wern_to_document(wern_data: dict, session_title: str) -> str:
    """
    Export WERN analysis to formatted document text.

    Args:
        wern_data: WERN analysis dictionary
        session_title: Title of the session

    Returns:
        Formatted document text
    """
    from datetime import datetime

    doc = f"""# WERN ARGUMENT FOR DEDUCTIBILITY
## {wern_data.get('expense_description', 'Business Expense')}

**Prepared By:** TaxAssistant - AI-Powered Nigerian Tax Consultant
**Date:** {datetime.now().strftime('%B %d, %Y')}
**Session:** {session_title}

---

## EXPENSE OVERVIEW

**Description:** {wern_data.get('expense_description', 'N/A')}

**Legal Basis:** {wern_data.get('legal_basis', 'Nigeria Tax Act, 2025 - Section on deductible expenses')}

**Risk Assessment:** {wern_data.get('risk_assessment', 'Medium')}

---

## WERN ANALYSIS

### 1. WHOLLY - Entire Expenditure for Business

**Argument:**
{wern_data.get('wholly', {}).get('argument', 'N/A')}

**Supporting Facts:**
"""

    for fact in wern_data.get('wholly', {}).get('supporting_facts', []):
        doc += f"- {fact}\n"

    doc += f"""
---

### 2. EXCLUSIVELY - No Personal Benefit

**Argument:**
{wern_data.get('exclusively', {}).get('argument', 'N/A')}

**Supporting Facts:**
"""

    for fact in wern_data.get('exclusively', {}).get('supporting_facts', []):
        doc += f"- {fact}\n"

    doc += f"""
---

### 3. REASONABLY - Amount is Reasonable/Market Rate

**Argument:**
{wern_data.get('reasonably', {}).get('argument', 'N/A')}

**Supporting Facts:**
"""

    for fact in wern_data.get('reasonably', {}).get('supporting_facts', []):
        doc += f"- {fact}\n"

    doc += f"""
---

### 4. NECESSARILY - Required for Income Generation

**Argument:**
{wern_data.get('necessarily', {}).get('argument', 'N/A')}

**Supporting Facts:**
"""

    for fact in wern_data.get('necessarily', {}).get('supporting_facts', []):
        doc += f"- {fact}\n"

    doc += """
---

## RECOMMENDATIONS

"""

    for rec in wern_data.get('recommendations', []):
        doc += f"- {rec}\n"

    doc += f"""
---

## CONCLUSION

This WERN analysis provides a structured framework for defending the deductibility of the expense.
All arguments should be supported by verifiable documentation and records.

**Next Steps:**
1. Review and customize arguments based on specific client circumstances
2. Gather supporting documentation for each fact claimed
3. Prepare for potential FIRS/SIRS challenges based on risk assessment

---

*Generated by TaxAssistant - AI-Powered Nigerian Tax Consultant*
*This analysis is for guidance only and should be reviewed by a qualified tax professional*
"""

    return doc
