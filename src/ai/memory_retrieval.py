from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
from typing import List, Dict, Tuple
import time

class MemoryRetrieval:
    def __init__(self, model_name='all-MiniLM-L6-v2'):
        # Try to load the model, fallback to simple text-based retrieval if network fails
        try:
            # Lightweight model: 384 dims, ~80MB
            self.encoder = SentenceTransformer(model_name)
            self.dimension = 384
            self.use_embeddings = True
            print("[MemoryRetrieval] Successfully loaded sentence transformer model")
        except Exception as e:
            print(f"[MemoryRetrieval] Failed to load model ({e}), using fallback text-based retrieval")
            self.encoder = None
            self.dimension = 0
            self.use_embeddings = False
        
        self.index = faiss.IndexFlatL2(self.dimension) if self.use_embeddings else None
        self.memories = []
        
    def add_memory(self, content: str, importance: float, memory_type: str, tick: int):
        """Add memory without LLM"""
        # Calculate importance using heuristics
        importance_score = self._calculate_importance(content, memory_type)
        
        memory = {
            "content": content,
            "importance": importance_score,
            "type": memory_type,
            "tick": tick,
            "timestamp": time.time()
        }
        
        if self.use_embeddings:
            # Create embedding
            embedding = self.encoder.encode([content])[0]
            memory["embedding"] = embedding
            self.index.add(np.array([embedding]).astype('float32'))
        
        self.memories.append(memory)
        return memory
    
    def _calculate_importance(self, content: str, memory_type: str) -> float:
        """Rule-based importance scoring (NO LLM)"""
        base_scores = {
            "combat": 0.9,
            "social": 0.7,
            "trade": 0.6,
            "exploration": 0.4,
            "gathering": 0.3,
            "reflection": 0.95,
            "strategic": 0.85
        }
        
        score = base_scores.get(memory_type, 0.5)
        
        # Keyword boosting
        high_importance_keywords = ["attacked", "died", "alliance", "war", "betrayed", "insight", "strategy"]
        for keyword in high_importance_keywords:
            if keyword in content.lower():
                score = min(1.0, score + 0.2)
        
        return score
    
    def retrieve(self, query: str, current_tick: int, k: int = 10) -> List[Dict]:
        """Retrieve top-k relevant memories (NO LLM)"""
        if len(self.memories) == 0:
            return []
        
        if self.use_embeddings:
            # Encode query
            query_embedding = self.encoder.encode([query])[0]
            
            # Search index
            distances, indices = self.index.search(
                np.array([query_embedding]).astype('float32'), 
                min(k * 2, len(self.memories))
            )
            
            # Calculate composite scores
            candidates = []
            for dist, idx in zip(distances[0], indices[0]):
                if idx >= len(self.memories):
                    continue
                
                memory = self.memories[idx]
                
                # Recency score (exponential decay)
                tick_diff = current_tick - memory['tick']
                recency = np.exp(-tick_diff / 50.0)  # Half-life of 50 ticks
                
                # Relevance score (inverse of distance)
                relevance = 1.0 / (1.0 + dist)
                
                # Composite score
                score = (
                    0.4 * relevance +
                    0.3 * memory['importance'] +
                    0.3 * recency
                )
                
                candidates.append({
                    **memory,
                    "retrieval_score": score
                })
        else:
            # Use simple text-based retrieval as fallback
            candidates = []
            query_words = set(query.lower().split())
            
            for memory in self.memories:
                content_words = set(memory['content'].lower().split())
                # Simple word overlap scoring
                overlap = len(query_words.intersection(content_words))
                if overlap > 0:
                    # Recency score (exponential decay)
                    tick_diff = current_tick - memory['tick']
                    recency = np.exp(-tick_diff / 50.0)  # Half-life of 50 ticks
                    
                    # Simple relevance score based on word overlap
                    relevance = overlap / len(query_words)
                    
                    # Composite score
                    score = (
                        0.4 * relevance +
                        0.3 * memory['importance'] +
                        0.3 * recency
                    )
                    
                    candidates.append({
                        **memory,
                        "retrieval_score": score
                    })
        
        # Sort and return top-k
        candidates.sort(key=lambda x: x['retrieval_score'], reverse=True)
        return candidates[:k]
    
    def get_recent_memories(self, current_tick: int, ticks_back: int = 50) -> List[Dict]:
        """Get memories from recent ticks"""
        recent_memories = []
        for memory in self.memories:
            if current_tick - memory['tick'] <= ticks_back:
                recent_memories.append(memory)
        
        # Sort by importance and recency
        recent_memories.sort(key=lambda x: (x['importance'], current_tick - x['tick']), reverse=True)
        return recent_memories
    
    def get_important_memories(self, current_tick: int, k: int = 20) -> List[Dict]:
        """Get most important memories for reflection"""
        important_memories = [m for m in self.memories if m['importance'] > 0.7]
        important_memories.sort(key=lambda x: x['importance'], reverse=True)
        return important_memories[:k]
