import os
from typing import TypedDict, Annotated

import psycopg
import operator


from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver 
from langchain_core.messages import (
    AnyMessage, HumanMessage, AIMessage, SystemMessage
)

from langchain_groq import ChatGroq

from tools.tavily_tool import tavily_search
from tools.flight_tool import search_flights

from dotenv import load_dotenv

load_dotenv()


llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.3
)
DATABASE_URL=os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing from .env")

class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str
    flight_results: str
    hotel_results: str
    itinerary: str
    llm_calls: int


def flight_agent(state:TravelState):
    query=state["user_query"]
    flight_data=search_flights(query)
    return{
        "flight_results": flight_data,
        "messages":[
            AIMessage(content=f"FFlight results fetched")
        ],
        "llm_calls": state.get("llm_calls", 0) + 1
    }

def hotel_agent(state:TravelState):
    query=f"Best hotels for {state['user_query']}"
    hotel_results=tavily_search(query)
    return{
        "hotel_results": hotel_results,
        "messages":[
            AIMessage(content=f"Hotel information fetched")
        ],
        "llm_calls": state.get("llm_calls", 0) + 1
    }


def itinerary_agent(state: TravelState):

    prompt = f"""
    Create a detailed, engaging and personalized travel itinerary.

    TRAVEL REQUEST:
    {state['user_query']}

    AVAILABLE FLIGHT INFORMATION:
    {state['flight_results']}

    AVAILABLE HOTEL INFORMATION:
    {state['hotel_results']}

    YOUR RESPONSIBILITIES:

    1. Understand the travel destination, duration and preferences.
    2. Organize the trip into a logical day-by-day schedule.
    3. Suggest interesting attractions, sightseeing locations
       and local experiences.
    4. Recommend activities for morning, afternoon and evening.
    5. Include local food experiences and cultural activities.
    6. Consider travel time between attractions.
    7. Suggest practical transportation options.
    8. Balance sightseeing with relaxation.
    9. Consider the available flight and hotel information.

    OUTPUT FORMAT:

    # Your Travel Itinerary

    ## Trip Overview
    - Destination
    - Duration
    - Travel style
    - Important travel considerations

    ## Day-by-Day Plan

    For each day include:
    - Morning activities
    - Afternoon activities
    - Evening activities
    - Places to visit
    - Food recommendations
    - Transportation suggestions

    ## Travel Tips
    - Best time to visit attractions
    - Local transportation
    - Important things to carry
    - Practical recommendations

    IMPORTANT:
    - Be engaging and informative.
    - Avoid generic recommendations.
    - Do not invent flight or hotel details.
    - Clearly identify unavailable information.
    - Do not assume dates, budget or duration if not provided.
    """

    response = llm.invoke([
        SystemMessage(
            content="You are an experienced international travel planner who creates practical, personalized and memorable travel experiences."
        ),
        HumanMessage(content=prompt)
    ])

    return {
        "itinerary": response.content,
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1
    }




def final_agent(state: TravelState):

    final_prompt = f"""
    You are a professional travel consultant.

    Prepare a beautiful, comprehensive and customer-ready
    travel planning report using the information below.

    ==============================
    CUSTOMER TRAVEL REQUEST
    ==============================

    {state['user_query']}

    ==============================
    FLIGHT INFORMATION
    ==============================

    {state['flight_results']}

    ==============================
    HOTEL INFORMATION
    ==============================

    {state['hotel_results']}

    ==============================
    PROPOSED ITINERARY
    ==============================

    {state['itinerary']}

    ==============================
    REPORT REQUIREMENTS
    ==============================

    1. Start with an attractive travel overview.
    2. Summarize the available flight options.
    3. Present hotel recommendations clearly.
    4. Include the complete day-by-day itinerary.
    5. Add useful travel tips and recommendations.
    6. Mention missing information where necessary.
    7. Highlight important booking considerations.

    FORMAT:

    # YOUR PERSONAL TRAVEL PLAN

    ## 1. Trip Overview

    ## 2. Flight Recommendations

    ## 3. Hotel Recommendations

    ## 4. Detailed Travel Itinerary

    ## 5. Travel Essentials and Tips

    ## 6. Important Considerations

    ## 7. Final Recommendations

    WRITING STYLE:

    - Professional but friendly.
    - Use clear headings and bullet points.
    - Use tables where comparisons are useful.
    - Avoid repetitive information.
    - Make recommendations practical and actionable.
    - Never fabricate prices, availability or booking details.
    - Distinguish verified information from suggestions.

    Make this report feel like a premium travel
    consultancy deliverable, not a generic AI response.
    """

    response = llm.invoke([
        SystemMessage(
            content="You are a senior travel consultant specializing in premium, personalized travel planning."
        ),
        HumanMessage(content=final_prompt)
    ])

    return {
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1
    }



graph=StateGraph(TravelState)

graph.add_node("flight_agent", flight_agent)
graph.add_node("hotel_agent", hotel_agent)
graph.add_node("itinerary_agent", itinerary_agent)
graph.add_node("final_agent", final_agent)

graph.add_edge(START, "flight_agent")
graph.add_edge("flight_agent", "hotel_agent")
graph.add_edge("hotel_agent", "itinerary_agent")
graph.add_edge("itinerary_agent", "final_agent")
graph.add_edge("final_agent", END)


# PostgreSQL Connection
_conn = psycopg.connect(
    DATABASE_URL,
    autocommit=True
)

# Initialize PostgreSQL Checkpointer
checkpointer = PostgresSaver(_conn)

# Create checkpoint tables and indexes
checkpointer.setup()

# Compile LangGraph
app = graph.compile(checkpointer=checkpointer)


if __name__ == "__main__":

    config = {
        "configurable": {
            "thread_id": "user_abhisake"
        }
    }

    user_input = input("Enter your travel query: ")

    result = app.invoke(
        {
            "messages": [
                HumanMessage(content=user_input)
            ],
            "user_query": user_input,
            "flight_results": "",
            "hotel_results": "",
            "itinerary": "",
            "llm_calls": 0
        },
        config=config
    )

    print("\n\nFinal Travel Plan:\n")

    for msg in result["messages"]:
        print(msg.content)
