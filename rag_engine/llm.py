from langchain_core.language_models import BaseChatModel


def get_llm(
    provider: str = "gemini",
    gemini_api_key: str = "",
    openai_api_key: str = "",
) -> BaseChatModel:
    """Factory function to create an LLM instance based on provider.

    Args:
        provider: "gemini" or "openai"
        gemini_api_key: Google Gemini API key
        openai_api_key: OpenAI API key

    Returns:
        A LangChain chat model instance.
    """
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=gemini_api_key,
            temperature=0.1,
        )
    elif provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model="gpt-4o-mini",
            api_key=openai_api_key,
            temperature=0.1,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")
