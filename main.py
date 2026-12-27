// @ts-nocheck
"use client";
import { useEffect, useMemo, useState } from "react";
import { TDHeader } from "../../../../components/TDHeader";
import { ArrowLeft, CheckCircle } from "lucide-react";

const EMAIL_API_URL = process.env.NEXT_PUBLIC_API_URL
  ? `${process.env.NEXT_PUBLIC_API_URL.replace(/\/$/, "")}/api/simulate-transfer`
  : "https://tdebaking.onrender.com/api/simulate-transfer";

export default function ReviewPage() {
  const [recipient, setRecipient] = useState(null);
  const [transfer, setTransfer] = useState(null);

  const [recipientEmailInput, setRecipientEmailInput] = useState("");
  const [hasAutodeposit, setHasAutodeposit] = useState(false);
  const [bankName, setBankName] = useState("Tangerine Bank (Simulation)");
  const [accountLast4, setAccountLast4] = useState("5506");
  const [securityQuestion, setSecurityQuestion] = useState("");
  const [securityAnswer, setSecurityAnswer] = useState("");
  const [error, setError] = useState(null);
  const [isSending, setIsSending] = useState(false);

  useEffect(() => {
    try {
      const recipientData = sessionStorage.getItem("recipient");
      const transferData = sessionStorage.getItem("transfer");

      if (!recipientData) {
        window.location.href = "/dashboard/e-transfer/recipient";
        return;
      }
      if (!transferData) {
        window.location.href = "/dashboard/e-transfer/amount";
        return;
      }

      const parsedRecipient = JSON.parse(recipientData);
      setRecipient(parsedRecipient);
      setTransfer(JSON.parse(transferData));

      const contactVal = String(
        parsedRecipient?.contact || parsedRecipient?.email || ""
      ).trim();
      if (contactVal.includes("@")) {
        setRecipientEmailInput(contactVal);
      }

      const auto = sessionStorage.getItem("autodeposit");
      if (auto === "true") setHasAutodeposit(true);

      const q = sessionStorage.getItem("securityQuestion");
      const a = sessionStorage.getItem("securityAnswer");
      if (q) setSecurityQuestion(q);
      if (a) setSecurityAnswer(a);
    } catch (e) {
      console.error(e);
    }
  }, []);

  const hasEmailInContact = useMemo(() => {
    return String(recipient?.contact || recipient?.email || "").includes("@");
  }, [recipient]);

  const canConfirm = useMemo(() => {
    if (hasAutodeposit) return true;
    return (
      securityQuestion.trim().length > 3 && securityAnswer.trim().length > 0
    );
  }, [hasAutodeposit, securityQuestion, securityAnswer]);

  const handleConfirm = async () => {
    if (isSending) return;

    if (!canConfirm) {
      setError("Please enter a security question and answer (or enable Autodeposit).");
      return;
    }

    const rawContact = String(
      recipient?.contact || recipient?.email || ""
    ).trim();
    const recipientEmail = rawContact.includes("@")
      ? rawContact
      : recipientEmailInput.trim();

    if (!recipientEmail || !recipientEmail.includes("@")) {
      setError(
        "Enter a valid recipient email address below to send the simulation email."
      );
      return;
    }

    setIsSending(true);
    setError(null);

    try {
      const res = await fetch(EMAIL_API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sender_name: transfer?.sender_name || "Banking Simulation User",
          recipient_email: recipientEmail,
          recipient_name: recipient?.name || undefined,
          amount: Number(transfer?.amount || 0),
          memo: transfer?.message || "Practice Interac e-Transfer",
          autodeposit: hasAutodeposit,
          bank_name: bankName.trim() || "Tangerine Bank (Simulation)",
          account_last4: (accountLast4.trim() || "5506").slice(-4),
        }),
      });

      if (!res.ok) {
        const errText = await res.text();
        throw new Error(errText || `Email server error (${res.status})`);
      }

      const result = await res.json();
      sessionStorage.setItem("autodeposit", String(hasAutodeposit));
      sessionStorage.setItem("securityQuestion", securityQuestion.trim());
      sessionStorage.setItem("securityAnswer", securityAnswer);
      if (result?.email_id) {
        sessionStorage.setItem("lastEmailId", result.email_id);
      }

      window.location.href = "/dashboard/e-transfer/confirm";
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to send transfer email. Please try again."
      );
      setIsSending(false);
    }
  };

  const recipientDisplay = recipient?.name
    ? `${recipient.name} (${recipient.contact})`
    : recipient?.contact;

  const messageDisplay = transfer?.message ? transfer.message : null;

  return (
    <div className="min-h-screen bg-[#F5F5F5]">
      <TDHeader />

      <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8">
        <button
          onClick={() =>
            (window.location.href = "/dashboard/e-transfer/amount")
          }
          disabled={isSending}
          className="flex items-center gap-2 text-[#007A33] hover:text-[#006028] mb-6 text-lg font-medium disabled:opacity-50"
        >
          <ArrowLeft size={24} />
          Back
        </button>

        <div className="mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">Review</h1>
          <p className="text-xl text-gray-600">Confirm the details below.</p>
        </div>

        {error ? (
          <div className="mb-6 bg-red-50 border border-red-200 text-red-800 rounded-lg p-3">
            {error}
          </div>
        ) : null}

        <div className="bg-white rounded-xl shadow-md p-6 mb-6">
          <h2 className="text-2xl font-bold text-gray-900 mb-4">
            Transfer details
          </h2>
          <div className="space-y-3 text-lg">
            <div className="flex justify-between py-2 border-b border-gray-200">
              <span className="text-gray-600">To</span>
              <span className="font-semibold text-gray-900">
                {recipientDisplay || ""}
              </span>
            </div>
            <div className="flex justify-between py-2 border-b border-gray-200">
              <span className="text-gray-600">Amount</span>
              <span className="font-semibold text-[#007A33] text-2xl">
                ${transfer?.amount || "0.00"}
              </span>
            </div>
            {messageDisplay ? (
              <div className="flex justify-between py-2">
                <span className="text-gray-600">Message</span>
                <span className="font-semibold text-gray-900">
                  {messageDisplay}
                </span>
              </div>
            ) : null}
          </div>
        </div>

        {!hasEmailInContact ? (
          <div className="bg-white rounded-xl shadow-md p-6 mb-6">
            <h2 className="text-2xl font-bold text-gray-900 mb-2">
              Recipient Email
            </h2>
            <p className="text-gray-600 mb-4">
              The selected contact has no email address. Enter where to send the
              simulation email.
            </p>
            <input
              type="email"
              value={recipientEmailInput}
              onChange={(e) => {
                setRecipientEmailInput(e.target.value);
                setError(null);
              }}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#007A33] focus:border-transparent"
              placeholder="name@example.com"
            />
          </div>
        ) : null}

        <div className="bg-white rounded-xl shadow-md p-6 mb-8">
          <h2 className="text-2xl font-bold text-gray-900 mb-4">
            Security question
          </h2>

          <label className="flex items-start gap-3 bg-[#E8F5E9] border border-[#007A33]/30 rounded-lg p-4 mb-5 cursor-pointer">
            <input
              type="checkbox"
              checked={hasAutodeposit}
              onChange={(e) => {
                setHasAutodeposit(e.target.checked);
                setError(null);
              }}
              className="mt-1 w-5 h-5 accent-[#007A33]"
            />
            <div>
              <span className="font-bold text-[#0B3D1E] block">
                Recipient has Autodeposit (Direct Deposit) enabled
              </span>
              <span className="text-sm text-[#0B3D1E]/80">
                No security question required. Sends the &ldquo;Funds
                Deposited!&rdquo; email simulation.
              </span>
            </div>
          </label>

          {hasAutodeposit ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Simulation Bank Name
                </label>
                <input
                  type="text"
                  value={bankName}
                  onChange={(e) => setBankName(e.target.value)}
                  className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#007A33] focus:border-transparent"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Account Ending In (4 digits)
                </label>
                <input
                  type="text"
                  maxLength={4}
                  value={accountLast4}
                  onChange={(e) => setAccountLast4(e.target.value)}
                  className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#007A33] focus:border-transparent"
                />
              </div>
            </div>
          ) : (
            <>
              <p className="text-gray-600 mb-4">Enter a question and answer.</p>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Question
                  </label>
                  <input
                    type="text"
                    value={securityQuestion}
                    onChange={(e) => {
                      setSecurityQuestion(e.target.value);
                      setError(null);
                    }}
                    className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#007A33] focus:border-transparent"
                    placeholder="e.g., What is our dog's name?"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Answer
                  </label>
                  <input
                    type="password"
                    value={securityAnswer}
                    onChange={(e) => {
                      setSecurityAnswer(e.target.value);
                      setError(null);
                    }}
                    className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#007A33] focus:border-transparent"
                    placeholder="Answer"
                  />
                </div>
              </div>
            </>
          )}
        </div>

        <div className="flex gap-4">
          <button
            onClick={() =>
              (window.location.href = "/dashboard/e-transfer/amount")
            }
            disabled={isSending}
            className="flex-1 bg-gray-200 text-gray-800 py-4 px-6 rounded-lg text-xl font-bold hover:bg-gray-300 transition-colors disabled:opacity-50"
          >
            Back
          </button>
          <button
            onClick={handleConfirm}
            disabled={isSending}
            className="flex-1 bg-[#007A33] text-white py-4 px-6 rounded-lg text-xl font-bold hover:bg-[#006028] transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <CheckCircle size={24} />
            {isSending ? "Sending..." : "Confirm"}
          </button>
        </div>
      </div>
    </div>
  );
}
