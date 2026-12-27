import os
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
import resend

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

resend.api_key = os.environ.get("RESEND_API_KEY", "")
FROM_EMAIL = os.environ.get("RESEND_FROM", "Banking Simulation <onboarding@resend.dev>")
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:3000")


class TransferRequest(BaseModel):
    sender_name: str
    recipient_email: EmailStr
    amount: float
    memo: str = "Practice Interac e-Transfer"
    recipient_name: str | None = None


@app.get("/")
def health_check():
    return {"status": "ok", "message": "Banking Simulation Email Server is running!"}


@app.post("/api/simulate-transfer")
async def simulate_transfer(data: TransferRequest):
    if not resend.api_key:
        raise HTTPException(status_code=500, detail="RESEND_API_KEY is not configured.")

    expiry_date = (datetime.now(timezone.utc) + timedelta(days=14)).strftime("%b %d, %Y")
    greeting_name = (data.recipient_name or data.recipient_email.split("@")[0]).strip()
    claim_url = f"{FRONTEND_URL.rstrip('/')}/dashboard/e-transfer/confirm"

    subject = f"Interac e-Transfer [SIMULATION]: {data.sender_name} sent you ${data.amount:.2f}. Claim your deposit!"

    html_body = f"""
    <div style="background:#ececec;padding:24px;font-family:Arial,Helvetica,sans-serif;">
      <div style="max-width:600px;margin:0 auto;background:#e6e6e6;border:1px solid #d4d4d4;">
        <!-- Top dark bar -->
        <div style="background:#0b0b0b;padding:16px 24px;color:#ffffff;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr>
              <td align="left" valign="middle">
                <span style="display:inline-block;background:#f4b400;color:#0b0b0b;font-weight:800;padding:8px 12px;border-radius:4px;font-size:16px;">
                  Interac
                </span>
              </td>
              <td align="right" valign="middle" style="font-size:13px;color:#e5e5e5;">
                SIMULATION &nbsp;|&nbsp; FR
              </td>
            </tr>
          </table>
        </div>

        <!-- Simulation banner -->
        <div style="background:#fff3cd;color:#5c4400;padding:8px 24px;font-size:12px;font-weight:700;text-align:center;border-bottom:1px solid #e6d08a;">
          TRAINING SIMULATION ONLY — NO REAL FUNDS OR INTERAC DEPOSIT
        </div>

        <!-- Hero section -->
        <div style="padding:28px 36px 18px 36px;color:#111827;">
          <div style="font-size:18px;font-weight:700;margin-bottom:6px;">Hi {greeting_name},</div>
          <div style="font-size:32px;font-weight:800;line-height:1.15;margin-bottom:10px;">Your funds await!</div>
          <div style="font-size:34px;font-weight:800;color:#111827;margin-bottom:6px;">${data.amount:.2f}</div>
          <div style="font-size:13px;color:#374151;">
            From: <strong>{data.sender_name}</strong> &middot; Memo: {data.memo}
          </div>
        </div>

        <!-- Action card -->
        <div style="padding:0 36px 32px 36px;">
          <div style="background:#ffffff;border-radius:6px;padding:24px;box-shadow:0 2px 6px rgba(0,0,0,0.08);">
            <div style="font-size:15px;font-weight:700;color:#111827;margin-bottom:16px;">
              Select your simulation institution to deposit funds.
            </div>

            <a href="{claim_url}" style="display:block;text-decoration:none;border:1px solid #d1d5db;border-radius:6px;padding:14px 16px;color:#111827;font-weight:700;font-size:16px;margin-bottom:14px;">
              <span style="display:inline-block;width:22px;height:22px;line-height:22px;text-align:center;border-radius:50%;background:#007A33;color:#fff;font-size:12px;margin-right:10px;">TD</span>
              TD EasyWeb (Simulation) &nbsp;&rsaquo;
            </a>

            <div style="text-align:center;font-size:12px;color:#6b7280;margin:10px 0;">OR</div>

            <a href="{claim_url}" style="display:block;text-decoration:none;background:#f4b400;border-radius:6px;padding:15px 18px;color:#111827;font-weight:700;font-size:16px;">
              Select a different Institution &nbsp;&rsaquo;
            </a>

            <div style="text-align:center;font-size:13px;font-style:italic;color:#4b5563;margin-top:18px;">
              Expiry: {expiry_date}
            </div>
          </div>
        </div>
      </div>
    </div>
    """

    try:
        response = resend.Emails.send({
            "from": FROM_EMAIL,
            "to": [data.recipient_email],
            "subject": subject,
            "html": html_body,
        })
        email_id = response.get("id") if isinstance(response, dict) else getattr(response, "id", None)
        return {"success": True, "email_id": email_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
