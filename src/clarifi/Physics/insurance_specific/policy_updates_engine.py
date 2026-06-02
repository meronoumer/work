# policy_updates_engine.py
"""
Policy Updates Engine - Database as Source of Truth

Shifts from PDF handling to structured insurance company testing/production databases as the ground truth for policy data.

Engine:
- Connects to a database (SQLite for simulation; extend to PostgreSQL/MySQL/Oracle for production).
- Defines a standardized policy schema (universal fields equivalent to Declarations Page + key forms).
- Polls/queries for new/updated policies.
- Extracts structured metadata (coverages, limits, endorsements, premiums).
- Computes Policy Integrity Index (PII) and flags potential PPFS violations (e.g., discrepancies, unfair terms).
- Updates vector store (FAISS) with embeddings for RAG/MCP integration.
- Simulates batch updates and real-time monitoring.

Universal fields (Declarations-equivalent truth):
- policy_number, insured, effective_dates, premiums
- coverages (limits, deductibles), exclusions, endorsements

Run to:
1. Create/simulate DB with sample policies.
2. Process updates.
3. Flag violations and update RAG DB.
"""

import sqlite3
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
import faiss
import os
import json
from datetime import datetime

# -----------------------------
# 1. Database Setup (Source of Truth)
# -----------------------------
DB_PATH = "insurance_policies.db"
VECTOR_DB_PATH = "policy_metadata_faiss.index"
METADATA_PATH = "policy_metadata.pkl"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Standardized policy table (universal across sectors)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS policies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        policy_number TEXT UNIQUE,
        insured_name TEXT,
        effective_date TEXT,
        expiration_date TEXT,
        total_premium REAL,
        coverage_json TEXT,  -- JSON for limits/deductibles/endorsements
        exclusions TEXT,
        status TEXT DEFAULT 'active',
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Sample data insertion (simulate existing + new policies)
    sample_policies = [
        ("POL001", "Acme Corp", "2025-01-01", "2026-01-01", 15000.0,
         json.dumps({"liability": {"limit": 1000000, "deductible": 5000}, "property": {"limit": 500000}}),
         "Standard exclusions: war, intentional acts", "active"),
        ("POL002", "Beta Inc", "2025-02-01", "2026-02-01", 22000.0,
         json.dumps({"liability": {"limit": 2000000, "deductible": 10000}}),
         "Additional cyber exclusion", "active"),
        # Violative example: mismatched premium vs coverage
        ("POL003", "Gamma LLC", "2025-03-01", "2026-03-01", 5000.0,  # Low premium for high coverage
         json.dumps({"liability": {"limit": 5000000, "deductible": 0}}),
         "No exclusions listed", "active")
    ]
    
    cursor.executemany('''
    INSERT OR REPLACE INTO policies 
    (policy_number, insured_name, effective_date, expiration_date, total_premium, coverage_json, exclusions, status)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', sample_policies)
    
    conn.commit()
    conn.close()
    print("Database initialized with sample policies")

# -----------------------------
# 2. Updates Processing & Violation Flagging
# -----------------------------
def process_updates():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM policies WHERE status='active'", conn)
    conn.close()
    
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    # Extract structured text for embedding
    df['text_repr'] = df.apply(lambda row: f"""
    Policy {row['policy_number']} for {row['insured_name']}.
    Effective {row['effective_date']} to {row['expiration_date']}.
    Premium: ${row['total_premium']}.
    Coverages: {row['coverage_json']}.
    Exclusions: {row['exclusions']}.
    """, axis=1)
    
    # Simple PPFS violation flags (extend with rules/physics nodes)
    df['ppi_score'] = 100.0
    df['flags'] = ""
    
    # Example rules
    for idx, row in df.iterrows():
        coverage = json.loads(row['coverage_json'])
        liability_limit = coverage.get('liability', {}).get('limit', 0)
        premium = row['total_premium']
        
        # Flag low premium vs high coverage (potential misrepresentation)
        if liability_limit > 3000000 and premium < 10000:
            df.at[idx, 'ppi_score'] -= 40
            df.at[idx, 'flags'] += "Potential unfair pricing; "
        
        # Flag missing exclusions
        if not row['exclusions'] or len(row['exclusions']) < 20:
            df.at[idx, 'ppi_score'] -= 20
            df.at[idx, 'flags'] += "Incomplete exclusions; "
    
    # Embed for RAG
    embeddings = model.encode(df['text_repr'].tolist(), show_progress_bar=True)
    embeddings = np.array(embeddings).astype('float32')
    
    # Update FAISS
    dimension = embeddings.shape[1]
    if os.path.exists(VECTOR_DB_PATH):
        index = faiss.read_index(VECTOR_DB_PATH)
    else:
        index = faiss.IndexFlatL2(dimension)
    
    index.add(embeddings)
    faiss.write_index(index, VECTOR_DB_PATH)
    
    # Save metadata
    metadata = df[['policy_number', 'ppi_score', 'flags']].to_dict('records')
    with open(METADATA_PATH, 'wb') as f:
        pickle.dump(metadata, f)
    
    print(f"Processed {len(df)} policies")
    print("Sample flags:")
    print(df[['policy_number', 'ppi_score', 'flags']].head())
    
    return df

# -----------------------------
# 3. Query Interface (RAG on DB Data)
# -----------------------------
def query_policies(query, k=3):
    if not os.path.exists(VECTOR_DB_PATH):
        print("Run process_updates() first")
        return []
    
    index = faiss.read_index(VECTOR_DB_PATH)
    with open(METADATA_PATH, 'rb') as f:
        metadata = pickle.load(f)
    
    model = SentenceTransformer('all-MiniLM-L6-v2')
    query_emb = model.encode([query])
    
    distances, indices = index.search(np.array(query_emb).astype('float32'), k)
    
    results = []
    for i, idx in enumerate(indices[0]):
        results.append({
            "rank": i+1,
            "policy_info": metadata[idx],
            "score": distances[0][i]
        })
    
    return results

# -----------------------------
# Demo Run
# -----------------------------
if __name__ == "__main__":
    init_db()
    process_updates()
    
    demo_query = "Find policies with potential unfair pricing"
    print(f"\nDemo Query: {demo_query}")
    results = query_policies(demo_query)
    
    for res in results:
        print(f"\nRank {res['rank']}:")
        print(res['policy_info'])