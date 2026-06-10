import datetime
from backend.mock_data import fb_ad_accounts, google_campaigns, cps_flows, cps_offers, audit_logs



import os
from openai import OpenAI

# Initialize OpenAI client if API key is present
api_key = os.environ.get("OPENAI_API_KEY")
client = OpenAI(api_key=api_key) if api_key else None

# 3. Intent Parser & Query Handler with LLM support
def process_user_query(query: str, selected_campaigns: list = None, date_range: str = None, hourly_report: list = None):
    q_lower = query.lower()
    
    # Execution steps to return to client (visualization helper)
    steps = [
        {"name": "Intent Detection", "status": "COMPLETED", "detail": f"Analyzed query: '{query}'"},
        {"name": "Context Integration", "status": "COMPLETED", "detail": f"Received {len(selected_campaigns) if selected_campaigns else 0} campaigns context."}
    ]

    # If OpenAI API is not configured, warn the user
    if not client:
        return {
            "response": "⚠️ **OpenAI API Key Required**\n\nPlease set your `OPENAI_API_KEY` in the backend `.env` file to enable campaign analysis via GPT. Local rule fallbacks are disabled.",
            "steps": steps + [{"name": "OpenAI GPT-4o Analysis", "status": "FAILED", "detail": "OpenAI key not configured in .env"}],
            "recommendations": []
        }

    steps.append({"name": "OpenAI GPT-4o Analysis", "status": "IN_PROGRESS", "detail": "Sending prompt and metrics payload to LLM..."})
    try:
        # Build structured context for GPT
        system_prompt = (
            "You are Lookfinity SmartOps Agent, an advanced business analyst and marketing coordinator. "
            "The current year is 2026. Treat all dates and timelines provided in the campaign metrics and user requests "
            "as active, real-time current data. Do not output any warnings or rejections regarding training cutoffs or future dates. "
            "Analyze the user's campaign metrics, previous activities, hourly reports, and date ranges mathematically. Give clear, professional "
            "conclusions and recommend actions (e.g. Pause campaign, adjust budget, scale targeting). "
            "Format your response in neat markdown, using bullet points and tables where appropriate. "
            "Provide only direct model-based insights."
        )

        
        user_content = f"User Request: {query}\n\n"
        if selected_campaigns:
            user_content += f"Selected Campaigns Metrics:\n"
            for c in selected_campaigns:
                name = c.get("campaignName") or c.get("name") or c.get("adaccountName") or c.get("displayName") or "Campaign"
                id_val = c.get("id") or c.get("campaignId") or c.get("adaccountId") or "N/A"
                spend = c.get("spend", 0.0)
                clicks = c.get("clicks", 0)
                conversions = c.get("conversions", 0)
                roasVal = c.get("roas", 0.0)
                revenue = c.get("revenue", 0.0)
                impressions = c.get("impressions", 0)
                ctr = c.get("ctr", 0.0)
                cpc = c.get("cpc", 0.0)
                status = c.get("status", "UNKNOWN")
                
                user_content += (
                    f"- Name: {name}\n"
                    f"  ID: {id_val}\n"
                    f"  Status: {status}\n"
                    f"  Spend: ${spend}\n"
                    f"  Clicks: {clicks}\n"
                    f"  Impressions: {impressions}\n"
                    f"  Conversions: {conversions}\n"
                    f"  CTR: {ctr}%\n"
                    f"  CPC: ${cpc}\n"
                    f"  ROAS/ROI: {roasVal}\n"
                    f"  Revenue: ${revenue}\n"
                )
        if date_range:
            user_content += f"Selected Date Range: {date_range}\n"
            
        if hourly_report:
            user_content += f"\nCampaign Hourly Report (Hour-by-Hour Breakdown):\n"
            user_content += "| Hour | Spend | Clicks | Impressions | Conversions | CTR | CPC | ROI/ROAS | Revenue |\n"
            user_content += "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
            for h in hourly_report:
                hour = h.get("hour") or "N/A"
                spend = h.get("spend", 0.0)
                clicks = h.get("clicks", 0)
                impressions = h.get("impressions", 0)
                conversions = h.get("conversions", 0)
                ctr = h.get("ctr", 0.0)
                cpc = h.get("cpc", 0.0)
                roi = h.get("roi", 0.0)
                revenue = h.get("revenue", 0.0)
                user_content += f"| {hour} | ${spend:.2f} | {clicks} | {impressions} | {conversions} | {ctr:.2f}% | ${cpc:.2f} | {roi:.2f}% | ${revenue:.2f} |\n"

        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ]
        )
        response_text = completion.choices[0].message.content
        
        steps[-1]["status"] = "COMPLETED"
        steps[-1]["detail"] = "LLM analysis complete."
        
        return {
            "response": response_text,
            "steps": steps,
            "recommendations": []
        }
    except Exception as e:
        steps[-1]["status"] = "FAILED"
        steps[-1]["detail"] = f"OpenAI call failed: {str(e)}"
        return {
            "response": f"⚠️ **OpenAI GPT Analysis Failed**\n\nError details: `{str(e)}`",
            "steps": steps,
            "recommendations": []
        }



# 4. GraphQL Mutation Simulator (Executes approved mutations)
def execute_gql_mutation(action_name: str, params: dict):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
    detail_str = ""
    
    if action_name == "fb360UpsertAdaccountStatus":
        ad_id = params.get("adaccountId")
        status = params.get("status")
        for acc in fb_ad_accounts:
            if acc["adaccountId"] == ad_id:
                acc["accountStatus"] = status
                detail_str = f"GraphQL mutation `fb360UpsertAdaccountStatus` executed. Account '{acc['adaccountName']}' status set to {status}."
                break
                
    elif action_name == "cpsUpdateGoogleCampaignStatus":
        gc_id = params.get("id")
        status = params.get("deliveryStatus")
        for gc in google_campaigns:
            if gc["id"] == gc_id:
                gc["deliveryStatus"] = status
                detail_str = f"GraphQL mutation `cpsUpdateGoogleCampaignStatus` executed. Campaign '{gc['campaignName']}' deliveryStatus set to {status}."
                break
                
    elif action_name == "cpsUpdateFlowStatus":
        flow_id = params.get("id")
        status = params.get("deliveryStatus")
        for fl in cps_flows:
            if fl["id"] == flow_id:
                fl["deliveryStatus"] = status
                detail_str = f"GraphQL mutation `cpsUpdateFlowStatus` executed. Flow '{fl['name']}' deliveryStatus set to {status}."
                break
                
    elif action_name == "cpsDeactivateOffer":
        off_id = params.get("id")
        status = params.get("isDeactivated")
        for off in cps_offers:
            if off["id"] == off_id:
                off["isDeactivated"] = status
                detail_str = f"GraphQL mutation `cpsDeactivateOffer` executed. Offer '{off['name']}' isDeactivated set to {status}."
                break

    elif action_name == "fb360UpsertAdaccountRemark":
        ad_id = params.get("adaccountId")
        remark = params.get("remark")
        for acc in fb_ad_accounts:
            if acc["adaccountId"] == ad_id:
                acc["remark"] = remark
                detail_str = f"GraphQL mutation `fb360UpsertAdaccountRemark` executed. Account '{acc['adaccountName']}' remark set to '{remark}'."
                break

    if detail_str:
        # Write to audit log
        audit_logs.insert(0, {
            "timestamp": timestamp,
            "user": "swayamprabha",
            "action": action_name,
            "detail": detail_str,
            "risk": "HIGH" if "Status" in action_name or "Deactivate" in action_name else "MEDIUM"
        })
        return {"success": True, "message": detail_str}
        
    return {"success": False, "message": f"Mutation {action_name} failed or target not found."}
