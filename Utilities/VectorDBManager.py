import os, re
import bm25s
import json
import chromadb
from chromadb.config import Settings
from llama_index.core import (
    VectorStoreIndex,
    StorageContext,
    load_index_from_storage,
    Document
)
from Utilities.Config import Config
from langchain.text_splitter import TokenTextSplitter
from llama_index.core.indices.base import BaseIndex
from llama_index.core.vector_stores.simple import DEFAULT_VECTOR_STORE
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core.storage.docstore import SimpleDocumentStore
from llama_index.core.storage.kvstore import SimpleKVStore
from llama_index.core.storage.index_store import SimpleIndexStore
from llama_index.core.graph_stores import SimpleGraphStore
from llama_index.embeddings.ollama import OllamaEmbedding

config = Config()

class VectorDBManager:
    """
    VectorDBManager handles the management of both BM25 and vector-based document indexes
    for Markdown files located in a specified session data directory.

    Responsibilities:
    - Load and tokenize markdown (.md) documents from disk
    - Build and refresh a BM25 keyword search index using `bm25s`
    - Create and maintain a vector index using LlamaIndex with Chroma as the backing store
    - Automatically detect and ingest newly added files into both indexes
    - Provide access to the underlying indexes for querying

    This class is central to hybrid search functionality combining lexical and semantic retrieval.
    """

    def __init__(
            self,
            data_dir: str = os.path.join(os.path.dirname(__file__), "..", "data", "session_data"),
            persist_dir: str = os.path.join(os.path.dirname(__file__), "..", "chroma_index"),
            chroma_dir: str = os.path.join(os.path.dirname(__file__), "..", "chrome_db"),
            collection_name: str = "ipo_slides"
    ):
        self.data_dir = data_dir
        self.persist_dir = persist_dir
        self.chroma_dir = chroma_dir
        self.collection_name = collection_name
        self.embedding_model = OllamaEmbedding(model_name="embeddinggemma")
        self.manifest_path = os.path.join(self.persist_dir, "seen_files.json")

        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.persist_dir, exist_ok=True)

        self.seen_files = set()
        self._clear_manifest()

        # Load and tokenize raw Markdown documents
        self.raw_docs = self._load_documents()
        if not self.raw_docs:
            print("== == == [WARN] No documents found in session_data. BM25 and vector index initialization skipped == == ==\n" )
            self.tokens = []
            self.bm25 = None
            self.documents = []
            self.index = None
        else:
            print("== == == [INFO] New documents detected. Initializing indexes... == == ==\n")
            self.tokens = bm25s.tokenize(self.raw_docs)
            self.bm25 = bm25s.BM25(corpus=self.raw_docs)
            self.bm25.index(self.tokens)
            self.documents = []
            for idx, chunk in enumerate(self.raw_docs):
                meta = {
                    "doc_id": idx,
                    "chunk_id": idx,
                    "source": None,
                    "company_name": None,
                    "company_cik": None,
                    "form_type": None,
                    "filing_date": None,
                    "period_end_date": None,
                    "accession_number": None,
                    "retrieved_at": None,
                    "source_url": None,
                }
                meta = {k: v for k, v in meta.items() if v is not None}
                self.documents.append(Document(text=chunk, metadata=meta))

        # Set up Chroma vector store
        self.chroma_client = chromadb.PersistentClient(path=self.chroma_dir, settings=Settings(anonymized_telemetry=False))
        self.chroma_collection = self.chroma_client.get_or_create_collection(self.collection_name)
        self.vector_store = ChromaVectorStore(chroma_collection=self.chroma_collection)

        # Ensure the index is created
        self.index = self._load_or_create_index()

    def _extract_metadata_block(self, text: str) -> tuple[dict, str]:
        """
        Extract metadata block from a markdown file.

        Args:
            text (str): Full file content.

        Returns:
            (metadata, remaining_text)
        """
        meta_pattern = re.compile(r"<<<META>>>\n(.*?)\n<<<ENDMETA>>>", re.DOTALL)
        match = meta_pattern.search(text)
        metadata = {}
        if match:
            meta_text = match.group(1).strip()
            for line in meta_text.splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    metadata[key.strip()] = value.strip()
            remaining_text = text.replace(match.group(0), "").strip()
        else:
            remaining_text = text
        return metadata, remaining_text

    def _normalize_metadata(self, meta: dict) -> dict:
        safe_meta = {}

        for k, v in meta.items():
            safe_key = (
                k.strip()
                .lower()
                .replace(" ", "_")
                .replace("-", "_")
            )

            if v is None:
                continue
            v_str = str(v).strip()
            if not v_str or v_str.lower() == "none":
                continue

            if isinstance(v, (list, tuple)):
                v_str = ", ".join(str(x).strip() for x in v if str(x).strip())
            v_str = re.sub(r"[\s\t\r\n]+", " ", v_str)
            v_str = "".join(ch for ch in v_str if ch.isprintable())

            if len(v_str) > 2000:
                v_str = v_str[:2000] + "…"

            safe_meta[safe_key] = v_str
        return safe_meta

    def _chunk_by_tokens(self, text: str, base_metadata: dict | None = None, chunk_size=384, overlap=50) -> list[str]:
        """
            Splits text into token-based chunks with optional overlap.

            Args:
                text (str): Input text.
                chunk_size (int): Max tokens per chunk.
                overlap (int): Tokens shared between chunks.

            Returns:
                list[str]: List of token-based text chunks.
            """
        splitter = TokenTextSplitter(chunk_size=chunk_size, chunk_overlap=overlap)
        chunks = splitter.split_text(text)

        # Ensure we have a parallel list to track metadata
        if not hasattr(self, "chunk_metadata"):
            self.chunk_metadata = []

        for i, _ in enumerate(chunks):
            cm = dict(base_metadata) if base_metadata else {}
            cm.update({"chunk_id": i})
            self.chunk_metadata.append(cm)

        return chunks

    def _load_documents(self) -> list[str]:
        """
        Load all Markdown (.md) files from the data directory and return their contents as a list of strings.
        
        This method:
        1. Creates the data directory if it doesn't exist
        2. Scans for .md files in the data directory
        3. Reads and strips are whitespace from each file
        4. Collects all document contents into a list
        
        Returns:
            list[str]: A list containing the raw text content of each Markdown file
        """

        print("== == == [INFO] Loading raw markdown files from session_data... == == ==\n")
        os.makedirs(self.data_dir, exist_ok=True)

        all_chunks = []
        for filename in os.listdir(self.data_dir):

            if filename.endswith(".md"):
                full_path = os.path.join(self.data_dir, filename)

                with open(full_path, "r", encoding="utf-8") as f:
                    text = f.read().strip()
                    if text:
                        chunks = self._chunk_by_tokens(text)
                        all_chunks.extend(chunks)
        return all_chunks

    def _update_manifest(self, new_files: list[str]):
        """
        Update the manifest file with newly processed Markdown files.
        
        This method:
        1. Adds new file paths to the set of seen files
        2. Writes the updated set to manifest JSON file
        3. Maintains a persistent record of processed files
        
        Args:
            new_files (list[str]): List of file paths to add to the manifest
        """
        self.seen_files.update(new_files)
        with open(self.manifest_path, "w") as f:
            json.dump(list(self.seen_files), f)

    def _clear_manifest(self):
        """
        Clear the manifest file, resetting it to an empty list.

        This removes all previously tracked files while keeping the JSON structure valid.
        """
        self.seen_files = set()  # Reset in-memory cache as well
        with open(self.manifest_path, "w") as f:
            json.dump([], f, indent=4)

    def _load_or_create_index(self) -> BaseIndex | VectorStoreIndex:
        """
        Load an existing vector index from the disk if available,
        otherwise create a new index from the current documents.

        Returns:
            BaseIndex | VectorStoreIndex: A loaded or newly created vector index.
        """

        # Required files that must exist for a valid persisted index
        index_files = ["docstore.json", "index_store.json", "kvstore.json"]

        # Check if all required index files exist
        has_index = all(os.path.exists(os.path.join(self.persist_dir, f)) for f in index_files)

        if has_index:
            # Load index from existing files
            print("== == == [INFO] Existing vector index found. Loading from disk... == == ==\n")
            storage_context = StorageContext.from_defaults(
                persist_dir=self.persist_dir,
                vector_store=self.vector_store  # Inject Chroma as the vector store
            )
            return load_index_from_storage(storage_context, embed_model=self.embedding_model)

        else:
            # No saved index found, so we create a new one
            print("== == == [INFO] No index found. Creating a new vector index... == == ==\n")

            # Ensure the persistence directory exists
            os.makedirs(self.persist_dir, exist_ok=True)

            # Create in-memory storage components for building the index
            docstore = SimpleDocumentStore()
            index_store = SimpleIndexStore()
            kvstore = SimpleKVStore()
            graph_store = SimpleGraphStore()

            # Combine all components into a StorageContext
            storage_context = StorageContext(
                vector_stores={DEFAULT_VECTOR_STORE: self.vector_store},
                docstore=docstore,
                index_store=index_store,
                graph_store=graph_store
            )

            # Create a new vector index from the current documents
            index = VectorStoreIndex.from_documents(
                self.documents,
                storage_context=storage_context,
                embed_model=self.embedding_model,
            )

            # Persist all storage components to disk individually
            docstore.persist(os.path.join(self.persist_dir, "docstore.json"))
            index_store.persist(os.path.join(self.persist_dir, "index_store.json"))
            kvstore.persist(os.path.join(self.persist_dir, "kvstore.json"))

            # Reset seen file manifest since this is a fresh build
            self._update_manifest([])
            return index

    def get_index(self):
        """
        Get the current vector index instance.
        """
        return self.index

    def get_bm25(self) -> bm25s.BM25:
        """
        Get the current BM25 index instance.
        """
        return self.bm25

    def refresh(self):
        """
        Refresh the state of the vector and BM25 index if new files have been added.

        This function scans the session data directory for new Markdown (.md) files,
        reloads and reindex the documents for both the lexical (BM25) and vector search systems.
        It ensures the indexes are synchronized with the current state of the data folder.
        """

        print("== == == [INFO] Refreshing BM25 and vector index from disk... == == ==\n")

        # List all Markdown files in the data directory
        md_files = [
            f for f in os.listdir(self.data_dir)
            if f.endswith(".md")
        ]
        print(os.listdir(self.data_dir))

        # Exit early if no Markdown files are found
        if not md_files:
            print("== == == [WARN] No markdown files found. Skipping refresh. == == ==\n")
            return

        # Identify newly added files
        new_files = [f for f in md_files if f not in self.seen_files]
        if not new_files:
            print("== == == [INFO] No new files detected. Skipping refresh. == == ==\n")
            return

        print(f"== == == [INFO] Found {len(new_files)} new file(s). Updating indexes... == == ==\n")
        self.raw_docs = []
        self.documents = []
        self.chunk_metadata = []

        # Read and clean each Markdown file, skipping any that are empty
        for filename in md_files:
            full_path = os.path.join(self.data_dir, filename)
            with open(full_path, "r", encoding="utf-8") as f:
                text = f.read().strip()
            if not text:
                print(f"== == == [WARN] Skipping empty file: {filename} == == ==")
                continue

            file_metadata, body_text = self._extract_metadata_block(text)

            chunks = self._chunk_by_tokens(body_text, file_metadata)
            self.raw_docs.extend(chunks)
            safe_meta = self._normalize_metadata(file_metadata)
            self.documents.extend([
                Document(
                    text=c,
                    metadata={**safe_meta, "source": filename, "chunk_id": i},
                )
                for i, c in enumerate(chunks)
            ])

        # If all files were empty, skip indexing
        if not self.raw_docs:
            print("== == == [WARN] No valid documents found. Aborting index refresh. == == ==\n")
            return

        # Tokenize all documents for BM25 indexing
        self.tokens = bm25s.tokenize(self.raw_docs)

        # Rebuild the BM25 index from scratch using the latest tokens
        self.bm25 = bm25s.BM25(corpus=self.raw_docs)
        self.bm25.index(self.tokens)

        # Insert the new documents into the vector index
        for doc in self.documents:
            self.index.insert(doc)

        # Persist the updated vector index to disk
        self.index.storage_context.persist()

        # Update the manifest with the new files
        self._update_manifest(new_files)
        print("== == == [INFO] Index refresh complete. == == ==\n")

    def clear_seen_files(self):
        """
        Clear the contents of seen_files.json by resetting it to an empty list.
        This ensures the session state does not persist between runs.
        """
        self.seen_files = []
        try:
            with open(self.manifest_path, "w", encoding="utf-8") as f:
                json.dump([], f)
            print("== == == [INFO] Cleared seen_files.json contents == == ==\n")
        except Exception as e:
            print(f"== == == [ERROR] Failed to clear seen_files.json: {e} == == ==\n")
