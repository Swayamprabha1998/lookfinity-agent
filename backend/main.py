import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel
from typing import Dict, Any

from backend.mock_data import fb_ad_accounts, google_campaigns, cps_flows, cps_offers, audit_logs
from backend.agent import process_user_query, execute_gql_mutation

app = FastAPI(title="Lookfinity AI Agent Platform")

# Enable CORS for local testing/standalone interfaces
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from typing import Dict, Any, List, Optional

class ChatRequest(BaseModel):
    message: str
    selected_campaigns: Optional[List[Dict[str, Any]]] = None
    date_range: Optional[str] = None
    hourly_report: Optional[List[Dict[str, Any]]] = None

class ApproveRequest(BaseModel):
    action_name: str
    params: Dict[str, Any]

@app.get("/api/campaigns")
def get_campaigns():
    return {
        "fb_ad_accounts": fb_ad_accounts,
        "google_campaigns": google_campaigns,
        "cps_flows": cps_flows,
        "cps_offers": cps_offers
    }

@app.post("/api/chat")
def chat(request: ChatRequest):
    try:
        result = process_user_query(
            query=request.message,
            selected_campaigns=request.selected_campaigns,
            date_range=request.date_range,
            hourly_report=request.hourly_report
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/actions/approve")
def approve_action(request: ApproveRequest):
    try:
        result = execute_gql_mutation(request.action_name, request.params)
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["message"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/logs")
def get_logs():
    return audit_logs


