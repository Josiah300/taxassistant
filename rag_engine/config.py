# RAG engine configuration defaults

# Chunking
CHUNK_SIZE = 1500
CHUNK_OVERLAP = 200

# Retrieval
DEFAULT_TOP_K = 5
MAX_RETRIEVAL_ROUNDS = 2

# Embedding dimensions
GEMINI_EMBEDDING_DIM = 768
OPENAI_EMBEDDING_DIM = 1536

# Supported file types
SUPPORTED_EXTENSIONS = {".pdf", ".docx"}

# Section header patterns for Nigerian tax laws
SECTION_PATTERNS = [
    r"^PART\s+[IVXLCDM\d]+",
    r"^Section\s+\d+",
    r"^SCHEDULE\s+\d*",
    r"^CHAPTER\s+\d+",
    r"^Article\s+\d+",
]
