import os
import tempfile

# These must be set BEFORE main is imported
os.environ["GROQ_API_KEY"] = "test-key"            # the Groq key, so the client can start
os.environ["CHROMA_DIR"] = tempfile.mkdtemp()    # a throwaway Chroma folder