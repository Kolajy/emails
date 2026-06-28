import urllib.request
import urllib.error
import json

class EmailClassifier:
    def __init__(self, host="http://localhost:11434", model="qwen2.5:7b", temperature=0.1, categories=None):
        self.host = host.rstrip('/')
        self.model = model
        self.temperature = temperature
        self.categories = categories or ["Important", "Newsletter/Promotion", "Receipt/Transaction", "Spam/Junk", "Update/Notification"]

    def _query_ollama(self, prompt):
        """Sends a prompt to the Ollama API with format='json' and returns the parsed JSON response."""
        url = f"{self.host}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "format": "json",
            "stream": False,
            "options": {
                "temperature": self.temperature
            }
        }
        
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            url, 
            data=data, 
            headers={"Content-Type": "application/json"}
        )
        
        raw_response = ""
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                resp_data = response.read().decode('utf-8')
                resp_json = json.loads(resp_data)
                raw_response = resp_json.get("response", "").strip()
                
                # If response is empty, check the thinking field (common in Qwen 3.5 thinking models under format=json)
                if not raw_response or raw_response == "{}":
                    raw_response = resp_json.get("thinking", "").strip()
                
                # Strip <think>...</think> tags if present
                if "<think>" in raw_response:
                    parts = raw_response.split("</think>")
                    if len(parts) > 1:
                        raw_response = parts[-1].strip()
                
                # Strip markdown code blocks if present
                import re
                if "```" in raw_response:
                    match = re.search(r"```(?:json)?\s*(.*?)\s*```", raw_response, re.DOTALL)
                    if match:
                        raw_response = match.group(1).strip()
                
                return json.loads(raw_response)
        except urllib.error.URLError as e:
            raise ConnectionError(f"Cannot connect to Ollama at {self.host}. Is Ollama running? Error: {e}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON response from Ollama. Raw output: '{raw_response}'. Error: {e}")

    def classify(self, email):
        """
        Classifies an email dictionary containing 'subject', 'sender', 'date', and 'body'.
        Returns a dict: {'category': ..., 'confidence': ..., 'reasoning': ...}
        """
        categories_str = ", ".join([f'"{c}"' for c in self.categories])
        
        prompt = f"""
You are an expert email classifier assistant. Analyze the email below and classify it into exactly one of these categories:
{categories_str}

Email Details:
Sender: {email.get('sender', '')}
Subject: {email.get('subject', '')}
Date: {email.get('date', '')}
Body Snippet:
{email.get('body', '')[:2000]}

Respond ONLY with a JSON object containing these exact keys:
1. "category": Must be exactly one of the categories listed above.
2. "confidence": A float value between 0.0 and 1.0 representing how confident you are in the classification.
3. "reasoning": A brief one-sentence reason explaining why you chose this category.

Example output:
{{
  "category": "Receipt/Transaction",
  "confidence": 0.95,
  "reasoning": "The email is an invoice confirmation for a monthly subscription payment."
}}
"""
        try:
            result = self._query_ollama(prompt)
            # Ensure the returned category is one of the valid options
            cat = result.get("category", "")
            if cat not in self.categories:
                # Fallback to closest match or general category if LLM hallucinated
                matched = next((c for c in self.categories if c.lower() in cat.lower()), None)
                result["category"] = matched or "Update/Notification"
            
            # Ensure confidence is a float
            try:
                result["confidence"] = float(result.get("confidence", 0.5))
            except (ValueError, TypeError):
                result["confidence"] = 0.5
                
            return result
        except Exception as e:
            # Return a fallback classification on error
            return {
                "category": "Update/Notification",
                "confidence": 0.0,
                "reasoning": f"Error during classification: {str(e)}"
            }
