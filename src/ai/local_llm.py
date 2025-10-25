import requests
import json
import asyncio
from typing import Optional, Dict, Any

class LocalLLM:
    def __init__(self, model="llama3.2:3b", base_url="http://localhost:11434"):
        self.model = model
        self.base_url = base_url
    
    def generate(self, prompt: str, system_message: Optional[str] = None, max_tokens: int = 150, temperature: float = 0.5) -> str:
        """Generate response using local Ollama LLM"""
        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "num_predict": max_tokens,
                        "temperature": temperature
                    }
                },
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()["message"]["content"]
        except Exception as e:
            print(f"[LocalLLM] Error: {e}")
            return f"[Error: {str(e)}]"
    
    async def generate_async(self, prompt: str, system_message: Optional[str] = None, max_tokens: int = 150, temperature: float = 0.5) -> str:
        """Async wrapper for generate"""
        return await asyncio.to_thread(self.generate, prompt, system_message, max_tokens, temperature)

# Global instance
local_llm = LocalLLM()
