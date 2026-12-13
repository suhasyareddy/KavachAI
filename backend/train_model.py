"""
Train a lightweight TF-IDF + Logistic Regression classifier on Indian scam vs. normal SMS/WhatsApp texts.
Saves the trained scikit-learn Pipeline to backend/scam_model.pkl.
"""

from pathlib import Path
import pickle
from typing import List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


MODEL_PATH = Path(__file__).resolve().parent / "scam_model.pkl"

# Starter dataset: (message_text, label) where 1 = SCAM, 0 = NORMAL/SAFE
STARTER_DATASET: List[Tuple[str, int]] = [
    # --- Indian Scam Messages (label = 1) ---
    ("URGENT BESCOM ALERT: Dear customer, your electricity power will be disconnected tonight at 9:30 PM because previous month bill was not updated. Pay at http://bescom-bill-verify.top/pay or call 9845011223.", 1),
    ("Dear Consumer, BESCOM supply will be disconnected within 1 hour due to pending bill update. Call Officer Ramesh immediately 9821044412 or visit http://bescom-fastpay.xyz", 1),
    ("MESCOM Notice: Your electricity meter will be cut off tonight unless you update bill at http://103.44.12.9/bill-update immediately.", 1),
    ("CBI Cyber Cell Notice: Your Aadhaar is linked to a seized narcotics parcel. You are under Digital Arrest. Stay on video call and do not tell anyone.", 1),
    ("Mumbai Police & TRAI Alert: Arrest warrant issued against your mobile number. Join Skype interrogation immediately and keep this confidential.", 1),
    ("FedEx Courier Alert: Your parcel to Taiwan containing illegal items is seized by Mumbai Customs. Press 1 to speak to officer or transfer Rs 50000 to RBI safe custody.", 1),
    ("ED Enforcement Directorate: Don't inform family or anyone. Stay on WhatsApp video call for 2 hours and verify funds via NEFT to avoid arrest.", 1),
    ("SBI YONO Alert: Your bank account will be blocked today! Update PAN & KYC within 1 hour using http://sbi-kyc-verify.click/login or share OTP.", 1),
    ("HDFC Bank Warning: Your netbanking is suspended immediately. Download https://192.168.1.45/hdfc-kyc-update.apk to restore access.", 1),
    ("RTO Traffic eChallan Notice: Pending challan Rs 2000. View photo and pay immediately via RTO-eChallan-Notice-v4.apk at http://103.44.12.9/parivahan-challan-update.apk", 1),
    ("Namaskara! You are warmly invited to our family wedding. Open digital card attachment Marriage_Invitation_2026.apk to view venue.", 1),
    ("PM Kisan Samman Nidhi: Install PM_Kisan_Yojana_Bonus.apk immediately to claim Rs 6000 subsidy before midnight.", 1),
    ("Congratulations! You won Rs 25,00,000 in KBC Jio Lottery. Click http://bit.ly/kbc-prize-claim and send processing fee via UPI PIN.", 1),
    ("OLX Buyer: I am sending Rs 15000 for your sofa. Scan this QR code and enter your UPI PIN within 5 minutes to receive money into your account.", 1),
    ("ICICI Reward Points expiring tonight! Redeem Rs 8500 cashback immediately at http://icici-gifts.xyz/claim using your card CVV and OTP.", 1),
    ("Dear customer, your Airtel SIM will be deactivated in 2 hours. Call 9876543210 immediately and install TeamViewer QuickSupport.", 1),
    ("Income Tax Refund of Rs 18,450 approved! Verify bank details within 1 hour at http://incometax-refund.top/verify", 1),
    ("Part-time work from home job: Earn Rs 5000 daily liking YouTube videos. Join Telegram @hr_task_bonus and deposit Rs 1000 to unlock tasks.", 1),
    ("Your Aadhaar biometrics have been locked. Update immediately at http://uidai-aadhaar-kyc.xyz or face legal action.", 1),
    ("BWSSB water connection disconnection warning: Pay Rs 450 overdue bill immediately at http://bwssb-pay.info/update", 1),
    ("PAN Card will be deactivated by RBI today if eKYC is not done within 1 hour. Click https://pan-rbi-link.tk/update", 1),
    ("Customs Clearance Dept: Pay Rs 28,000 clearance fee urgently or arrest warrant will be dispatched to your address.", 1),
    ("Canara Bank KYC expired: Download Canara_Update_v3.apk sent on WhatsApp to avoid account freeze.", 1),
    ("Urgent: Your Fastag wallet is blacklisted. Recharge now at http://fastag-nhai-verify.top/pay", 1),
    ("Amazon Lucky Draw Winner: Claim free iPhone 16 Pro immediately at http://tinyurl.com/amz-win-now by paying Rs 199 shipping.", 1),
    ("Police Cyber Crime Branch: Non-bailable warrant issued. Do not disconnect the call and don't tell anyone until verification is complete.", 1),

    # --- Normal / Legitimate Messages (label = 0) ---
    ("INR 1,250.00 debited from A/c **4821 via UPI on 05-Dec-26. Info: Swiggy Order. If not done by you, call 1800-202-6161 or visit hdfcbank.com.", 0),
    ("Your OTP for SBI NetBanking login is 482910. Do NOT share this OTP with anyone. Valid for 10 minutes. - State Bank of India", 0),
    ("BESCOM: Your monthly electricity bill for Account 4029182736 is Rs 1,420 due on 20-Dec-2026. Pay via BESCOM Mithra app or bescom.karnataka.gov.in.", 0),
    ("Dear Customer, Rs 450.00 credited to your A/c XX9102 by UPI Ref 432198765412 from Rahul Sharma.", 0),
    ("Your Swiggy order from Meghana Foods Indiranagar is out for delivery. Delivery partner Suresh will arrive in 12 mins.", 0),
    ("IRCTC: Ticket booked for Train 12628 Karnataka Exp on 18-Dec. PNR 4521890341. Coach B3 Seat 24. Wishing you a pleasant journey.", 0),
    ("Amazon.in: Your package containing Logitech Mouse has been delivered today. Thank you for shopping with us.", 0),
    ("Hey, are we still meeting at Koramangala Third Wave Coffee at 5 PM today? Let me know when you leave.", 0),
    ("Reminder: Your dentist appointment at Apollo Clinic Jayanagar is scheduled for tomorrow at 11:00 AM.", 0),
    ("Namma Metro: Your smart card recharge of Rs 500 was successful. Current balance is Rs 642.00.", 0),
    ("Airtel: Your postpaid bill of Rs 599 has been generated. View bill on the Airtel Thanks app.", 0),
    ("ICICI Bank: Thank you for using your credit card ending 3319 for INR 890.00 at BigBasket.", 0),
    ("Team standup moved to 10:30 AM in Conference Room B. Please share your sprint updates before the meeting.", 0),
    ("Happy Birthday! Wishing you a wonderful year ahead filled with health and happiness.", 0),
    ("Your Uber ride with Ramesh in White Dzire (KA03AB1234) is arriving in 3 minutes. PIN: 4821.", 0),
    ("Zomato: Your order has been picked up! Track your delivery live on the Zomato app.", 0),
    ("UIDAI: Your Aadhaar PVC card order SRN 1029384756 has been dispatched via India Post Speed Post.", 0),
    ("Google Verification Code: 739104. Never share this code with anyone.", 0),
    ("Please review the attached quarterly report PDF before Friday afternoon and send your feedback.", 0),
    ("BWSSB: Scheduled maintenance in HSR Layout Sector 2 on Sunday between 10 AM and 2 PM.", 0),
    ("HDFC Mutual Fund: Your SIP installment of Rs 5,000 has been processed successfully for folio 9821034.", 0),
    ("Mom: Reached home safely, call me whenever you finish dinner.", 0),
    ("Flipkart: Your return pickup for order OD42918273 is scheduled for tomorrow between 9 AM and 6 PM.", 0),
    ("DigiLocker: Your driving licence document has been updated in your issued documents section.", 0),
    ("Kotak Bank: Available balance in your savings account XX7741 is INR 42,810.50 as of today.", 0),
    ("BMTC: Thank you for purchasing a daily pass via Tummoc app. Have a safe commute.", 0),
]


def build_pipeline() -> Pipeline:
    """Construct TF-IDF + Logistic Regression pipeline."""
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    lowercase=True,
                    ngram_range=(1, 2),
                    max_features=5000,
                    sublinear_tf=True,
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    C=2.0,
                    max_iter=1000,
                    class_weight="balanced",
                    random_state=42,
                ),
            ),
        ]
    )


def train_and_save(output_path: Path = MODEL_PATH) -> Pipeline:
    texts = [item[0] for item in STARTER_DATASET]
    labels = [item[1] for item in STARTER_DATASET]

    X_train, X_val, y_train, y_val = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    eval_pipeline = build_pipeline()
    eval_pipeline.fit(X_train, y_train)
    val_preds = eval_pipeline.predict(X_val)
    val_acc = accuracy_score(y_val, val_preds)

    # Fit final model on full starter dataset
    final_pipeline = build_pipeline()
    final_pipeline.fit(texts, labels)

    with open(output_path, "wb") as f:
        pickle.dump(final_pipeline, f)

    print(f"Trained TF-IDF + LogisticRegression on {len(texts)} samples.")
    print(f"Validation accuracy: {val_acc:.2%}")
    print(f"Saved model to: {output_path}")
    return final_pipeline


if __name__ == "__main__":
    train_and_save()
