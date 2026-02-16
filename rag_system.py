import os
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_community.llms import Ollama
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from dotenv import load_dotenv

load_dotenv()

# Configuration for Ollama models
OLLAMA_LLM_MODEL = os.getenv("OLLAMA_LLM_MODEL", "llama3")
OLLAMA_EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
CHROMA_DB_PATH = "./chroma_db"

class RAGSystem:
    def __init__(self):
        self.vectorstore = None
        self.llm = Ollama(model=OLLAMA_LLM_MODEL)
        self.embeddings = OllamaEmbeddings(model=OLLAMA_EMBEDDING_MODEL)
        self._initialize_vectorstore()

    def _initialize_vectorstore(self):
        """Initializes or loads the Chroma vectorstore."""
        if os.path.exists(CHROMA_DB_PATH) and os.listdir(CHROMA_DB_PATH):
            print("Loading existing ChromaDB vectorstore...")
            self.vectorstore = Chroma(persist_directory=CHROMA_DB_PATH, embedding_function=self.embeddings)
        else:
            print("ChromaDB vectorstore not found or empty. It will be created upon indexing documents.")
            self.vectorstore = Chroma(persist_directory=CHROMA_DB_PATH, embedding_function=self.embeddings)
            self.vectorstore.persist() # Ensure directory structure is created

    def load_documents(self, data_dir: str = "./data"):
        """Loads documents from the specified directory."""
        documents = []
        for file_name in os.listdir(data_dir):
            file_path = os.path.join(data_dir, file_name)
            if file_name.endswith(".txt"):
                loader = TextLoader(file_path)
                documents.extend(loader.load())
            elif file_name.endswith(".pdf"):
                loader = PyPDFLoader(file_path)
                documents.extend(loader.load())
            # Add more document types as needed (e.g., .md, .docx)
        return documents

    def chunk_documents(self, documents):
        """Splits documents into smaller chunks."""
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        chunks = text_splitter.split_documents(documents)
        return chunks

    def index_documents(self, documents):
        """Generates embeddings and stores them in the vectorstore."""
        if not documents:
            print("No documents to index.")
            return

        print(f"Indexing {len(documents)} document chunks...")
        # Clear existing collection if re-indexing
        # self.vectorstore.delete_collection() # This would delete everything. Consider a more granular update.
        self.vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            persist_directory=CHROMA_DB_PATH
        )
        self.vectorstore.persist()
        print("Documents indexed successfully.")

    def ask(self, question: str) -> str:
        """Performs RAG to answer a question."""
        if not self.vectorstore:
            return "RAG system not initialized. Please index documents first."

        # Define the prompt for the LLM
        # This prompt explicitly states to use the provided context and avoid external knowledge.
        prompt_template = """Use the following pieces of context to answer the question at the end.
If you don't know the answer, just say that you don't know, don't try to make up an answer.
Also, ensure your answer is concise and directly addresses the question.

{context}

Question: {question}
Helpful Answer:"""
        qa_prompt = PromptTemplate(template=prompt_template, input_variables=["context", "question"])

        qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff", # "stuff" means stuffing all retrieved documents into the prompt
            retriever=self.vectorstore.as_retriever(),
            chain_type_kwargs={"prompt": qa_prompt},
            return_source_documents=False # Set to True if you want to see the sources
        )

        print(f"Asking RAG system: {question}")
        response = qa_chain.invoke({"query": question})
        return response["result"]

if __name__ == "__main__":
    # Example usage
    rag_system = RAGSystem()

    # Create dummy documents for testing
    dummy_doc_path = "./data/cybersecurity_overview.txt"
    with open(dummy_doc_path, "w") as f:
        f.write("Cybersecurity is the practice of protecting systems, networks, and programs from digital attacks. These cyberattacks are usually aimed at accessing, changing, or destroying sensitive information; extorting money from users; or interrupting normal business processes. Implementing strong passwords, multi-factor authentication, and regular software updates are crucial. Phishing is a common social engineering technique used by attackers.")

    # Load and index documents
    docs = rag_system.load_documents()
    chunks = rag_system.chunk_documents(docs)
    rag_system.index_documents(chunks)

    # Ask a question
    answer = rag_system.ask("What is cybersecurity?")
    print(f"
Answer to 'What is cybersecurity?':
{answer}")

    answer_phishing = rag_system.ask("What is phishing?")
    print(f"
Answer to 'What is phishing?':
{answer_phishing}")

    answer_unknown = rag_system.ask("What is the capital of France?")
    print(f"
Answer to 'What is the capital of France?':
{answer_unknown}")

    # Clean up dummy document
    os.remove(dummy_doc_path)
