# state_regulations_rag_engine.py
"""
Automated Web Scraping + RAG Pipeline for Top 10 State Insurance Regulations

Focus: Top 10 states by direct premiums written (~70% market volume, 2024-2025 NAIC data):
1. California (~12%)
2. New York (~10%)
3. Texas (~9%)
4. Florida (~7%)
5. Pennsylvania (~4%)
6. Illinois (~4%)
7. New Jersey (~3.5%)
8. Ohio (~3%)
9. Michigan (~3%)
10. Georgia (~2.8%)

Pipeline:
- Scrape NAIC model laws (universal baseline) + state-specific statutes/bulletins.
- Clean and chunk text.
- Embed with Sentence Transformers.
- Store in local FAISS vector DB.
- Simple RAG query demo (expandable to MCP integration).

Run once to build DB; query interactively.
"""

import os
import requests
from bs4 import BeautifulSoup
import re
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
import pickle

# -----------------------------
# 1. Top 10 States & Key URLs (2025 Sources)
# -----------------------------
TOP_STATES = {
    "California": "https://www.insurance.ca.gov/01-consumers/105-laws/laws-regs.cfm",
    "New York": "https://www.dfs.ny.gov/insurance/ogco2001/rg011101.htm",  # Unfair practices example
    "Texas": "https://www.tdi.texas.gov/title/index.html",  # Texas Insurance Code
    "Florida": "https://www.floir.com/sections/legal/statutes.aspx",
    "Pennsylvania": "https://www.insurance.pa.gov/Regulations/Laws/Pages/default.aspx",
    "Illinois": "https://insurance.illinois.gov/Laws-Rules/illinois-insurance-code.html",
    "New Jersey": "https://www.state.nj.us/dobi/division_insurance/lawsregs.htm",
    "Ohio": "https://insurance.ohio.gov/legal/laws-rules",
    "Michigan": "https://www.michigan.gov/difs/laws-rules",
    "Georgia": "https://oci.georgia.gov/laws-rules-regulations"
}

NAIC_BASE = "https://content.naic.org/model-laws"
NAIC_MODELS = {
    "Unfair Trade Practices": "https://content.naic.org/sites/default/files/model-law-880.pdf",
    "Unfair Claims Practices": "https://content.naic.org/sites/default/files/model-law-900.pdf"
}

# Output dirs
TEXT_DIR = "regulations_text"
VECTOR_DB_PATH = "regulations_faiss.index"
METADATA_PATH = "regulations_metadata.pkl"

os.makedirs(TEXT_DIR, exist_ok=True)

# -----------------------------
# 2. Scraping & Text Extraction
# -----------------------------
def fetch_and_clean(url, source_name):
    try:
        headers = {'User-Agent': 'Regulatory Research Bot 1.0 (educational/non-commercial)'}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        if url.endswith('.pdf'):
            # Simple PDF text extraction placeholder (use PyPDF2 in production)
            print(f"PDF download for {source_name}: {url} (implement PDF reader)")
            return [f"PDF content placeholder for {source_name}"]
        
        soup = BeautifulSoup(response.text, 'html.parser')
        # Remove scripts/styles
        for script in soup(["script", "style"]):
            script.decompose()
        
        text = soup.get_text()
        # Clean whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        # Split into paragraphs/sentences
        paragraphs = re.split(r'\n\s*\n', text)
        return [p.strip() for p in paragraphs if len(p) > 50]
    
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return []

def build_corpus():
    corpus = []
    metadata = []
    
    # NAIC universals
    for name, url in NAIC_MODELS.items():
        chunks = fetch_and_clean(url, f"NAIC {name}")
        corpus.extend(chunks)
        metadata.extend([{"source": "NAIC", "model": name, "url": url}] * len(chunks))
    
    # Top states
    for state, url in TOP_STATES.items():
        chunks = fetch_and_clean(url, state)
        corpus.extend(chunks)
        metadata.extend([{"source": state, "type": "statutes", "url": url}] * len(chunks))
    
    # Save raw text
    for i, chunk in enumerate(corpus):
        with open(os.path.join(TEXT_DIR, f"chunk_{i}.txt"), 'w', encoding='utf-8') as f:
            f.write(chunk)
    
    return corpus, metadata

# -----------------------------
# 3. Embedding & Vector DB
# -----------------------------
def build_rag_db():
    if os.path.exists(VECTOR_DB_PATH):
        print("Loading existing DB...")
        index = faiss.read_index(VECTOR_DB_PATH)
        with open(METADATA_PATH, 'rb') as f:
            metadata = pickle.load(f)
        return index, metadata
    
    print("Building corpus...")
    corpus, metadata = build_corpus()
    
    print("Embedding...")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    embeddings = model.encode(corpus, show_progress_bar=True)
    embeddings = np.array(embeddings).astype('float32')
    
    # FAISS index
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)
    
    faiss.write_index(index, VECTOR_DB_PATH)
    with open(METADATA_PATH, 'wb') as f:
        pickle.dump(metadata, f)
    
    print(f"DB built: {len(corpus)} chunks from top 10 states + NAIC")
    return index, metadata

# -----------------------------
# 4. Query Interface (RAG Demo)
# -----------------------------
def query_regulations(query, k=5):
    index, metadata = build_rag_db()
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    query_emb = model.encode([query])
    distances, indices = index.search(np.array(query_emb).astype('float32'), k)
    
    results = []
    for i, idx in enumerate(indices[0]):
        with open(os.path.join(TEXT_DIR, f"chunk_{idx}.txt"), 'r', encoding='utf-8') as f:
            text = f.read()
        results.append({
            "rank": i+1,
            "text": text[:1000] + ("..." if len(text) > 1000 else ""),
            "metadata": metadata[idx]
        })
    
    return results

# -----------------------------
# Demo Run
# -----------------------------
if __name__ == "__main__":
    print("Building/Load RAG DB for top 10 states + NAIC...")
    build_rag_db()
    
    demo_query = "What are unfair claims settlement practices in Texas?"
    print(f"\nDemo Query: {demo_query}")
    results = query_regulations(demo_query)
    
    for res in results:
        print(f"\nRank {res['rank']} [{res['metadata']['source']}]:")
        print(res['text'])