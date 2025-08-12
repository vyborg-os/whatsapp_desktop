"""
Memory Manager - Handles vector database and context storage.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
import json
import sqlite3
from datetime import datetime
import hashlib

try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

logger = logging.getLogger(__name__)

class MemoryManager:
    """Manages long-term memory using vector database and metadata storage."""
    
    def __init__(self, config):
        self.config = config
        self.memory_dir = config.memory_dir
        self.db_path = self.memory_dir / "memory.db"
        self.vector_db = None
        self.embedding_model = None
        self.collection = None
        
        self._initialize_storage()
    
    def _initialize_storage(self):
        """Initialize vector database and metadata storage."""
        logger.info("🧠 Initializing memory system...")
        
        try:
            # Initialize embedding model if available
            if SENTENCE_TRANSFORMERS_AVAILABLE:
                self.embedding_model = SentenceTransformer(self.config.memory.embedding_model)
                logger.info(f"✅ Embedding model loaded: {self.config.memory.embedding_model}")
            else:
                logger.warning("⚠️ SentenceTransformers not available - memory search will be limited")
                self.embedding_model = None
            
            # Initialize vector database
            if CHROMA_AVAILABLE and self.config.memory.vector_db == "chroma" and self.embedding_model:
                self._initialize_chroma()
            else:
                logger.warning("ChromaDB or embeddings not available, using simple storage")
                self._initialize_simple_storage()
            
            # Initialize SQLite for metadata
            self._initialize_metadata_db()
            
            logger.info("✅ Memory system initialized")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize memory system: {e}")
            # Don't raise - allow agent to continue without full memory features
    
    def _initialize_chroma(self):
        """Initialize ChromaDB vector database."""
        try:
            self.vector_db = chromadb.PersistentClient(
                path=str(self.memory_dir / "chroma"),
                settings=Settings(anonymized_telemetry=False)
            )
            
            # Get or create collection
            self.collection = self.vector_db.get_or_create_collection(
                name="agent_memory",
                metadata={"description": "AI Desktop Agent memory storage"}
            )
            
            logger.info("✅ ChromaDB initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise
    
    def _initialize_simple_storage(self):
        """Initialize simple JSON-based storage as fallback."""
        self.simple_storage_path = self.memory_dir / "simple_memory.json"
        if not self.simple_storage_path.exists():
            with open(self.simple_storage_path, 'w') as f:
                json.dump({"memories": []}, f)
    
    def _initialize_metadata_db(self):
        """Initialize SQLite database for metadata."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                user_input TEXT NOT NULL,
                agent_response TEXT NOT NULL,
                source TEXT DEFAULT 'text',
                embedding_id TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT NOT NULL,
                file_name TEXT NOT NULL,
                file_type TEXT,
                size INTEGER,
                hash TEXT,
                tags TEXT,
                timestamp TEXT NOT NULL,
                source_app TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workflows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                steps TEXT NOT NULL,
                app_context TEXT,
                timestamp TEXT NOT NULL
            )
        """)
        
        conn.commit()
        conn.close()
    
    async def store_interaction(self, user_input: str, agent_response: str, source: str = "text") -> str:
        """Store a user-agent interaction in memory."""
        try:
            timestamp = datetime.now().isoformat()
            interaction_id = hashlib.md5(f"{timestamp}{user_input}".encode()).hexdigest()
            
            # Store in vector database if available
            if self.collection:
                # Create embedding for the interaction
                text_to_embed = f"User: {user_input}\nAgent: {agent_response}"
                embedding = self.embedding_model.encode([text_to_embed])[0].tolist()
                
                self.collection.add(
                    embeddings=[embedding],
                    documents=[text_to_embed],
                    metadatas=[{
                        "type": "interaction",
                        "timestamp": timestamp,
                        "source": source,
                        "user_input": user_input[:200],  # Truncate for metadata
                        "agent_response": agent_response[:200]
                    }],
                    ids=[interaction_id]
                )
            
            # Store metadata in SQLite
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO interactions (timestamp, user_input, agent_response, source, embedding_id)
                VALUES (?, ?, ?, ?, ?)
            """, (timestamp, user_input, agent_response, source, interaction_id))
            conn.commit()
            conn.close()
            
            return interaction_id
            
        except Exception as e:
            logger.error(f"Failed to store interaction: {e}")
            return ""
    
    async def search_memories(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search for relevant memories based on query."""
        try:
            if not self.collection or not self.embedding_model:
                # Fallback to simple text search in SQLite
                return await self._simple_text_search(query, limit)
            
            # Create embedding for query
            query_embedding = self.embedding_model.encode([query])[0].tolist()
            
            # Search in vector database
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                include=["documents", "metadatas", "distances"]
            )
            
            memories = []
            if results['documents']:
                for i, doc in enumerate(results['documents'][0]):
                    memory = {
                        "content": doc,
                        "metadata": results['metadatas'][0][i],
                        "similarity": 1 - results['distances'][0][i]  # Convert distance to similarity
                    }
                    
                    # Only include memories above similarity threshold
                    if memory["similarity"] >= self.config.memory.similarity_threshold:
                        memories.append(memory)
            
            return memories
            
        except Exception as e:
            logger.error(f"Failed to search memories: {e}")
            return []
    
    async def _simple_text_search(self, query: str, limit: int) -> List[Dict[str, Any]]:
        """Simple text-based search fallback."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT user_input, agent_response, timestamp
                FROM interactions
                WHERE user_input LIKE ? OR agent_response LIKE ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (f"%{query}%", f"%{query}%", limit))
            
            results = cursor.fetchall()
            conn.close()
            
            memories = []
            for row in results:
                memories.append({
                    "content": f"User: {row[0]}\nAgent: {row[1]}",
                    "metadata": {"timestamp": row[2], "type": "interaction"},
                    "similarity": 0.5  # Default similarity for text search
                })
            
            return memories
            
        except Exception as e:
            logger.error(f"Simple text search failed: {e}")
            return []
    
    async def store_file(self, file_path: str, tags: List[str] = None, source_app: str = None) -> str:
        """Store file metadata and create searchable index."""
        try:
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                return ""
            
            # Calculate file hash
            file_hash = hashlib.md5(file_path_obj.read_bytes()).hexdigest()
            
            # Store in database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO files (file_path, file_name, file_type, size, hash, tags, timestamp, source_app)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(file_path_obj),
                file_path_obj.name,
                file_path_obj.suffix,
                file_path_obj.stat().st_size,
                file_hash,
                json.dumps(tags or []),
                datetime.now().isoformat(),
                source_app
            ))
            conn.commit()
            conn.close()
            
            return file_hash
            
        except Exception as e:
            logger.error(f"Failed to store file: {e}")
            return ""
    
    async def store_workflow(self, name: str, description: str, steps: List[Dict[str, Any]], app_context: str = None) -> str:
        """Store a learned workflow."""
        try:
            workflow_id = hashlib.md5(f"{name}{datetime.now().isoformat()}".encode()).hexdigest()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO workflows (name, description, steps, app_context, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (
                name,
                description,
                json.dumps(steps),
                app_context,
                datetime.now().isoformat()
            ))
            conn.commit()
            conn.close()
            
            return workflow_id
            
        except Exception as e:
            logger.error(f"Failed to store workflow: {e}")
            return ""
    
    def get_memory_count(self) -> int:
        """Get total number of stored memories."""
        try:
            if self.collection:
                return self.collection.count()
            return 0
        except:
            return 0
    
    def get_recent_interactions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent interactions from database."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT timestamp, user_input, agent_response, source
                FROM interactions
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
            
            results = cursor.fetchall()
            conn.close()
            
            interactions = []
            for row in results:
                interactions.append({
                    "timestamp": row[0],
                    "user_input": row[1],
                    "agent_response": row[2],
                    "source": row[3]
                })
            
            return interactions
            
        except Exception as e:
            logger.error(f"Failed to get recent interactions: {e}")
            return []
    
    async def shutdown(self):
        """Shutdown memory manager."""
        logger.info("🛑 Shutting down memory manager...")
        # Cleanup if needed
