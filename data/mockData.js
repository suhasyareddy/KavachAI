export const SAMPLE_SCAM_INPUTS = {
  text: "URGENT BESCOM ALERT: Dear customer, your electricity power will be disconnected tonight at 9:30 PM because previous month bill was not updated. Please update immediately at http://bescom-bill-verify.top/pay or call our officer 98450-11223.",
  apk: "RTO-eChallan-Notice-v4.apk (http://103.44.12.9/parivahan-challan-update.apk)",
  digital_arrest:
    "Urgent notice from CBI & Mumbai Narcotics Unit: Your Aadhaar was used in an illegal FedEx parcel containing drugs and fake passports. Stay on Skype video call right now for Digital Arrest interrogation and transfer Rs 1,80,000 verification bail to avoid immediate police arrest warrant.",
  cybercrime_attack:
    "SECURITY BREACH ALERT: Unusual login detected on your device and account will be locked in 30 mins. Install CyberGuard_Patch_v2.apk from http://103.44.12.9/security-fix.top to remove malware or all personal data will be leaked.",
  spam_call_number: "+91 98450-11223",
  spam_call_script:
    "Automated IVR caller claiming to be from TRAI Telecom Department: Your SIM and Aadhaar number will be disconnected in 2 hours due to illegal harassment complaints. Press 9 immediately to speak with our cyber officer.",
  bank_otp:
    "BANK ALERT: Rs 49,999 unauthorized debit initiated on your SBI account! Approve the UPI collect request immediately or share your 6-digit OTP at http://sbi-cancel-debit.top/verify within 10 minutes to cancel debit.",
  bank_otp_sender: "+91 98450-11223",
  bank_otp_genuine_sender: "AD-HDFCBK",
  bank_otp_genuine:
    "OTP for online purchase of Rs 499.00 at Amazon India is 839201. Do not share this OTP with anyone for any reason. - HDFC Bank",
};

export const MOCK_SCAN_RESULTS = {
  highRiskText: {
    riskLevel: "HIGH_RISK",
    score: 94,
    category: "Fake BESCOM / Utility Bill Disconnection",
    redFlags: [
      "Fake Urgency ('disconnected tonight at 9:30 PM')",
      "Unverified Lookalike Domain (.top instead of bescom.co.in)",
      "Personal Mobile Number Listed for Official Support",
      "Requests Immediate Payment Outside Official Portal",
    ],
    explanation:
      "This is a classic Bengaluru utility-bill phishing scam. Real electricity boards like BESCOM never threaten same-night disconnection via random SMS/WhatsApp links or ask you to call personal mobile numbers.",
    recommendedActions: [
      "Do NOT click the link or call the number in the message.",
      "Check your actual bill status only in the official BESCOM Mithra app or bescom.karnataka.gov.in.",
      "Block and report the sender on Chakshu (Sanchar Saathi).",
    ],
  },
  cautionText: {
    riskLevel: "CAUTION",
    score: 58,
    category: "Suspicious Promotional / Unverified Link",
    redFlags: [
      "Shortened / Masked Redirect URL",
      "Unsolicited Reward or Cashback Claim",
      "Missing Official Sender Verification",
    ],
    explanation:
      "This message contains unverified links and promotional urgency. While not overtly demanding an OTP or arrest, clicking shortened links from unknown senders can lead to phishing forms or malware downloads.",
    recommendedActions: [
      "Verify the offer independently on the brand's official app or website.",
      "Never enter UPI PIN, card CVV, or Aadhaar details after clicking an SMS link.",
    ],
  },
  safeText: {
    riskLevel: "SAFE",
    score: 12,
    category: "Normal / Non-Malicious Message",
    redFlags: [],
    explanation:
      "No common scam patterns, credential harvesting links, fake government threats, or malicious urgency cues were detected in this input. Still exercise normal caution before sending money.",
    recommendedActions: [
      "Double-check receiver name in your UPI app before confirming any payment.",
    ],
  },
  screenshotHighRisk: {
    riskLevel: "HIGH_RISK",
    score: 91,
    category: "Fake Police / Digital Arrest Video Call Screenshot",
    redFlags: [
      "Impersonation of CBI / Cyber Police Studio Backdrop",
      "Fake 'Arrest Warrant' Document Layout",
      "WhatsApp Video Call Used for Official Interrogation",
      "Pressure to Keep Camera On & Transfer Bail/Verification Funds",
    ],
    explanation:
      "The uploaded screenshot shows visual hallmarks of a Digital Arrest scam: a fake police backdrop, unofficial seal formatting, and intimidation tactics over a consumer video app. Indian agencies never arrest or interrogate citizens via WhatsApp or Skype.",
    recommendedActions: [
      "Disconnect the call immediately and take screenshots of the caller ID.",
      "Use the Digital Arrest SOS checklist and call 1930 if any money was shared.",
    ],
  },
  audioHighRisk: {
    riskLevel: "HIGH_RISK",
    score: 89,
    category: "Courier / Customs Impersonation Voice Call",
    redFlags: [
      "Fake FedEx / Mumbai Customs Parcel Seizure Claim",
      "Automated IVR ('Press 1 to speak to officer') Hook",
      "Demands Aadhaar Number & Bank Verification",
      "Creates Panic Over Alleged Narcotics / Illegal Items",
    ],
    explanation:
      "The voice sample matches a high-volume 'Courier / Customs Scam' script circulating in Bengaluru. Scammers claim a parcel linked to your Aadhaar contains illegal goods and transfer you to a fake police officer.",
    recommendedActions: [
      "Hang up immediately—do not press any IVR digits or confirm your Aadhaar.",
      "Report the caller number at sancharsaathi.gov.in (Chakshu).",
    ],
  },
  apkHighRisk: {
    riskLevel: "HIGH_RISK",
    score: 97,
    category: "Malicious Banking / RTO Challan Trojan APK",
    redFlags: [
      "Sideloaded .APK Outside Google Play Store",
      "Requests SMS Read Permission (Steals Bank OTPs)",
      "Impersonates Government / Bank KYC Brand",
      "Suspicious Unverified IP / Non-gov.in Host",
    ],
    explanation:
      "Installing an .apk file shared over WhatsApp (such as fake RTO e-Challan, Wedding Invite, or Bank KYC updates) gives attackers permission to read your SMS OTPs and drain bank accounts silently.",
    recommendedActions: [
      "Do NOT install this APK file. Delete it from your Downloads folder immediately.",
      "If already installed: turn off mobile data/Wi-Fi, uninstall the app, and call 1930 + your bank immediately.",
    ],
    categoryHint: "cybercrime_attack",
  },
  digitalArrestHighRisk: {
    riskLevel: "HIGH_RISK",
    score: 96,
    category: "Digital Arrest / Fake CBI Coercion Scam",
    categoryHint: "digital_arrest",
    redFlags: [
      "Fake CBI / Police / Narcotics Agency Threat",
      "Fabricated Drugs Parcel & Arrest Warrant Scare",
      "Demands Secret Skype / Video Call Interrogation",
      "Pressures Victim to Transfer 'Verification Bail' Funds",
    ],
    explanation:
      "This is a classic Digital Arrest extortion script where fraudsters impersonate CBI, Narcotics, or Customs officials over a video call. Indian police and investigative agencies never place citizens under 'digital arrest' or demand bail money online.",
    recommendedActions: [
      "Disconnect the video/audio call immediately and do not transfer any money.",
      "Call 1930 immediately and file a complaint at cybercrime.gov.in.",
    ],
  },
  cybercrimeAttackHighRisk: {
    riskLevel: "HIGH_RISK",
    score: 93,
    category: "Suspected Cybercrime Attack / Malware Lure",
    categoryHint: "cybercrime_attack",
    redFlags: [
      "Fake Security Breach / Malware Removal Urgency",
      "Suspicious External Link or .APK Download",
      "Coercive Threat of Account Lock or Data Leak",
    ],
    explanation:
      "Attackers use fake security warnings or phishing portals to trick users into installing malicious software or handing over login credentials. Never download security patches or .apk files from SMS or unknown links.",
    recommendedActions: [
      "Do not open the link or download any file; change passwords from a clean device.",
      "Call 1930 and report at cybercrime.gov.in or ksp.karnataka.gov.in.",
    ],
  },
  spamCallHighRisk: {
    riskLevel: "HIGH_RISK",
    score: 88,
    category: "Spam / Fraud Vishing Call Script",
    categoryHint: "spam_call",
    redFlags: [
      "Fake TRAI / Telecom SIM Disconnection Threat",
      "Automated IVR Digit Press Lure ('Press 9')",
      "Unsolicited Caller Demanding Aadhaar / Verification",
    ],
    explanation:
      "This caller script uses automated telecom disconnection threats to frighten you into speaking with a fake officer who extracts OTPs or money. TRAI never calls citizens to disconnect SIM cards through IVR prompts.",
    recommendedActions: [
      "Hang up and block the caller number immediately.",
      "Report the caller number on DoT Sanchar Saathi Chakshu (sancharsaathi.gov.in/sfc).",
    ],
  },
  bankOtpHighRisk: {
    riskLevel: "HIGH_RISK",
    score: 95,
    category: "Fraud Bank Alert / Fake OTP Collect Trap",
    categoryHint: "bank_otp",
    redFlags: [
      "Fake Unauthorized Debit Panic Message",
      "Asks to Approve UPI Collect Request to 'Cancel' Debit",
      "Attempts to Steal 6-Digit Banking OTP / PIN",
      "Spoofed Non-Bank Phishing Domain",
    ],
    explanation:
      "Fraudsters send fake debit alerts tricking you into sharing an OTP or approving a UPI collect request to 'stop' a payment. Approving a UPI request or sharing an OTP always sends money out of your bank account.",
    recommendedActions: [
      "Never share your OTP, CVV, or UPI PIN, and reject unknown UPI collect requests.",
      "If funds were lost, call 1930 immediately to freeze funds and contact RBI Helpline 14448.",
    ],
  },
};

export const MOCK_DASHBOARD_DATA = {
  isDemoData: true,
  dataSource: "demo",
  kpis: {
    totalScans: "1,48,920",
    scamsBlocked: "52,340",
    topScamType: "Digital Arrest",
    topLanguage: "EN / KN / HI / TE",
    weeklyGrowth: "Sample demo baseline (illustrative)",
    savedEstimate: "Demo simulation only",
  },
  categories: [
    { name: "Digital Arrest (Fake CBI / Police)", count: 18420, percent: 88, color: "bg-red-500" },
    { name: "Fake BESCOM / Electricity Bill", count: 14190, percent: 68, color: "bg-amber-500" },
    { name: "Fake Courier / Customs Parcel", count: 11250, percent: 54, color: "bg-orange-500" },
    { name: "Malicious APK (RTO / Wedding / KYC)", count: 8480, percent: 41, color: "bg-rose-600" },
  ],
  riskBreakdown: [
    { label: "High Risk", value: 35, count: 52340, stroke: "#ef4444", badgeClass: "bg-red-100 text-red-700 border-red-200" },
    { label: "Suspicious", value: 24, count: 35740, stroke: "#f59e0b", badgeClass: "bg-amber-100 text-amber-800 border-amber-200" },
    { label: "Safe", value: 41, count: 60840, stroke: "#10b981", badgeClass: "bg-emerald-100 text-emerald-800 border-emerald-200" },
  ],
  liveTicker: [
    {
      id: "ALT-9041",
      city: "Indiranagar, Bengaluru",
      type: "Digital Arrest",
      risk: "HIGH_RISK",
      time: "2 mins ago",
      summary: "Fake 'TRAI + Mumbai Cyber Cell' video call demanding ₹1.5L verification deposit.",
    },
    {
      id: "ALT-9040",
      city: "Whitefield, Bengaluru",
      type: "Fake BESCOM SMS",
      risk: "HIGH_RISK",
      time: "6 mins ago",
      summary: "SMS claiming meter disconnection at 9:30 PM with .top phishing payment URL.",
    },
    {
      id: "ALT-9039",
      city: "Koramangala, Bengaluru",
      type: "Malicious APK",
      risk: "HIGH_RISK",
      time: "11 mins ago",
      summary: "WhatsApp file 'Wedding_Card_Invite.apk' flagged for SMS OTP-stealing permissions.",
    },
    {
      id: "ALT-9038",
      city: "Jayanagar, Bengaluru",
      type: "UPI Collect Fraud",
      risk: "CAUTION",
      time: "17 mins ago",
      summary: "OLX buyer sent ₹15,000 'Receive Money' UPI request instead of sending payment.",
    },
    {
      id: "ALT-9037",
      city: "HSR Layout, Bengaluru",
      type: "Fake Courier Call",
      risk: "HIGH_RISK",
      time: "24 mins ago",
      summary: "IVR claiming FedEx parcel to Thailand seized; asked caller to press 9 for officer.",
    },
  ],
  dailyTrendChart: {
    labels: ["Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Day 7"],
    datasets: [
      { label: "High Risk", data: [14, 19, 16, 24, 21, 28, 25] },
      { label: "Caution", data: [10, 12, 9, 15, 13, 16, 14] },
      { label: "Safe", data: [22, 24, 21, 26, 25, 29, 27] },
    ],
  },
};

export const QUIZ_SCENARIOS = [
  {
    id: 1,
    channel: "WhatsApp Message",
    sender: "+91 98210-XX412 (Unknown)",
    message:
      "Dear Consumer, Your BESCOM electricity supply will be disconnected tonight at 9:30 PM due to pending bill update. Call Officer Ramesh immediately: 98210-XX412 or pay at http://bescom-fastpay.xyz",
    answer: "SCAM",
    explanation:
      "SCAM! BESCOM never threatens same-night disconnection from a personal 10-digit number or uses .xyz domains. Official portals always end in .gov.in or bescom.co.in.",
  },
  {
    id: 2,
    channel: "Official SMS Header",
    sender: "AD-HDFCBK-S",
    message:
      "INR 1,250.00 debited from A/c **4821 via UPI on 05-Dec-26. Info: Swiggy Order. If not done by you, call 1800-202-6161 or visit hdfcbank.com.",
    answer: "SAFE",
    explanation:
      "SAFE! Notice there is no suspicious link, no demand for an OTP or PIN, a verified corporate SMS header, and an official toll-free customer care number.",
  },
  {
    id: 3,
    channel: "WhatsApp File Attachment",
    sender: "Unknown Wedding Group",
    message:
      "Namaskara! You are warmly invited to our family wedding. Please open the digital card attached: Marriage_Invitation_2026.apk (4.8 MB)",
    answer: "SCAM",
    explanation:
      "SCAM! Invitations are PDF or image files—NEVER .apk files! Installing an .apk lets hackers steal your SMS OTPs and hijack WhatsApp and banking apps.",
  },
  {
    id: 4,
    channel: "Skype / WhatsApp Video Call",
    sender: "Inspector Vikram (Fake CBI)",
    message:
      "Your Aadhaar was used in a money-laundering parcel to Taiwan. Stay on this video call for Digital Arrest verification and transfer ₹50,000 to RBI Safe Custody Account.",
    answer: "SCAM",
    explanation:
      "SCAM! 'Digital Arrest' does not exist in India. Police, CBI, and RBI NEVER interrogate citizens on video calls or ask for money to prove innocence.",
  },
  {
    id: 5,
    channel: "UPI App Screen",
    sender: "Marketplace Buyer",
    message:
      "I am sending you ₹5,000 for your used sofa. Just enter your UPI PIN on this request popup to receive the money into your bank account!",
    answer: "SCAM",
    explanation:
      "SCAM! You NEVER need to enter your UPI PIN to RECEIVE money. Entering your PIN on a collect request sends money OUT of your account.",
  },
];

export const SCAM_GUIDES = [
  {
    id: "digital-arrest",
    title: "Digital Arrest Scams",
    badge: "Highest Threat",
    color: "red",
    bullets: [
      "Police, CBI, ED, Customs, or RBI NEVER conduct arrests or questioning over Skype, Zoom, or WhatsApp video calls.",
      "Scammers use fake police stations, uniforms, and forged warrants to force you to stay on camera and not talk to family.",
      "Never transfer money to any 'RBI verification', 'safe custody', or 'bail' account—hang up and call 1930 immediately.",
    ],
  },
  {
    id: "phishing-links",
    title: "Phishing Links & Fake Utility Bills",
    badge: "Very Common",
    color: "amber",
    bullets: [
      "Check the domain carefully: Indian government and utility sites use .gov.in or official apps, not .top, .xyz, or bit.ly links.",
      "Scammers create fake urgency ('disconnected tonight', 'KYC expires in 2 hours') so you panic and pay without thinking.",
      "You never enter a UPI PIN to receive money or claim a refund—a PIN is strictly for paying money out.",
    ],
  },
  {
    id: "malicious-apks",
    title: "Malicious APKs (Challan, KYC & Invites)",
    badge: "Device Takeover",
    color: "indigo",
    bullets: [
      "Never install .apk files sent over WhatsApp or Telegram—even if named 'RTO_Challan.apk', 'PM_Kisan.apk', or 'Wedding_Card.apk'.",
      "Only install apps from the official Google Play Store or Apple App Store.",
      "If you accidentally installed an unknown APK, immediately turn off Wi-Fi/Mobile Data, uninstall it, and notify your bank + 1930.",
    ],
  },
];

export const OFFICIAL_PORTALS = [
  {
    name: "National Cybercrime Reporting Portal",
    url: "https://cybercrime.gov.in",
    description: "Official Government of India portal to report financial fraud, digital arrest, and online harassment.",
    badge: "MHA Official",
  },
  {
    name: "Sanchar Saathi — Chakshu",
    url: "https://sancharsaathi.gov.in/sfc/",
    description: "Report suspected fraud calls, SMS, and WhatsApp messages to the Department of Telecommunications (DoT).",
    badge: "DoT Official",
  },
  {
    name: "National Cyber Helpline 1930",
    url: "tel:1930",
    description: "24x7 toll-free helpline. Calling within the first hour ('Golden Hour') helps freeze fraudulent bank transfers.",
    badge: "Emergency Call",
  },
];

export const LOCALIZED_SCAM_GUIDES = {
  en: SCAM_GUIDES,
  kn: [
    {
      id: "digital-arrest",
      title: "ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ವಂಚನೆಗಳು",
      badge: "ಅತ್ಯಧಿಕ ಅಪಾಯ",
      color: "red",
      bullets: [
        "ಪೊಲೀಸ್, CBI, ED, ಕಸ್ಟಮ್ಸ್ ಅಥವಾ RBI ಎಂದಿಗೂ Skype, Zoom ಅಥವಾ WhatsApp ವೀಡಿಯೋ ಕರೆಯಲ್ಲಿ ಬಂಧನ ಅಥವಾ ವಿಚಾರಣೆ ನಡೆಸುವುದಿಲ್ಲ.",
        "ವಂಚಕರು ನಕಲಿ ಪೊಲೀಸ್ ಠಾಣೆ, ಸಮವಸ್ತ್ರ ಮತ್ತು ನಕಲಿ ವಾರಂಟ್ ಬಳಸಿ ನೀವು ಕ್ಯಾಮೆರಾ ಮುಂದೆಯೇ ಇರುವಂತೆ ಮತ್ತು ಕುಟುಂಬಕ್ಕೆ ಹೇಳದಂತೆ ಭಯಪಡಿಸುತ್ತಾರೆ.",
        "ಯಾವುದೇ 'RBI ಪರಿಶೀಲನೆ' ಅಥವಾ 'ಜಾಮೀನು' ಖಾತೆಗೆ ಹಣ ವರ್ಗಾಯಿಸಬೇಡಿ—ತಕ್ಷಣ ಕರೆ ಕಡಿತಗೊಳಿಸಿ 1930 ಗೆ ಕರೆ ಮಾಡಿ.",
      ],
    },
    {
      id: "phishing-links",
      title: "ಫಿಶಿಂಗ್ ಲಿಂಕ್‌ಗಳು ಮತ್ತು ನಕಲಿ ವಿದ್ಯುತ್ ಬಿಲ್",
      badge: "ಬಹಳ ಸಾಮಾನ್ಯ",
      color: "amber",
      bullets: [
        "ಡೊಮೇನ್ ಅನ್ನು ಎಚ್ಚರಿಕೆಯಿಂದ ಪರಿಶೀಲಿಸಿ: ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಮತ್ತು ವಿದ್ಯುತ್ ಸೈಟ್‌ಗಳು .gov.in ಅಥವಾ ಅಧಿಕೃತ ಆ್ಯಪ್ ಬಳಸುತ್ತವೆ, .top, .xyz ಅಥವಾ bit.ly ಅಲ್ಲ.",
        "ನೀವು ಯೋಚಿಸದೆ ಹಣ ಪಾವತಿಸುವಂತೆ ವಂಚಕರು ನಕಲಿ ತುರ್ತು ಒತ್ತಡ ('ಇಂದು ರಾತ್ರಿ ಕಡಿತ') ಸೃಷ್ಟಿಸುತ್ತಾರೆ.",
        "ಹಣ ಸ್ವೀಕರಿಸಲು ಎಂದಿಗೂ UPI PIN ನಮೂದಿಸಬೇಕಾಗಿಲ್ಲ—PIN ಕೇವಲ ಹಣ ಕಳುಹಿಸಲು ಮಾತ್ರ.",
      ],
    },
    {
      id: "malicious-apks",
      title: "ಅಪಾಯಕಾರಿ APK ಫೈಲ್‌ಗಳು (ಚಲನ್, KYC, ಆಹ್ವಾನ)",
      badge: "ಫೋನ್ ಹ್ಯಾಕ್ ಅಪಾಯ",
      color: "indigo",
      bullets: [
        "WhatsApp ಅಥವಾ Telegram ನಲ್ಲಿ ಬರುವ .apk ಫೈಲ್‌ಗಳನ್ನು ('RTO_Challan.apk', 'Wedding_Card.apk') ಎಂದಿಗೂ ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಬೇಡಿ.",
        "ಕೇವಲ ಅಧಿಕೃತ Google Play Store ಅಥವಾ Apple App Store ನಿಂದ ಮಾತ್ರ ಆ್ಯಪ್‌ಗಳನ್ನು ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ.",
        "ತಪ್ಪಾಗಿ ಅಜ್ಞಾತ APK ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಿದರೆ, ತಕ್ಷಣ Wi-Fi/ಮೊಬೈಲ್ ಡೇಟಾ ಆಫ್ ಮಾಡಿ, ಆ್ಯಪ್ ಅನ್‌ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಿ ಮತ್ತು 1930 ಗೆ ಕರೆ ಮಾಡಿ.",
      ],
    },
  ],
  hi: [
    {
      id: "digital-arrest",
      title: "डिजिटल अरेस्ट घोटाले",
      badge: "सबसे बड़ा खतरा",
      color: "red",
      bullets: [
        "पुलिस, CBI, ED, कस्टम या RBI कभी भी Skype, Zoom या WhatsApp वीडियो कॉल पर गिरफ्तारी या पूछताछ नहीं करते।",
        "ठग नकली पुलिस स्टेशन, वर्दी और जाली वारंट दिखाकर आपको कैमरे पर रोके रखते हैं और परिवार को बताने से मना करते हैं।",
        "किसी भी 'RBI वेरिफिकेशन' या 'सेफ कस्टडी' खाते में पैसे न भेजें—तुरंत कॉल काटें और 1930 पर कॉल करें।",
      ],
    },
    {
      id: "phishing-links",
      title: "फ़िशिंग लिंक और नकली बिजली बिल",
      badge: "बहुत आम",
      color: "amber",
      bullets: [
        "डोमेन ध्यान से जांचें: सरकारी और बिजली विभाग की असली वेबसाइट .gov.in होती हैं, न कि .top, .xyz या bit.ly लिंक।",
        "ठग नकली जल्दबाजी ('आज रात बिजली कटेगी', '2 घंटे में KYC बंद') दिखाकर आपको डराते हैं।",
        "पैसे प्राप्त करने के लिए कभी भी UPI PIN नहीं डालना होता—PIN केवल पैसे भेजने के लिए होता है।",
      ],
    },
    {
      id: "malicious-apks",
      title: "खतरनाक APK फाइलें (चालान, KYC, निमंत्रण)",
      badge: "डिवाइस हैक खतरा",
      color: "indigo",
      bullets: [
        "WhatsApp या Telegram पर भेजी गई .apk फाइलें ('RTO_Challan.apk', 'Wedding_Card.apk') कभी इंस्टॉल न करें।",
        "हमेशा केवल Google Play Store या Apple App Store से ही ऐप डाउनलोड करें।",
        "गलती से अनजान APK इंस्टॉल हो जाए तो तुरंत Wi-Fi/मोबाइल डेटा बंद करें, ऐप हटाएं और बैंक व 1930 को सूचित करें।",
      ],
    },
  ],
  te: [
    {
      id: "digital-arrest",
      title: "డిజిటల్ అరెస్ట్ మోసాలు",
      badge: "అత్యధిక ప్రమాదం",
      color: "red",
      bullets: [
        "పోలీసు, CBI, ED, కస్టమ్స్ లేదా RBI ఎప్పుడూ Skype, Zoom లేదా WhatsApp వీడియో కాల్‌లో అరెస్ట్ లేదా విచారణ చేయవు.",
        "మోసగాళ్లు నకిలీ పోలీస్ స్టేషన్, యూనిఫాం మరియు నకిలీ వారెంట్లతో మిమ్మల్ని భయపెట్టి కుటుంబ సభ్యులకు చెప్పవద్దని ఒత్తిడి చేస్తారు.",
        "ఏ 'RBI వెరిఫికేషన్' లేదా 'బెయిల్' ఖాతాకు డబ్బు పంపకండి—వెంటనే కాల్ కట్ చేసి 1930 కు కాల్ చేయండి.",
      ],
    },
    {
      id: "phishing-links",
      title: "ఫిషింగ్ లింక్‌లు మరియు నకిలీ కరెంట్ బిల్లు",
      badge: "చాలా సాధారణం",
      color: "amber",
      bullets: [
        "డొమైన్‌ను జాగ్రత్తగా తనిఖీ చేయండి: ప్రభుత్వ మరియు యుటిలిటీ సైట్‌లు .gov.in లేదా అధికారిక యాప్‌లను ఉపయోగిస్తాయి, .top, .xyz లేదా bit.ly లింక్‌లను కాదు.",
        "మీరు ఆలోచించకుండా డబ్బు చెల్లించేలా మోసగాళ్లు నకిలీ అత్యవసర పరిస్థితి ('ఈ రాత్రి కనెక్షన్ కట్') సృష్టిస్తారు.",
        "డబ్బు అందుకోవడానికి ఎప్పుడూ UPI PIN నమోదు చేయాల్సిన అవసరం లేదు—PIN కేవలం డబ్బు పంపడానికి మాత్రమే.",
      ],
    },
    {
      id: "malicious-apks",
      title: "ప్రమాదకరమైన APK ఫైళ్లు (చలాన్, KYC, ఆహ్వానం)",
      badge: "డివైస్ హ్యాక్ ప్రమాదం",
      color: "indigo",
      bullets: [
        "WhatsApp లేదా Telegram లో వచ్చే .apk ఫైళ్లను ('RTO_Challan.apk', 'Wedding_Card.apk') ఎప్పుడూ ఇన్‌స్టాల్ చేయవద్దు.",
        "కేవలం అధికారిక Google Play Store లేదా Apple App Store నుండి మాత్రమే యాప్‌లను డౌన్‌లోడ్ చేయండి.",
        "పొరపాటున తెలియని APK ఇన్‌స్టాల్ చేస్తే, వెంటనే Wi-Fi/మొబైల్ డేటా ఆఫ్ చేసి, యాప్ అన్‌ఇన్‌స్టాల్ చేసి 1930 కు కాల్ చేయండి.",
      ],
    },
  ],
};

export function getLocalizedScamGuides(lang = "en") {
  return LOCALIZED_SCAM_GUIDES[lang] || LOCALIZED_SCAM_GUIDES.en;
}
