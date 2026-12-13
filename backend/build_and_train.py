"""
Download the public SMS Spam Collection dataset, merge it with 120+ realistic
Indian cyber-fraud and transactional SMS examples, train a scikit-learn
TF-IDF + Logistic Regression classifier, print evaluation metrics, and save
the trained vectorizer and model to backend/scam_model.joblib.
"""

import csv
import io
from pathlib import Path
from typing import List, Tuple
import zipfile

import httpx
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_TSV_PATH = DATA_DIR / "sms_spam_collection.tsv"
MERGED_CSV_PATH = DATA_DIR / "merged_scam_dataset.csv"
JOBLIB_MODEL_PATH = BASE_DIR / "scam_model.joblib"

SMS_SPAM_SOURCES = [
    # Raw TSV from UCI SMS Spam Collection mirror on GitHub
    (
        "tsv",
        "https://raw.githubusercontent.com/justmarkham/pycon-2016-tutorial/master/data/sms.tsv",
    ),
    # Official UCI Machine Learning Repository ZIP archive
    (
        "uci_zip",
        "https://archive.ics.uci.edu/ml/machine-learning-databases/00228/smsspamcollection.zip",
    ),
]


# 120+ realistic Indian cyber-fraud vs. normal transactional SMS/WhatsApp examples
INDIAN_SCAM_EXAMPLES: List[str] = [
    # --- Digital Arrest Scams (CBI warrant, FedEx parcel drugs, Skype video call, TRAI disconnect) ---
    "CBI Cyber Cell Notice: Your Aadhaar is linked to a seized parcel containing drugs. An arrest warrant is active. Join Skype video call immediately and do not tell anyone.",
    "TRAI Alert: Your mobile number will be disconnected in 2 hours due to illegal activities. Press 9 to speak to CBI officer on Skype video call.",
    "FedEx Courier Mumbai: Your parcel to Taiwan containing drugs and fake passports was seized by Customs. Stay on Skype video call for Digital Arrest verification.",
    "Delhi Police Narcotics Branch: Non-bailable CBI warrant issued against your Aadhaar. Do not disconnect this video call and transfer Rs 1,50,000 to RBI safe custody.",
    "TRAI & Mumbai Cyber Crime: All SIM cards registered on your ID will disconnect within 1 hour. Join WhatsApp video call immediately and keep this confidential.",
    "Enforcement Directorate Notice: Your PAN is linked to money laundering. Remain on Skype video call alone in your room and don't tell family members.",
    "FedEx Customs Alert: Parcel with MDMA drugs booked using your Aadhaar is intercepted. CBI officer Vikram will interrogate you via Skype video call now.",
    "Urgent CBI Warrant: Digital Arrest order issued under PMLA. Stay on video call continuously and verify your bank balance via NEFT immediately.",
    "TRAI Department Warning: Your SIM card will disconnect tonight due to spam complaints and cyber fraud FIR. Connect on video call with Cyber Cell immediately.",
    "DHL / Mumbai Customs: Illegal parcel with narcotics drugs seized at airport. Press 1 immediately or CBI arrest warrant will be executed within 1 hour.",
    "Supreme Court Digital Arrest Notice: Your bank accounts are frozen. Do not inform anyone, stay on Skype video call, and deposit Rs 85,000 verification bond.",
    "Cyber Crime Headquarters Bengaluru: CBI warrant active for money laundering. Stay on WhatsApp video call and show your Aadhaar and passbook on camera.",
    "TRAI Urgent Notice: Your mobile number disconnection scheduled in 90 minutes. Speak to Mumbai Police Inspector on Skype video call to avoid arrest.",
    "FedEx Express Security: A package under your name containing illegal drugs and 5 passports was seized. Contact CBI officer immediately on video call.",
    "RBI + CBI Joint Verification: To clear your name from the FedEx drugs parcel case, keep camera on during Skype video call and transfer security deposit.",
    "Narcotics Control Bureau Alert: Warrant issued for drug trafficking parcel. Do not hang up the call and don't tell anyone until clearance is done.",
    "TRAI Automated Notice: Your number will disconnect today for sending illegal messages. Press 1 to connect to Cyber Police video verification.",
    "Fake Police Studio Alert: Inspector Sharma CBI calling. Your Aadhaar was used in human trafficking. Stay on Skype video call and pay Rs 50,000 bail.",
    "Customs Seizure Notice: FedEx parcel drugs detected in your shipment. Immediate CBI warrant issued; join video interrogation without telling anyone.",
    "Income Tax & CBI Alert: Digital Arrest warrant active. Keep this secret, stay on video call, and move savings to government audit account.",

    # --- Fake KYC / Electricity Bill / Utility / Bank Links ---
    "URGENT BESCOM ALERT: Dear customer, your electricity power will be disconnected tonight at 9:30 PM because previous month bill was not updated. Pay at http://bescom-bill-verify.top/pay",
    "BESCOM Notice: Electricity supply disconnect within 1 hour due to unpaid bill. Call Officer Ramesh 9845011223 or pay immediately at http://bescom-fastpay.xyz",
    "MESCOM Power Cut Warning: Your meter will disconnect tonight at 10 PM. Update your bill immediately via http://103.44.12.9/mescom-pay",
    "HESCOM Alert: Last warning! Electricity connection will be disconnected today. Click http://hescom-bill-update.click/now to verify payment.",
    "Tata Power Alert: Your electricity bill failed to update. Power will disconnect within 2 hours unless paid at http://tatapower-verify.top",
    "BWSSB Water Bill Overdue: Water supply disconnection tonight. Update Rs 320 immediately at http://bwssb-billpay.xyz/login",
    "SBI YONO Warning: Your SBI netbanking account will be blocked today! Complete PAN KYC within 1 hour at http://sbi-yono-kyc.top/verify",
    "HDFC Bank Alert: Your debit card and account are suspended due to expired KYC. Update immediately at http://hdfc-kyc-link.xyz/login",
    "ICICI Bank Urgent Notice: Re-verify your PAN & Aadhaar KYC within 2 hours or account will be frozen: http://icici-update-kyc.click",
    "Axis Bank KYC Alert: Your mobile banking is locked. Click http://192.168.10.44/axis-kyc to enter OTP and reactivate.",
    "Canara Bank Notice: Update your eKYC immediately at http://canara-kyc-verify.info or ATM transactions will stop tonight.",
    "Kotak 811 Alert: Your account KYC is pending. Verify with Aadhaar and OTP right now at http://kotak-kyc-fast.top",
    "Paytm KYC Expiring Today: Your Paytm wallet will be blocked within 1 hour. Complete video KYC at http://bit.ly/paytm-kyc-urgent",
    "PhonePe Reward & KYC: Update your UPI KYC immediately at http://phonepe-verify.xyz to receive Rs 2,500 cashback.",
    "UIDAI Aadhaar Alert: Your Aadhaar biometrics are suspended. Verify immediately at http://uidai-kyc-update.top/auth",
    "EPFO / PF Claim Alert: Update bank KYC immediately at http://epfo-kyc-claim.xyz to avoid losing PF interest.",
    "FASTag Blacklist Warning: Your NHAI FASTag is suspended. Recharge & verify KYC now at http://fastag-nhai-pay.top",
    "Indane Gas Connection Alert: Gas supply will disconnect tonight. Update KYC online at http://indane-kyc-bill.click",
    "Airtel 5G SIM Upgrade: Your SIM will deactivate in 2 hours. Submit KYC OTP immediately at http://airtel-sim-kyc.xyz",
    "PAN-Aadhaar Link Final Notice: Pay Rs 1,000 penalty within 1 hour at http://incometax-pan-verify.top to avoid account freeze.",

    # --- Malicious .APK Lures (RTO e-Challan, Wedding Invites, Bank KYC, Govt Schemes) ---
    "RTO Traffic eChallan Notice: Pending challan Rs 2,500. Download photo & receipt from RTO-eChallan-Notice-v4.apk at http://103.44.12.9/parivahan-challan-update.apk",
    "Parivahan e-Challan Alert: Vehicle fined Rs 5,000 for signal jump. Install mParivahan_Challan_2026.apk to view camera proof and pay.",
    "Namaskara! You are warmly invited to our family wedding. Please open the digital card attached: Marriage_Invitation_2026.apk",
    "Shubh Vivah Invitation: View our wedding venue and photos by installing Wedding_Card_Invite_HD.apk sent on WhatsApp.",
    "PM Kisan Samman Nidhi Yojana: Install PM_Kisan_Rs6000_Apply.apk immediately to receive direct bank subsidy tonight.",
    "SBI YONO KYC Update: Download SBI_YONO_KYC_Update_v3.apk to prevent your bank account from being blocked today.",
    "HDFC Reward Redemption: Install HDFC_Cashback_Points_v2.apk and log in with netbanking to claim Rs 4,999 bonus.",
    "BESCOM Mithra New Version: Install BESCOM_Bill_Update.apk right now to stop tonight's scheduled meter disconnection.",
    "Ayushman Bharat Health Card: Download Ayushman_Card_Download.apk sent here to activate free Rs 5 lakh medical cover.",
    "India Post Delivery Failed: Your Speed Post parcel is held at hub. Install IndiaPost_Track_Update.apk to reschedule delivery.",
    "Traffic Police Bengaluru Fine: Check your pending fine photo inside BTP_eChallan_Receipt.apk before court notice.",
    "Canara Bank Account Frozen: Download Canara_eKYC_Fix.apk and grant SMS permission to verify your account immediately.",
    "Free 5G Recharge Offer: Install Jio_Free_Data_3Months.apk to activate 84 days unlimited 5G plan today.",
    "Customer Support Remote Fix: Install QuickSupport_KYC_Verify.apk and read out the 9-digit code to our bank officer.",
    "Aadhaar Card Update Portal: Download mAadhaar_Update_2026.apk from http://198.51.100.22/maadhaar.apk to unlock biometrics.",

    # --- UPI Collect / QR / Job / Lottery Scams ---
    "OLX Buyer: I am sending Rs 12,000 via UPI. Open the collect request and enter your UPI PIN right now to receive money in your account.",
    "Congratulations! You won Rs 25,00,000 in KBC Jio Lucky Draw. Click http://bit.ly/kbc-winner-26 and pay Rs 2,500 processing fee.",
    "Part-time Work From Home: Earn Rs 3,000 to Rs 8,000 daily rating Google Maps hotels. Message Telegram @hr_pay_tasks and deposit Rs 1,000.",
    "Amazon 10th Anniversary Spin Winner: Claim free iPhone 16 Pro at http://tinyurl.com/amz-gift-26 by paying Rs 199 shipping.",
    "Credit Card Limit Upgrade: Your card limit increased to Rs 5,00,000. Share card number, expiry, CVV, and OTP with our executive now.",
    "Instant Loan Approved Rs 2,00,000 in 5 mins! No CIBIL check. Install FastRupee_Loan.apk and allow contacts and SMS access.",
    "Stock Market VIP Tips: Join our WhatsApp group for 300% guaranteed IPO returns. Transfer initial capital to institutional trading account.",
    "Swiggy / Zomato Merchant Refund: Your refund of Rs 1,450 is ready. Scan this QR code and enter your UPI PIN to receive money.",
    "Passport Police Verification Pending: Pay Rs 1,500 urgent processing fee at http://passport-seva-verify.xyz within 1 hour.",
    "Electricity Subsidy Claim: Get 200 units free Gruha Jyothi refund by entering debit card PIN at http://gruhajyothi-claim.top",
]

INDIAN_NORMAL_EXAMPLES: List[str] = [
    # --- Normal Indian Transactional SMS (UPI alerts, OTPs, Bank notices, Deliveries) ---
    "INR 1,250.00 debited from A/c **4821 via UPI on 05-Dec-26. Info: Swiggy Order. If not done by you, call 1800-202-6161 or visit hdfcbank.com.",
    "Your OTP for SBI NetBanking login is 482910. Do NOT share this OTP with anyone. Valid for 10 minutes. - State Bank of India",
    "BESCOM: Your monthly electricity bill for Account 4029182736 is Rs 1,420 due on 20-Dec-2026. Pay via BESCOM Mithra app or bescom.karnataka.gov.in.",
    "Dear Customer, Rs 450.00 credited to your A/c XX9102 by UPI Ref 432198765412 from Rahul Sharma.",
    "Your Swiggy order from Meghana Foods Indiranagar is out for delivery. Delivery partner Suresh will arrive in 12 mins.",
    "Zomato: Your order from Empire Restaurant Koramangala has been picked up! Track your delivery live on the Zomato app.",
    "IRCTC: Ticket booked for Train 12628 Karnataka Exp on 18-Dec. PNR 4521890341. Coach B3 Seat 24. Wishing you a pleasant journey.",
    "Amazon.in: Your package containing Logitech Wireless Mouse has been delivered today. Thank you for shopping with us.",
    "Flipkart: Your order OD42918273910 is out for delivery today. Share OTP 4812 only with the delivery executive at your doorstep.",
    "ICICI Bank: Thank you for using your credit card ending 3319 for INR 890.00 at BigBasket on 10-Dec-2026.",
    "Axis Bank: INR 2,100.00 debited from A/c XX1198 via UPI/512908374612/Zepto Marketplace. Avl Bal INR 34,510.25.",
    "Kotak Bank: Available balance in your savings account XX7741 is INR 42,810.50 as of 12-Dec-2026.",
    "Canara Bank: Your OTP for UPI PIN reset is 918273. Never share your OTP with anyone including bank staff.",
    "HDFC Mutual Fund: Your monthly SIP installment of Rs 5,000 has been processed successfully for folio 9821034.",
    "UIDAI: Your Aadhaar PVC card order SRN 1029384756 has been dispatched via India Post Speed Post.",
    "Namma Metro: Your smart card recharge of Rs 500 was successful. Current balance is Rs 642.00.",
    "BMTC: Thank you for purchasing a Vajra daily pass via the Tummoc app. Have a safe commute in Bengaluru.",
    "Airtel: Your postpaid bill of Rs 599 for 98450XXXXX has been generated. View and pay securely on the Airtel Thanks app.",
    "Jio: Your recharge of Rs 299 is successful. Unlimited 5G + 1.5GB/day valid for 28 days. View plan on MyJio app.",
    "Uber: Your ride with Ramesh in White Dzire (KA03AB1234) is arriving in 3 minutes. Ride PIN: 4821.",
    "Ola Cabs: Invoice for your ride from Whitefield to MG Road is Rs 340. Paid via Ola Money UPI.",
    "BlueDart: Shipment AWB 7812930412 is out for delivery in Bengaluru. Use official bluedart.com to track.",
    "India Post: Article EK129384756IN delivered at Indiranagar SO on 11-Dec-2026.",
    "Apollo Pharmacy: Your medicine order #AP89123 has been packed and will be delivered within 45 minutes.",
    "Practo: Reminder for your dental checkup with Dr. Kavitha at HSR Layout Clinic tomorrow at 11:00 AM.",
    "BookMyShow: 2 tickets confirmed for Friday 7:30 PM show at PVR Orion Mall. Booking ID BMS901283.",
    "DigiLocker: Your Driving Licence document has been refreshed in your Issued Documents section.",
    "EPFO: Passbook for UAN 100928374651 has been updated with November employer contribution of Rs 3,600.",
    "BWSSB: Scheduled water pipeline maintenance in Jayanagar 4th Block on Sunday from 9:00 AM to 1:00 PM.",
    "SBI Card: Minimum amount due of Rs 1,200 on card XX5521 is due on 25-Dec-2026. Pay using the SBI Card app.",
    "Google Verification Code: 739104. Never share this code with anyone.",
    "WhatsApp code 812-490. You can also tap on this link to confirm. Don't share this code with others.",
    "PhonePe: You received Rs 750.00 from Ananya via UPI. Updated wallet/bank history is in the PhonePe app.",
    "Google Pay: Paid Rs 180.00 to Third Wave Coffee Roasters via UPI. Ref ID 434512890123.",
    "Paytm: Rs 320.00 paid successfully to Bengaluru Traffic Fine Official Portal via UPI.",
    "MakeMyTrip: Your flight 6E-412 BLR to DEL departs tomorrow at 06:45 AM from Kempegowda International Airport T1.",
    "Cleartrip: Hotel booking confirmed at Taj Yeshwantpur Bengaluru for 19-Dec to 21-Dec. Booking Ref CT77123.",
    "Blinkit: Your groceries order is delivered at your doorstep. Thank you for ordering with Blinkit!",
    "BigBasket: Slot confirmed for delivery tomorrow between 7:00 AM and 9:00 AM. Order BB88412.",
    "NPCI UPI: Mandate created for Netflix India Rs 649/month. Manage mandates directly in your BHIM/UPI app.",
    "Hey, reached home safely. Let's catch up at Indiranagar 100ft road tomorrow evening around 6 PM.",
    "Team standup moved to 10:30 AM in Conference Room B. Please update your Jira tickets before joining.",
    "Happy Anniversary! Wishing you both lots of happiness and good health.",
    "Mom: Please pick up milk and fruits on your way back from office today.",
    "Dad: Electricity bill for this month is Rs 1,180, I already paid it on BESCOM Mithra.",
    "HR Team: December payslip has been uploaded to the company HRMS portal. Please review before Friday.",
    "College Library: Book 'Designing Data-Intensive Applications' is due for return on 22-Dec-2026.",
    "HDFC Bank: NEFT transfer of Rs 15,000.00 to A/c XX3310 has been credited successfully. Ref HDFC261212991.",
    "Zerodha: Your order to buy 5 shares of TCS at NSE has been executed at Rs 4,120.00.",
    "Groww: Mutual fund redemption of Rs 10,000 has been credited to your registered bank account XX4821.",
]


def download_public_sms_dataset() -> List[Tuple[str, int]]:
    """
    Fetch the public UCI SMS Spam Collection dataset using httpx (certifi TLS).
    Uses the cached copy in backend/data/ if already downloaded.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows: List[Tuple[str, int]] = []

    if RAW_TSV_PATH.exists() and RAW_TSV_PATH.stat().st_size > 10000:
        for line in RAW_TSV_PATH.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t", 1)
            if len(parts) == 2 and parts[0].strip().lower() in ("ham", "spam"):
                rows.append((parts[1].strip(), 1 if parts[0].strip().lower() == "spam" else 0))
        if rows:
            print(f"Loaded {len(rows)} rows from cached SMS Spam Collection ({RAW_TSV_PATH}).")
            return rows

    for kind, url in SMS_SPAM_SOURCES:
        try:
            resp = httpx.get(url, follow_redirects=True, timeout=30.0)
            resp.raise_for_status()
            if kind == "tsv":
                RAW_TSV_PATH.write_bytes(resp.content)
                content = resp.text
            else:
                with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
                    content = zf.read("SMSSpamCollection").decode("utf-8", errors="ignore")
                RAW_TSV_PATH.write_text(content, encoding="utf-8")

            for line in content.splitlines():
                parts = line.split("\t", 1)
                if len(parts) != 2:
                    continue
                label_str, text = parts[0].strip().lower(), parts[1].strip()
                if not text or label_str not in ("ham", "spam"):
                    continue
                rows.append((text, 1 if label_str == "spam" else 0))

            if rows:
                print(f"Downloaded {len(rows)} rows from public SMS Spam Collection ({url}).")
                return rows
        except Exception as exc:
            print(f"Warning: could not fetch {url}: {exc}")

    # Fallback if cached locally
    if RAW_TSV_PATH.exists():
        for line in RAW_TSV_PATH.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t", 1)
            if len(parts) == 2 and parts[0].strip().lower() in ("ham", "spam"):
                rows.append((parts[1].strip(), 1 if parts[0].strip().lower() == "spam" else 0))
        if rows:
            print(f"Loaded {len(rows)} cached rows from {RAW_TSV_PATH}.")
            return rows

    raise RuntimeError("Failed to download or load the public SMS Spam Collection dataset.")


def build_and_train() -> None:
    public_rows = download_public_sms_dataset()
    indian_rows: List[Tuple[str, int]] = (
        [(txt, 1) for txt in INDIAN_SCAM_EXAMPLES]
        + [(txt, 0) for txt in INDIAN_NORMAL_EXAMPLES]
    )

    merged_rows = public_rows + indian_rows

    # Save merged dataset CSV inside backend/data/
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(MERGED_CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "label", "source"])
        for txt, lbl in public_rows:
            writer.writerow([txt, lbl, "uci_sms_spam"])
        for txt, lbl in indian_rows:
            writer.writerow([txt, lbl, "indian_cyber_fraud"])

    texts = [r[0] for r in merged_rows]
    labels = [r[1] for r in merged_rows]
    # Give Indian cyber-fraud & transactional examples higher training weight so they aren't drowned out by 5,574 UK SMS rows
    weights = [1.0] * len(public_rows) + [6.0] * len(indian_rows)

    X_train, X_test, y_train, y_test, w_train, _ = train_test_split(
        texts, labels, weights, test_size=0.2, random_state=42, stratify=labels
    )

    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        max_features=15000,
        sublinear_tf=True,
    )
    classifier = LogisticRegression(
        max_iter=1000,
        random_state=42,
    )

    X_train_vec = vectorizer.fit_transform(X_train)
    classifier.fit(X_train_vec, y_train, sample_weight=w_train)

    X_test_vec = vectorizer.transform(X_test)
    y_pred = classifier.predict(X_test_vec)

    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec = recall_score(y_test, y_pred, zero_division=0)

    print("\n=== Evaluation on Held-Out 20% Test Split ===")
    print(f"Public SMS Spam rows : {len(public_rows)}")
    print(
        f"Indian Fraud/Safe rows: {len(indian_rows)} "
        f"({len(INDIAN_SCAM_EXAMPLES)} scam, {len(INDIAN_NORMAL_EXAMPLES)} normal)"
    )
    print(f"Total merged rows    : {len(merged_rows)}")
    print(f"Accuracy             : {acc:.4f} ({acc:.2%})")
    print(f"Precision (Scam=1)   : {prec:.4f} ({prec:.2%})")
    print(f"Recall (Scam=1)      : {rec:.4f} ({rec:.2%})")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=["Normal (0)", "Scam/Spam (1)"]))

    # Fit final vectorizer & model on full merged dataset for production inference
    final_vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        max_features=15000,
        sublinear_tf=True,
    )
    final_model = LogisticRegression(
        max_iter=1000,
        random_state=42,
    )
    X_full_vec = final_vectorizer.fit_transform(texts)
    final_model.fit(X_full_vec, labels, sample_weight=weights)

    final_pipeline = Pipeline(
        [("tfidf", final_vectorizer), ("clf", final_model)]
    )

    artifact = {
        "vectorizer": final_vectorizer,
        "model": final_model,
        "pipeline": final_pipeline,
        "metrics": {
            "accuracy": round(float(acc), 4),
            "precision": round(float(prec), 4),
            "recall": round(float(rec), 4),
            "total_samples": len(merged_rows),
            "indian_samples": len(indian_rows),
        },
    }
    joblib.dump(artifact, JOBLIB_MODEL_PATH)
    print(f"Saved trained vectorizer & model to: {JOBLIB_MODEL_PATH}")


if __name__ == "__main__":
    build_and_train()
