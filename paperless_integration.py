import os
import requests
from dotenv import load_dotenv

load_dotenv()

class PaperlessIntegration:
    def __init__(self):
        self.paperless_url = os.getenv("PAPERLESS_URL")
        self.paperless_api_token = os.getenv("PAPERLESS_API_TOKEN")

        if not self.paperless_url or not self.paperless_api_token:
            raise ValueError("PAPERLESS_URL and PAPERLESS_API_TOKEN must be set in the .env file.")

        self.headers = {
            "Authorization": f"Token {self.paperless_api_token}",
            "Accept": "application/json",
        }
        self.base_api_url = f"{self.paperless_url}/api"

    def _make_request(self, method: str, endpoint: str, **kwargs):
        url = f"{self.base_api_url}{endpoint}"
        try:
            response = requests.request(method, url, headers=self.headers, **kwargs)
            response.raise_for_status()  # Raise an HTTPError for bad responses (4xx or 5xx)
            return response.json()
        except requests.exceptions.HTTPError as e:
            print(f"HTTP Error: {e.response.status_code} - {e.response.text}")
            raise
        except requests.exceptions.RequestException as e:
            print(f"Request Error: {e}")
            raise

    def get_documents(self, page: int = 1, page_size: int = 10, **kwargs):
        """Fetches a list of documents."""
        return self._make_request("GET", f"/documents/", params={"page": page, "page_size": page_size, **kwargs})

    def get_document_content(self, document_id: int):
        """Fetches the raw text content of a document."""
        url = f"{self.base_api_url}/documents/{document_id}/download/?original=true"
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            # Assuming the content is text, or can be decoded as such
            return response.text
        except requests.exceptions.RequestException as e:
            print(f"Error fetching document content for ID {document_id}: {e}")
            raise

    def get_document(self, document_id: int):
        """Fetches details of a specific document."""
        return self._make_request("GET", f"/documents/{document_id}/")

    def update_document(self, document_id: int, **kwargs):
        """Updates a document's metadata (e.g., tags, document_type, title, content)."""
        return self._make_request("PATCH", f"/documents/{document_id}/", json=kwargs)

    def get_tags(self, **kwargs):
        """Fetches a list of available tags."""
        return self._make_request("GET", "/tags/", params=kwargs)

    def create_tag(self, name: str, color: str = "#aabbcc"):
        """Creates a new tag."""
        return self._make_request("POST", "/tags/", json={"name": name, "color": color})

    def ensure_tags_exist(self, tag_names: list[str]) -> list[int]:
        """Ensures a list of tags exist and returns their IDs. Creates them if they don't."""
        existing_tags = self.get_tags(page_size=9999)["results"] # Fetch all tags
        existing_tag_map = {tag["name"].lower(): tag["id"] for tag in existing_tags}
        
        tag_ids = []
        for tag_name in tag_names:
            if tag_name.lower() in existing_tag_map:
                tag_ids.append(existing_tag_map[tag_name.lower()])
            else:
                print(f"Tag '{tag_name}' not found. Creating it.")
                # Basic default color, consider making this configurable or smarter
                new_tag = self.create_tag(name=tag_name, color="#888888") 
                tag_ids.append(new_tag["id"])
        return tag_ids

    def classify_and_tag_document(self, document_id: int, llm_processor: any):
        """
        Fetches a document, uses the LLM to classify and tag it, then updates Paperless-NGX.
        llm_processor is expected to be an instance of RAGSystem or similar with an 'ask' method.
        """
        print(f"Fetching document ID: {document_id} from Paperless-NGX...")
        doc_details = self.get_document(document_id)
        doc_content = self.get_document_content(document_id)

        prompt = f"""You are an expert document classifier and tagger for financial documents in a German bank cybersecurity context.
Analyze the following document content and provide:
1. A concise title for the document.
2. A document type (e.g., 'Rechnung', 'Gehaltsabrechnung', 'Vertrag', 'Steuerbescheid', 'Kontoauszug', 'Sicherheitsbericht', 'Audit-Protokoll').
3. A list of relevant tags (up to 5 tags, comma-separated, e.g., 'Steuer', '2024', 'Müller', 'Versicherung', 'Privat').
4. Whether the document contains sensitive personal information (True/False).

Document Content (ID: {document_id}, original title: "{doc_details.get('title', 'N/A')}"):
---
{doc_content[:4000]} # Limit content to avoid context window issues
---

Provide your answer in a structured JSON format:
{{
  "title": "Generated Document Title",
  "document_type": "Generated Document Type",
  "tags": ["Tag1", "Tag2", "Tag3"],
  "contains_sensitive_info": true/false
}}
"""
        print(f"Sending document content to LLM for classification and tagging...")
        try:
            llm_response_str = llm_processor.ask(prompt)
            print(f"LLM Raw Response: {llm_response_str}") # Debugging LLM raw output

            # Attempt to parse the JSON response
            llm_response_json = json.loads(llm_response_str.strip().replace("```json", "").replace("```", ""))
            
            new_title = llm_response_json.get("title")
            new_doc_type_name = llm_response_json.get("document_type")
            suggested_tags = llm_response_json.get("tags", [])
            contains_sensitive_info = llm_response_json.get("contains_sensitive_info", False)

            update_payload = {"title": new_title}
            
            # Handle document type
            document_types = self._make_request("GET", "/document_types/", params={"page_size": 9999})["results"]
            doc_type_map = {dt["name"].lower(): dt["id"] for dt in document_types}
            if new_doc_type_name and new_doc_type_name.lower() in doc_type_map:
                update_payload["document_type"] = doc_type_map[new_doc_type_name.lower()]
            else:
                print(f"Document type '{new_doc_type_type}' not found in Paperless. Skipping document type update.")
                # Optionally create the document type, but often this is a fixed list.

            # Handle tags
            if suggested_tags:
                tag_ids = self.ensure_tags_exist(suggested_tags)
                update_payload["tags"] = tag_ids

            print(f"Updating Paperless-NGX document {document_id} with: {update_payload}")
            updated_doc = self.update_document(document_id, **update_payload)
            return {
                "message": f"Document {document_id} updated successfully.",
                "updated_document": updated_doc,
                "contains_sensitive_info": contains_sensitive_info
            }

        except json.JSONDecodeError as e:
            raise ValueError(f"LLM response was not valid JSON: {llm_response_str}. Error: {e}")
        except Exception as e:
            raise RuntimeError(f"Error during classification and tagging: {e}")

if __name__ == "__main__":
    # Example usage - this part requires a running Paperless-NGX instance with API token
    # and some documents.
    try:
        import json
        paperless_int = PaperlessIntegration()
        # You'll need to know a document_id that exists in your Paperless-NGX
        # For testing, you might fetch the latest document:
        recent_docs = paperless_int.get_documents(page_size=1)
        if recent_docs["results"]:
            test_doc_id = recent_docs["results"][0]["id"]
            print(f"Attempting to classify and tag document ID: {test_doc_id}")
            # This requires a dummy RAGSystem with an 'ask' method
            class DummyRAGSystem:
                def ask(self, prompt: str) -> str:
                    # Simulate LLM response for classification
                    if "Steuerdokumente" in prompt:
                        return json.dumps({
                            "title": "Rechnung Musterfirma 2024",
                            "document_type": "Rechnung",
                            "tags": ["Rechnung", "Musterfirma", "2024"],
                            "contains_sensitive_info": False
                        })
                    return json.dumps({
                        "title": "General Document",
                        "document_type": "Sonstiges",
                        "tags": ["Untagged"],
                        "contains_sensitive_info": False
                    })
            
            dummy_rag = DummyRAGSystem()
            result = paperless_int.classify_and_tag_document(test_doc_id, dummy_rag)
            print(json.dumps(result, indent=2))
        else:
            print("No documents found in Paperless-NGX to test with.")
    except ValueError as e:
        print(f"Configuration Error: {e}")
    except requests.exceptions.RequestException as e:
        print(f"Network or API Error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
