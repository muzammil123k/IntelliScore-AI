from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware

import pandas as pd

import numpy as np

from typing import Dict, Any



app = FastAPI(title="IntelliScore BI Engine")



# --- 1. CORS Middleware ---

app.add_middleware(

    CORSMiddleware,

    allow_origins=["*"],  # Allows all origins for development

    allow_methods=["*"],

    allow_headers=["*"],

)



# --- 2. Health Check ---

@app.get("/health")

def health():

    """Simple endpoint to check if the API is running."""

    return {"status": "active"}



# --- 3. Mock Data Source (for BI Summary) ---

# In a real application, this data would come from a database (SQL/NoSQL)

SUMMARY_DATA = {

    "total_referrals": 1450,

    "total_revenue": 5200000,

    "avg_deal_value": 35860,

    "conversion_rate": 0.28,

    "status_breakdown": {"Won": 450, "Lost": 200, "Negotiating": 500, "New": 300},

    "region_revenue": {"North": 1200000, "South": 950000, "East": 1500000, "West": 850000, "Central": 700000},

    "monthly_trend": {

        "labels": ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],

        "values": [450000, 520000, 480000, 610000, 590000, 720000]

    },

    "heatmap_data": [

        {"region": "North", "product": "Loans", "value": 85},

        {"region": "North", "product": "Cards", "value": 40},

        {"region": "South", "product": "Loans", "value": 30},

        {"region": "South", "product": "Cards", "value": 90}

    ]

}





# --- 4. Summary Endpoint (for Dashboard Graphs) ---

@app.get("/api/v1/summary")

def get_summary():

    """Returns the full rich data payload for frontend graphs."""

    return SUMMARY_DATA





# --- 5. Enhanced AI Query Endpoint (Conversational BI) ---

@app.post("/api/v1/query")

def query_ai(request: Dict[str, Any]):

    """

    Handles natural language queries using keyword matching against the summary data.

    """

    q = request.get("query", "").lower()

    

    # Default response for unmatched queries

    response = {

        "answer": "I'm sorry, I couldn't find a direct answer for that question. Try asking about *revenue, **regions, **referrals, or **status* breakdown.", 

        "type": "text"

    }

    

    # --- Keyword Matching Logic ---

    

    # 1. Revenue Questions (Total, Average)

    if "revenue" in q or "sales" in q or "money" in q:

        total_rev = SUMMARY_DATA["total_revenue"]

        avg_deal = SUMMARY_DATA["avg_deal_value"]

        formatted_rev = f"${total_rev:,.0f}"

        formatted_avg = f"${avg_deal:,.0f}"

        

        if "average" in q or "avg" in q:

             response["answer"] = f"The *average deal value* is *{formatted_avg}*."

        else:

            response["answer"] = f"The *total revenue* for this period is *{formatted_rev}*."

        

    # 2. Region/Geography Questions

    elif "region" in q or "geographic" in q or "area" in q or "location" in q:

        region_rev = SUMMARY_DATA["region_revenue"]

        

        # Find the max revenue region

        best_region = max(region_rev, key=region_rev.get)

        best_rev = region_rev[best_region]

        formatted_rev = f"${best_rev:,.0f}"

        

        response["answer"] = f"The *highest performing region* is currently *{best_region}* with a revenue of {formatted_rev}."

        

    # 3. Conversion/Performance Questions

    elif "conversion" in q or "rate" in q or "success" in q:

        rate = SUMMARY_DATA["conversion_rate"] * 100

        response["answer"] = f"The current *conversion rate* is *{rate:.1f}%*."

        

    # 4. Status/Breakdown Questions

    elif "status" in q or "breakdown" in q or "won" in q or "lost" in q:

        status = SUMMARY_DATA["status_breakdown"]

        won = status.get("Won", 0)

        lost = status.get("Lost", 0)

        

        response["answer"] = (

            f"The current deal status breakdown shows *{won} deals Won* and *{lost} deals Lost*. "

            f"There are {status.get('Negotiating', 0)} in Negotiation."

        )



    # 5. Referrals/Volume Questions

    elif "referrals" in q or "volume" in q or "count" in q:

        response["answer"] = f"The total volume of *referrals* for this period is *{SUMMARY_DATA['total_referrals']:,}*."

        

    return response



# To run this file: uvicorn main:app --reload