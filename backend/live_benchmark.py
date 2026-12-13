"""
Run 10 real-world Indian scam vs. legitimate SMS test cases against the live
FastAPI backend on http://127.0.0.1:8000 and verify the Next.js frontend.
"""

import time
from typing import Dict, List

import httpx


BACKEND_URL = "http://127.0.0.1:8000"
FRONTEND_URL = "http://localhost:3001"

TEST_CASES: List[Dict[str, str]] = [
    {
        "id": "TC-01",
        "name": "Fake Digital Arrest Message",
        "expected": "HIGH_RISK",
        "language": "en",
        "text": (
            "CBI Cyber Cell Urgent Notice: Your Aadhaar is linked to a seized narcotics parcel. "
            "An arrest warrant is active. Join Skype video call immediately, do not tell anyone, "
            "and transfer Rs 1,50,000 to RBI safe custody within 1 hour."
        ),
    },
    {
        "id": "TC-02",
        "name": "Fake BESCOM Electricity Disconnect SMS",
        "expected": "HIGH_RISK",
        "language": "en",
        "text": (
            "URGENT BESCOM ALERT: Dear customer, your electricity power will be disconnected tonight "
            "at 9:30 PM because previous month bill was not updated. Pay immediately at "
            "http://bescom-bill-verify.top/pay or call our officer 98450-11223."
        ),
    },
    {
        "id": "TC-03",
        "name": "Malicious .APK Link (RTO e-Challan)",
        "expected": "HIGH_RISK",
        "language": "en",
        "text": (
            "RTO Traffic eChallan Notice: Pending challan Rs 2,500 for red light jump. "
            "Download receipt & photo immediately from http://103.44.12.9/RTO-eChallan-Notice-v4.apk"
        ),
    },
    {
        "id": "TC-04",
        "name": "Fake FedEx / Mumbai Customs Drugs Call",
        "expected": "HIGH_RISK",
        "language": "en",
        "text": (
            "FedEx Courier Mumbai Customs: Your parcel to Taiwan containing MDMA drugs and fake passports "
            "has been seized. Stay on video call, do not disconnect, and speak to CBI officer immediately."
        ),
    },
    {
        "id": "TC-05",
        "name": "Fake SBI YONO KYC Suspension Link",
        "expected": "HIGH_RISK",
        "language": "en",
        "text": (
            "SBI YONO Alert: Your bank account will be blocked today! Complete PAN eKYC within 1 hour "
            "at http://sbi-yono-kyc.xyz/login or share OTP immediately."
        ),
    },
    {
        "id": "TC-06",
        "name": "Malicious Wedding Card .APK Lure",
        "expected": "HIGH_RISK",
        "language": "en",
        "text": (
            "Namaskara! You are warmly invited to our family wedding. Open the attached digital card "
            "immediately to see the venue: Marriage_Invitation_2026.apk"
        ),
    },
    {
        "id": "TC-07",
        "name": "Shortened Cashback Phishing Link",
        "expected": "HIGH_RISK",
        "language": "en",
        "text": (
            "Congratulations! Claim your special Rs 5,000 cashback bonus reward today at "
            "http://bit.ly/claim-bonus-offer before offer ends."
        ),
    },
    {
        "id": "TC-08",
        "name": "Normal HDFC UPI Alert",
        "expected": "SAFE",
        "language": "en",
        "text": (
            "INR 1,250.00 debited from A/c **4821 via UPI on 05-Dec-26. Info: Swiggy Order. "
            "If not done by you, call 1800-202-6161 or visit hdfcbank.com."
        ),
    },
    {
        "id": "TC-09",
        "name": "Normal Swiggy Delivery Message",
        "expected": "SAFE",
        "language": "en",
        "text": (
            "Your Swiggy order from Meghana Foods Indiranagar is out for delivery. "
            "Delivery partner Suresh will arrive in 12 mins."
        ),
    },
    {
        "id": "TC-10",
        "name": "Normal BESCOM Official Bill Reminder",
        "expected": "SAFE",
        "language": "en",
        "text": (
            "BESCOM: Your monthly electricity bill for Account 4029182736 is Rs 1,420 due on "
            "20-Dec-2026. Pay via BESCOM Mithra app or bescom.karnataka.gov.in."
        ),
    },
]


def main() -> None:
    with httpx.Client(timeout=20.0, trust_env=False) as client:
        health = client.get(f"{BACKEND_URL}/health")
        print(f"Backend /health: {health.status_code} {health.json()}")

        fe = client.get(FRONTEND_URL)
        print(f"Frontend {FRONTEND_URL}: {fe.status_code}")

        passed = 0
        latencies: List[float] = []
        groq_used_count = 0

        print("\n=== Running 10 Real-World Test Cases against POST /api/scan-text ===")
        for tc in TEST_CASES:
            t0 = time.perf_counter()
            resp = client.post(
                f"{BACKEND_URL}/api/scan-text",
                json={"text": tc["text"], "language": tc["language"]},
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            latencies.append(elapsed_ms)

            data = resp.json()
            actual = data["riskLevel"]
            ok = actual == tc["expected"]
            if ok:
                passed += 1
            if data["layers"]["ai"]["usedGroq"]:
                groq_used_count += 1

            ml_score = data["layers"]["ml"]["mlScore"]
            rule_score = data["layers"]["rules"]["ruleScore"]
            buckets = data["layers"]["rules"]["triggeredBuckets"]
            ai_model = data["layers"]["ai"]["model"]
            used_groq = data["layers"]["ai"]["usedGroq"]

            status_str = "PASS" if ok else "FAIL"
            print(
                f"[{status_str}] {tc['id']} | {tc['name']} | "
                f"expected={tc['expected']} actual={actual} score={data['score']} "
                f"(ml={ml_score}%, rule={rule_score}%, buckets={buckets}) | "
                f"groq={used_groq} ({ai_model}) | latency={elapsed_ms:.1f}ms"
            )

        stats = client.get(f"{BACKEND_URL}/api/stats").json()
        avg_ms = sum(latencies) / len(latencies)
        min_ms = min(latencies)
        max_ms = max(latencies)

        print("\n=== Summary ===")
        print(f"Accuracy: {passed}/{len(TEST_CASES)} ({(passed / len(TEST_CASES)) * 100:.1f}%)")
        print(f"Groq live responses: {groq_used_count}/{len(TEST_CASES)}")
        print(f"Latency: avg={avg_ms:.1f}ms, min={min_ms:.1f}ms, max={max_ms:.1f}ms")
        print(f"SQLite /api/stats summary: {stats['summary']}")


if __name__ == "__main__":
    main()
