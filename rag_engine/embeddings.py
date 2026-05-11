from langchain_core.embeddings import Embeddings


def get_embeddings(
    provider: str = "gemini",
    gemini_api_key: str = "",
    openai_api_key: str = "",
) -> Embeddings:
    """Factory function to create an embeddings instance based on provider.

    Args:
        provider: "gemini" or "openai"
        gemini_api_key: Google Gemini API key
        openai_api_key: OpenAI API key

    Returns:
        A LangChain embeddings instance.
    """
    if provider == "gemini":
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        return GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001",
            google_api_key=gemini_api_key,
            output_dimensionality=768,
        )
    elif provider == "openai":
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=openai_api_key,
        )
    else:
        raise ValueError(f"Unsupported embedding provider: {provider}")
