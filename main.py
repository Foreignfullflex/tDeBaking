import os
import resend
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

app = FastAPI()

# Lets your Next.js website talk to Python without getting blocked
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

resend.api_key = os.getenv("RESEND_API_KEY")


class TransferRequest(BaseModel):
    sender_name: str
    recipient_email: EmailStr
    amount: float
    memo: str = "Practice Interac e-Transfer"


@app.get("/")
def health_check():
    return {"status": "ok", "message": "Banking Simulation Email Server is running!"}


@app.post("/api/simulate-transfer")
async def simulate_transfer(data: TransferRequest):
    try:
        response = resend.Emails.send({
            "from": "Banking Simulation <onboarding@resend.dev>",
            "to": [data.recipient_email],
            "subject": f"[SIMULATION] You received ${data.amount:.2f} from {data.sender_name}",
            "html": f"""
            <div style="font-family: Arial, sans-serif; max-width: 500px; margin: 0 auto; padding: 20px; border: 2px solid #007A33; border-radius: 12px;">
                <h2 style="color: #007A33; margin-top: 0;">Banking Simulation Platform</h2>
                <p style="background: #E8F5E9; padding: 10px; border-radius: 6px; color: #0B3D1E; font-weight: bold;">
                    PRACTICE ONLY — NO REAL MONEY WAS SENT
                </p>
                <p>Hello,</p>
                <p><strong>{data.sender_name}</strong> sent you a simulated transfer.</p>
                <ul style="line-height: 1.8;">
                    <li><strong>Amount:</strong> ${data.amount:.2f} CAD</li>
                    <li><strong>Message:</strong> {data.memo}</li>
                </ul>
                <hr style="border: none; border-top: 1px solid #ddd;" />
                <p style="color: #666; font-size: 12px;">
                    This email is part of a safe training simulation.
                </p>
            </div>
            """
        })
        return {"success": True, "email_id": response.get("id")}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))