import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin

class InternetSearch:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

    def _duckduckgo_search(self, query: str, max_results: int = 5) -> list[str]:
        """Performs a search using DuckDuckGo and returns a list of result URLs."""
        search_url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
        print(f"Searching DuckDuckGo for: {query}")
        try:
            response = requests.get(search_url, headers=self.headers, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            links = []
            for a_tag in soup.find_all('a', class_='result__url'):
                href = a_tag.get('href')
                if href and href.startswith("http"): # Ensure it's an absolute URL
                    links.append(href)
                if len(links) >= max_results:
                    break
            return links
        except requests.RequestException as e:
            print(f"Error during DuckDuckGo search: {e}")
            return []

    def get_webpage_content(self, url: str) -> str:
        """Fetches the content of a given URL and returns clean text."""
        print(f"Fetching content from: {url}")
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # Remove script, style, and other non-content elements
            for script in soup(["script", "style", "header", "footer", "nav", "form", "aside"]):
                script.extract()

            text = soup.get_text(separator='
', strip=True)
            return text
        except requests.RequestException as e:
            print(f"Error fetching content from {url}: {e}")
            return ""
        except Exception as e:
            print(f"Error processing content from {url}: {e}")
            return ""

    def search_and_summarize(self, query: str, max_search_results: int = 3, max_content_length: int = 2000) -> str:
        """
        Performs a search, fetches content from top results, and returns concatenated, cleaned text.
        """
        search_results = self._duckduckgo_search(query, max_results=max_search_results)
        if not search_results:
            return "No relevant search results found."

        all_content = []
        for url in search_results:
            content = self.get_webpage_content(url)
            if content:
                # Truncate content to avoid overwhelming the LLM
                all_content.append(content[:max_content_length])
        
        if not all_content:
            return "Could not retrieve content from search results."

        return "

--- Retrieved Content ---

" + "

".join(all_content)

if __name__ == "__main__":
    search_tool = InternetSearch()
    search_query = "latest cybersecurity threats 2024"
    
    print(f"Performing internet search for: {search_query}")
    results_summary = search_tool.search_and_summarize(search_query, max_search_results=2)
    print("
--- Summary of Internet Search Results ---")
    print(results_summary)
