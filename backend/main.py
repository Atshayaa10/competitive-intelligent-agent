import os
import sys
import json
import argparse
from typing import Annotated, List, TypedDict
from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from firecrawl import FirecrawlApp
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

# --- State Definition ---
class AgentState(TypedDict):
    target_urls: List[str]
    scraped_data: List[dict]
    correlated_signals: List[str]
    pivot_strategies: List[str]
    evidence: List[str] # New field for explainability
    logs: List[str]

# --- Node Components ---

# --- Structured Schemas ---

class ProductData(BaseModel):
    name: str = Field(description="Name of the product")
    price: float = Field(description="Current price of the product")
    currency: str = Field(description="Price currency")
    reviews: List[str] = Field(description="List of top 10 customer review snippets")
    material_details: str = Field(description="Details about product materials or build quality")
    stock_status: str = Field(description="Availability status (In Stock, Low Stock, etc.)")

def ingestion_agent(state: AgentState):
    """
    Scrapes data using Firecrawl with structured extraction for high accuracy.
    Uses 'extract' endpoint to get clean JSON directly from the LLM-ready markdown.
    """
    api_key = os.getenv("FIRECRAWL_API_KEY")
    if not api_key or api_key == "your_firecrawl_api_key_here":
        state['logs'].append("Ingestion Agent: No Firecrawl API Key found. Falling back to Mock Data.")
        mock_data = {
            "url": state['target_urls'][0],
            "data": {
                "name": "Rival Premium Leather Tote",
                "price": 149.99,
                "currency": "USD",
                "reviews": [
                    "The leather started peeling after 2 weeks.",
                    "Beautiful design but material durability is questionable.",
                    "Not worth the premium price due to poor stitching."
                ],
                "material_details": "Vegan Leather / Polyurethane blend",
                "stock_status": "In Stock"
            }
        }
        return {"scraped_data": [mock_data]}

    app = FirecrawlApp(api_key=api_key)
    
    scraped_results = []
    for url in state['target_urls']:
        state['logs'].append(f"Ingestion Agent: Crawling & Extracting {url}...")
        
        try:
            # High Accuracy: Using Firecrawl's extraction scheme
            # In v1.x SDK, app.extract is a cleaner way to get structured data
            response = app.extract([url], 
                schema=ProductData.model_json_schema()
            )
            
            # The SDK returns an ExtractResponse object, not a dict
            if response and hasattr(response, 'success') and response.success:
                data = getattr(response, 'data', {})
                # If it's a list (for multiple URLs), take the first one
                if isinstance(data, list) and len(data) > 0:
                    data = data[0]
                scraped_results.append({"url": url, "data": data})
            else:
                state['logs'].append(f"Warning: Extraction failed for {url}. Result: {response}")
                # Fallback to a simple scrape if extract fails
                scrape_res = app.scrape(url)
                scraped_results.append({"url": url, "data": scrape_res})

        except Exception as e:
            state['logs'].append(f"Error scraping {url}: {str(e)}")

    return {"scraped_data": scraped_results}

def get_llm():
    """Returns the LLM based on environment configuration."""
    provider = os.getenv("LLM_PROVIDER", "google").lower()
    if provider == "groq":
        return ChatGroq(model="llama-3.3-70b-versatile", groq_api_key=os.getenv("GROQ_API_KEY"))
    return ChatGoogleGenerativeAI(model="gemini-2.0-flash", google_api_key=os.getenv("GOOGLE_API_KEY"))

def correlation_agent(state: AgentState):
    """
    Correlates pricing shifts with sentiment nuances using the configured LLM.
    Identifies strategic openings based on real data.
    """
    llm = get_llm()
    state['logs'].append(f"Correlation Agent: Analyzing signals via {llm.__class__.__name__}...")
    
    # Prepare data for the LLM
    product_summaries = []
    for item in state['scraped_data']:
        data = item.get("data", {})
        summary = (
            f"Product: {data.get('name')}\n"
            f"Price: {data.get('price')} {data.get('currency')}\n"
            f"Materials: {data.get('material_details')}\n"
            f"Reviews: {chr(10).join(data.get('reviews', []))}"
        )
        product_summaries.append(summary)
    
    all_products_text = "\n---\n".join(product_summaries)
    
    prompt = (
        "You are a Competitive Intelligence Analyst. Analyze the following product data and identify "
        "any 'Critical Signals' that represent a market opening. Look for:\n"
        "1. Quality/Price mismatches (e.g. high price but complaints about durability).\n"
        "2. Repeating negative sentiment in reviews.\n"
        "3. Gaps in the competitor's offering.\n\n"
        f"Data:\n{all_products_text}\n\n"
        "IMPORTANT: You must justify your findings. For every signal, provide 'EVIDENCE' (e.g. a specific quote from a review or a price point).\n\n"
        "Return your analysis in this format:\n"
        "SIGNAL: [The Signal]\n"
        "EVIDENCE: [The source data or quote justifying this signal]\n"
    )
    
    try:
        response = llm.invoke(prompt)
        content = response if isinstance(response, str) else response.content
        
        signals = []
        evidence = []
        
        lines = content.split('\n')
        for line in lines:
            if line.upper().startswith('SIGNAL:'):
                signals.append(line.replace('SIGNAL:', '').strip())
            elif line.upper().startswith('EVIDENCE:'):
                evidence.append(line.replace('EVIDENCE:', '').strip())
        
        if not signals:
            signals = ["Stable market position detected."]
            evidence = ["Data analysis shows alignment between price, materials, and sentiment."]
            
    except Exception as e:
        state['logs'].append(f"Error in Correlation Agent LLM: {str(e)}")
        signals = ["Analysis incomplete (LLM Error)."]
        evidence = ["No evidence could be extracted due to system error."]

    return {"correlated_signals": signals, "evidence": evidence}

def strategy_agent(state: AgentState):
    """
    Suggests pivot strategies based on correlated signals using LLM.
    """
    llm = get_llm()
    state['logs'].append("Strategy Agent: Generating actionable pivot strategies...")
    
    signals_text = "\n".join(state['correlated_signals'])
    
    prompt = (
        "You are a Strategic business advisor. Based on these market signals, suggest 1-2 'TACTICAL PIVOT' strategies.\n"
        "Each strategy should be a single, powerful paragraph explaining exactly what the business should do to "
        "capitalize on the competitor's weakness.\n\n"
        f"Signals:\n{signals_text}\n\n"
        "Format as:\nTACTICAL PIVOT: [Your strategy description]\n"
        "If no aggressive pivot is needed, return: STRATEGY: Monitor for another cycle."
    )
    
    try:
        response = llm.invoke(prompt)
        content = response if isinstance(response, str) else response.content
        strategies = [s.strip() for s in content.split('\n') if s.strip() and ('TACTICAL' in s.upper() or 'STRATEGY' in s.upper())]
        if not strategies:
            strategies = [content]
    except Exception as e:
        state['logs'].append(f"Error in Strategy Agent LLM: {str(e)}")
        strategies = ["STRATEGY: Monitor for another 24h cycle; no aggressive pivot required."]

    return {"pivot_strategies": strategies}

# --- Graph Construction ---

workflow = StateGraph(AgentState)

workflow.add_node("ingest", ingestion_agent)
workflow.add_node("correlate", correlation_agent)
workflow.add_node("strategize", strategy_agent)

workflow.set_entry_point("ingest")
workflow.add_edge("ingest", "correlate")
workflow.add_edge("correlate", "strategize")
workflow.add_edge("strategize", END)

# Compile the graph
market_intelligence_graph = workflow.compile()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Market Intelligence Agent CLI")
    parser.add_argument("--url", type=str, help="Product URL to analyze", required=True)
    args = parser.parse_args()

    initial_state = {
        "target_urls": [args.url],
        "scraped_data": [],
        "correlated_signals": [],
        "pivot_strategies": [],
        "evidence": [],
        "logs": []
    }
    
    final_state = None
    # Compile the graph (it was already compiled above, but we need the result)
    result = market_intelligence_graph.invoke(initial_state)
    
    # Print only the JSON result for the API to parse
    output = {
        "signals": result["correlated_signals"],
        "strategies": result["pivot_strategies"],
        "evidence": result["evidence"],
        "logs": result["logs"]
    }
    print(json.dumps(output))
