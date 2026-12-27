import requests
import streamlit as st

from tavily import TavilyClient

client = TavilyClient(api_key=st.secrets["TAVILY_API_KEY"])

def tavily_search(query):
    response = client.search(query,max_results=5)

    results=[]

    for i,r in enumerate(response["results"],1):
        title=r.get("title","Unknown")
        url=r.get("url","")
        snippet=r.get("content","").strip()

        if len(snippet)>300:
            snippet=snippet[:300].rsplit(" ",1)[0]+"..."

        results.append(f"{i}. **{title}**\n   {url}\n   {snippet}")
    return "\n\n".join(results)