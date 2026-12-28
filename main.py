import os
import secrets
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
FROM_EMAIL = os.environ.get("RESEND_FROM", "Emmanuel Sirono <onboarding@resend.dev>")
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:3000")


class TransferRequest(BaseModel):
    sender_name: str
    recipient_email: EmailStr
    amount: float
    memo: str = "Interac e-Transfer"
    recipient_name: str | None = None
    autodeposit: bool = False
    bank_name: str = "Tangerine Bank"
    account_last4: str = "5506"


def _header_and_banner() -> str:
    return """
      <div style="background:#0b0b0b;padding:16px 24px;">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
          <tr>
            <td align="left" valign="middle">
              <img src="https://i.ibb.co/qFmftHQw/logo-notiication.jpg"
                   alt="Interac" width="88" height="89"
                   style="display:block;border:0;outline:none;text-decoration:none;width:88px;height:89px;" />
            </td>
            <td align="right" valign="middle"
                style="font-family:Arial,Helvetica,sans-serif;font-size:13px;color:#e5e5e5;line-height:1.4;">
              <a href="{{browser_url}}" style="color:#e5e5e5;text-decoration:underline;">View in browser</a>
              &nbsp;|&nbsp;
              <a href="{{fr_url}}" style="color:#e5e5e5;text-decoration:underline;">FR</a>
            </td>
          </tr>
        </table>
      </div>
      <div style="background:#fff3cd;color:#5c4400;padding:8px 24px;font-size:12px;font-weight:700;text-align:center;border-bottom:1px solid #e6d08a;">
        &nbsp;
      </div>
    """

def _details_card(date_str: str, ref_code: str, sender_name: str, amount: float, memo: str) -> str:
    return f"""
      <div style="background:#ffffff;border-radius:6px;padding:20px;box-shadow:0 2px 6px rgba(0,0,0,0.08);margin-top:18px;">
        <div style="font-size:15px;font-weight:700;color:#111827;margin-bottom:12px;">Transfer Details</div>
        <table width="100%" cellpadding="4" cellspacing="0" style="font-size:14px;color:#111827;">
          <tr>
            <td><strong>Date:</strong><br/>{date_str}</td>
            <td><strong>Reference Number:</strong><br/>{ref_code}</td>
          </tr>
          <tr>
            <td style="padding-top:10px;"><strong>Sent From:</strong><br/>{sender_name}</td>
            <td style="padding-top:10px;"><strong>Amount:</strong><br/>${amount:.2f} (CAD)</td>
          </tr>
        </table>
        <div style="margin-top:12px;font-size:12px;color:#4b5563;">Memo: {memo}</div>
      </div>
    """


def _footer_block(sender_name: str, include_autodeposit_tip: bool) -> str:
    tip_html = ""
    if include_autodeposit_tip:
        tip_html = """
          <div style="margin-top:22px;background:#f3f4f6;border-radius:8px;overflow:hidden;border:1px solid #e5e7eb;">
            <div style="padding:16px 18px;">
              <div style="font-size:15px;font-weight:700;color:#111827;margin-bottom:4px;">Enable Autodeposit</div>
              <div style="font-size:13px;color:#4b5563;line-height:1.45;">
                Enable the Autodeposit feature in your online banking for enhanced security and fewer steps to complete your transfer.
              </div>
              <div style="margin-top:8px;font-size:13px;color:#2563eb;text-decoration:underline;">Learn More (Simulation)</div>
            </div>
          </div>
        """

    return f"""
      <div style="background:#ffffff;padding:24px 32px 28px 32px;color:#4b5563;font-size:12px;line-height:1.5;">
        <div style="text-align:center;margin-bottom:14px;">
          <span style="color:#2563eb;text-decoration:underline;">FAQ</span>
          &nbsp;|&nbsp;
          <span>This is a secure transaction.</span>
        </div>
        <div style="text-align:center;font-style:italic;margin-bottom:14px;">
          For your security, please do not forward this email as it contains confidential information meant only for you.
          Interac will never request access to this email notification from you.
        </div>
        <div style="text-align:center;margin-bottom:18px;">
          Click here to <span style="color:#2563eb;text-decoration:underline;">manage notification preferences</span> from this contact.
          You will still be able to receive Interac e-Transfer transactions and notifications.
        </div>
        {tip_html}
        <hr style="border:none;border-top:1px solid #e5e7eb;margin:20px 0;" />
        <table width="100%" cellpadding="0" cellspacing="0" border="0" style="font-size:11px;color:#4b5563;">
          <tr>
            <td valign="top" width="90">
              <span style="display:inline-block;background:#f4b400;color:#0b0b0b;font-weight:800;padding:8px 10px;border-radius:4px;font-size:13px;">
                Interac
              </span>
            </td>
            <td valign="top" align="right">
              2000 - 2026 Interac Corp. (Simulation Layout)<br/>
              All rights reserved. <span style="color:#2563eb;text-decoration:underline;">Terms of Use</span><br/>
              P.O. Box 45, Toronto, Ontario M5J 2J1
            </td>
          </tr>
        </table>
        <div style="margin-top:14px;font-size:11px;color:#6b7280;">
          Email or text messages carry the notice while the financial institutions securely transfer the money.<br/>
          This simulation notice was sent on behalf of <strong>{sender_name}</strong>.
        </div>
      </div>
    """


@app.get("/")
def health_check():
    return {"status": "ok", "message": "Banking Simulation Email Server is running!"}


@app.post("/api/simulate-transfer")
async def simulate_transfer(data: TransferRequest):
    if not resend.api_key:
        raise HTTPException(status_code=500, detail="RESEND_API_KEY is not configured.")

    now_utc = datetime.now(timezone.utc)
    date_str = now_utc.strftime("%b %d, %Y")
    expiry_date = (now_utc + timedelta(days=14)).strftime("%b %d, %Y")
    greeting_name = (data.recipient_name or data.recipient_email.split("@")[0]).strip()
    claim_url = f"{FRONTEND_URL.rstrip('/')}/dashboard/e-transfer/confirm"
    ref_code = f"SIM{secrets.token_hex(3).upper()}"

    if data.autodeposit:
        subject = (
            f"Interac e-Transfer: You've received ${data.amount:.2f} "
            f"from {data.sender_name} and it has been automatically deposited."
        )
        html_body = f"""
        <div style="background:#ececec;padding:24px;font-family:Arial,Helvetica,sans-serif;">
          <div style="max-width:600px;margin:0 auto;background:#e6e6e6;border:1px solid #d4d4d4;">
            {_header_and_banner()}
            <div style="padding:28px 36px 26px 36px;color:#111827;">
              <div style="font-size:18px;font-weight:700;margin-bottom:6px;">Hi {greeting_name},</div>
              <div style="font-size:34px;font-weight:800;line-height:1.15;margin-bottom:10px;">Funds Deposited!</div>
              <div style="font-size:34px;font-weight:800;color:#111827;margin-bottom:8px;">${data.amount:.2f}</div>
              <div style="font-size:14px;color:#374151;margin-bottom:20px;">
                Your funds have been automatically deposited into your account at <strong>{data.bank_name}</strong>.
              </div>
              <div style="background:#ffffff;border-radius:6px;padding:16px 18px;border:1px solid #d1d5db;">
                <div style="font-weight:700;color:#111827;">{data.bank_name}</div>
                <div style="font-size:13px;color:#4b5563;">Account ending in {data.account_last4}</div>
              </div>
              {_details_card(date_str, ref_code, data.sender_name, data.amount, data.memo)}
            </div>
            {_footer_block(data.sender_name, include_autodeposit_tip=False)}
          </div>
        </div>
        """
    else:
        subject = f"Interac e-Transfer: {data.sender_name} sent you ${data.amount:.2f}. Claim your deposit!"
        html_body = f"""
        <div style="background:#ececec;padding:24px;font-family:Arial,Helvetica,sans-serif;">
          <div style="max-width:600px;margin:0 auto;background:#e6e6e6;border:1px solid #d4d4d4;">
            {_header_and_banner()}
            <div style="padding:28px 36px 18px 36px;color:#111827;">
              <div style="font-size:18px;font-weight:700;margin-bottom:6px;">Hi {greeting_name},</div>
              <div style="font-size:32px;font-weight:800;line-height:1.15;margin-bottom:10px;">Your funds await!</div>
              <div style="font-size:34px;font-weight:800;color:#111827;margin-bottom:6px;">${data.amount:.2f}</div>
            </div>
            <div style="padding:0 36px 26px 36px;">
              <div style="background:#ffffff;border-radius:6px;padding:24px;box-shadow:0 2px 6px rgba(0,0,0,0.08);">
                <div style="font-size:15px;font-weight:700;color:#111827;margin-bottom:16px;">
                  Select your financial institution to deposit funds.
                </div>
                <a href="{claim_url}" style="display:block;text-decoration:none;border:1px solid #d1d5db;border-radius:6px;padding:14px 16px;color:#111827;font-weight:700;font-size:16px;margin-bottom:14px;">
                  <span style="display:inline-block;width:22px;height:22px;line-height:22px;text-align:center;border-radius:50%;background:#007A33;color:#fff;font-size:12px;margin-right:10px;">TD</span> TD EasyWeb (Simulation) &nbsp;&rsaquo;
                </a>
                <div style="text-align:center;font-size:12px;color:#6b7280;margin:10px 0;">OR</div>
                <a href="{claim_url}" style="display:block;text-decoration:none;background:#f4b400;border-radius:6px;padding:15px 18px;color:#111827;font-weight:700;font-size:16px;">
                  Select a different Institution &nbsp;&rsaquo;
                </a>
                <div style="text-align:center;font-size:13px;font-style:italic;color:#4b5563;margin-top:18px;">
                  Expiry: {expiry_date}
                </div>
              </div>
              {_details_card(date_str, ref_code, data.sender_name, data.amount, data.memo)}
            </div>
            {_footer_block(data.sender_name, include_autodeposit_tip=True)}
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
        return {"success": True, "email_id": email_id, "autodeposit": data.autodeposit}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
