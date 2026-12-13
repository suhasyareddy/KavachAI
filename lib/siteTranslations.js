export const SITE_TRANSLATIONS = {
  en: {
    navAbout: "About & Guide",
    translate: {
      btnLabel: "Translate Text",
      translatingLabel: "Translating...",
      showOriginalLabel: "Show Original",
      translatedBadge: "Translated",
    },
    resultExtra: {
      evasionTitle: "Evasion & Security Signals Caught",
      urlTitle: "URL Redirect & Destination Inspection",
      ocrTitle: "Text Read From Screenshot",
      audioTitle: "Audio Transcript",
      sosBoxTitle: "Emergency Family WhatsApp SOS",
      sosFallbackLabel: "Open WhatsApp Fallback Link",
      callTitle: "Telecom & Caller Verification",
      callRegion: "Country / Region",
      callCarrier: "Carrier",
      callType: "Number Type",
      callStatus: "Validation",
      callReports: "Community Reports",
      validLabel: "Valid Telecom Number",
      invalidLabel: "Invalid / Fake Number",
      reportsSuffix: "report(s) on KavachAI",
      bankSmsTitle: "Indian Banking SMS & TRAI DLT Verification",
      bankHeaderLabel: "SMS Sender Header / ID",
      bankIssuerLabel: "Matched Bank / Issuer",
      bankDltRuleLabel: "TRAI DLT Rule Status",
      bankUpiTrapLabel: "UPI Collect / PIN Trap",
      officialDltBadge: "Official 6-Char TRAI DLT Header",
      mobileSenderBadge: "10-Digit Mobile (High-Risk Red Flag)",
      unverifiedHeaderBadge: "Unverified / Non-Bank Sender",
      dltValidText: "Matches registered Indian banking DLT format",
      dltMobileFlagText: "Banks NEVER send OTPs from 10-digit mobile numbers",
      upiTrapDetectedText: "Trap Detected",
      upiTrapNoneText: "No UPI collect trap cues found",
    },
    dashboardExtra: {
      allAlerts: "All Alerts",
      topChannel: "Top Channel",
      sqliteSubtitle: "Anonymized Community Statistics",
      databaseTitle: "Logged Scam Activity",
      scansSuffix: "logged scans",
      liveSummaryPrefix: "Weekly Threat Growth",
      savedPrefix: "Citizen Savings Protected",
    },
    learnExtra: {
      scenarioWord: "Scenario",
      ofWord: "of",
      fromWord: "From",
      scoreWord: "Score",
      openPortalBtn: "Open Official Portal",
      call1930Btn: "Call 1930 Now",
      quizScenarios: [
        {
          id: 1,
          channel: "WhatsApp Message",
          sender: "+91 98210-XX412 (Unknown)",
          message:
            "Dear Consumer, Your BESCOM electricity supply will be disconnected tonight at 9:30 PM due to pending bill update. Call Officer Ramesh immediately: 98210-XX412 or pay at http://bescom-fastpay.xyz",
          answer: "SCAM",
          explanation:
            "SCAM! BESCOM never threatens same-night disconnection from a personal mobile number or uses .xyz links. Always use bescom.co.in or official apps.",
        },
        {
          id: 2,
          channel: "Official SMS Header",
          sender: "AD-HDFCBK-S",
          message:
            "INR 1,250.00 debited from A/c **4821 via UPI on 05-Dec-26. Info: Swiggy Order. If not done by you, call 1800-202-6161 or visit hdfcbank.com.",
          answer: "SAFE",
          explanation:
            "SAFE! There is no strange payment link, no request for OTP or UPI PIN, and it lists the real toll-free customer care number.",
        },
        {
          id: 3,
          channel: "WhatsApp File Attachment",
          sender: "Unknown Wedding Group",
          message:
            "Namaskara! You are warmly invited to our family wedding. Please open the digital card attached: Marriage_Invitation_2026.apk (4.8 MB)",
          answer: "SCAM",
          explanation:
            "SCAM! Wedding cards are photos or PDFs — NEVER .apk files! Installing an .apk lets thieves steal bank OTPs from your phone.",
        },
        {
          id: 4,
          channel: "Skype / WhatsApp Video Call",
          sender: "Inspector Vikram (Fake CBI)",
          message:
            "Your Aadhaar was used in a money-laundering parcel to Taiwan. Stay on this video call for Digital Arrest verification and transfer ₹50,000 to RBI Safe Custody Account.",
          answer: "SCAM",
          explanation:
            "SCAM! Police, CBI, and RBI NEVER arrest anyone on video call or ask you to send money to prove innocence.",
        },
        {
          id: 5,
          channel: "UPI App Screen",
          sender: "Online Buyer",
          message:
            "I am sending you ₹5,000 for your used sofa. Just enter your UPI PIN on this request popup to receive the money into your bank account!",
          answer: "SCAM",
          explanation:
            "SCAM! You NEVER enter a UPI PIN to RECEIVE money. Entering your PIN sends money OUT of your bank account.",
        },
      ],
      officialPortals: [
        {
          name: "National Cybercrime Reporting Portal",
          url: "https://cybercrime.gov.in",
          description:
            "Official Government of India website to report financial fraud, digital arrest scams, and online threats.",
          badge: "MHA Official",
        },
        {
          name: "Sanchar Saathi — Chakshu",
          url: "https://sancharsaathi.gov.in/sfc/",
          description:
            "Report suspicious fraud calls, SMS, and WhatsApp numbers directly to the telecom department.",
          badge: "DoT Official",
        },
        {
          name: "National Cyber Helpline 1930",
          url: "tel:1930",
          description:
            "24x7 toll-free helpline. Calling within the first hour helps freeze stolen bank money.",
          badge: "Emergency Call",
        },
      ],
    },
    voiceGuideAbout:
      "Welcome to the KavachAI Easy Access Guide. You do not need to install any app. Paste a message, upload a photo, or tap the speaker button for voice help in your language.",
    scrollHero: {
      shortAppDesc:
        "Your free safety helper for fake links, suspicious screenshots, scam calls, and Digital Arrest traps — simple, fast, and available in English, Kannada, Hindi, and Telugu.",
      beginBriefing: "See how it works +",
      startScan: "Check a message now ↓",
      scrollToEnter: "Scroll down to learn more",
      openScanner: "Open Scanner +",
      chaptersLabel: "Quick Guide ▾",
      mapTitle: "Five simple ways KavachAI keeps you safe",
      warpText: "Loading easy scam guide",
      nodes: [
        { t: "Check Links", s: "Spot fake payment & bill websites" },
        { t: "Fake Arrests", s: "Handle scary police/CBI video calls" },
        { t: "Unsafe Apps", s: "Check .apk files before installing" },
        { t: "Alert Family", s: "Warn a trusted relative in 1 tap" },
        { t: "Learn & Practice", s: "Simple scam drills for elders" },
      ],
      menu: [
        ["5 Safety Tools", 0.27],
        ["How to Use App", 0.67],
        ["Steps & Guidelines", 0.8],
        ["App Safety Check", 0.93],
      ],
      chapter1: {
        eyebrow: "How to Use This App",
        title: "Simple steps to check any suspicious message",
        body: "Copy and paste any SMS or WhatsApp text, or upload a screenshot or call recording. Tap Analyze Now, see the red, yellow, or green safety card, and tap Listen Out Loud so Veer reads it to you calmly.",
      },
      chapter2: {
        eyebrow: "Steps & Guidelines",
        title: "Easy guide for elders and first-time users",
        body: "Not sure where to tap or how to add KavachAI to your phone screen? Open our plain-language step-by-step guide made for everyone.",
        buttonLabel: "Steps & Guidelines to Use This App",
      },
      chapter3: {
        eyebrow: "App Safety Check",
        title: "Check an app before you install it",
        body: "Never install .apk files sent on WhatsApp. Check any app name or file here first to see if it tries to read your bank OTPs.",
        buttonLabel: "Start a free scan +",
      },
      arrestTypes: [
        {
          title: "1. Fake Police / CBI Video Call",
          desc: "A caller in fake uniform on video says your Aadhaar or phone is linked to a crime case and tells you not to cut the call.",
        },
        {
          title: "2. Courier / Customs Parcel Scare",
          desc: "A voice message or caller claims a parcel in your name has illegal items and pressures you to stay secret from your family.",
        },
        {
          title: "3. Fake 'Safe Account' Money Demand",
          desc: "Scammers ask you to transfer savings for 'court or RBI checking' — real police or courts never ask for money on a call.",
        },
      ],
    },
    about: {
      badge: "About, History & Easy Access Guide",
      title: "Why KavachAI Exists & How Anyone Can Use It Easily",
      subtitle:
        "A free, simple, no-install Panic-Shield built so citizens, parents, and seniors never face scammers alone.",
      listenBtn: "🔊 Read This Guide Aloud",
      stopListenBtn: "⏹ Stop Veer",
      ctaScanner: "Open Scam Scanner",
      ctaSos: "Open Scam SOS",
      storyBadge: "Origin Story",
      storyTitle: "Why We Built This (The Story)",
      storyBody:
        "Born as a community-focused AI & Cybersecurity initiative in Karnataka, KavachAI was created to protect everyday citizens and elders from the rapid rise of Digital Arrest video-call scams, fake CBI and police notices, TinyURL phishing links, and malicious .apk files that slip past regular phone spam filters.",
      whatBadge: "Simple Panic-Shield Helper",
      whatTitle: "What This App Is All About",
      whatBody:
        "KavachAI is a free, no-install, multilingual 'Panic-Shield' designed specifically for the scary moment when someone is shouting or pressuring you on a call or WhatsApp — giving you clear answers in seconds without technical jargon.",
      layersTitle: "How It Works (4-Layer Protection)",
      layersSubtitle: "Four simple safety layers working together in the background:",
      layers: [
        {
          num: "01",
          title: "Complete Message & App Check",
          desc: "Checks suspicious messages, reveals where hidden short links really go, reads screenshots, listens to voice notes, and checks if an app file is safe—without installing anything on your phone.",
        },
        {
          num: "02",
          title: "Smart Scam & Pressure Detector",
          desc: "Spots hidden scam patterns and psychological tricks—like fake police threats, false urgency, and scare tactics—before you panic or pay.",
        },
        {
          num: "03",
          title: "Veer — Your Voice Helper",
          desc: "Veer speaks calm, clear warnings and next steps aloud in English, Kannada, Hindi, or Telugu so you never have to strain to read small text.",
        },
        {
          num: "04",
          title: "Live Scam SOS Mode",
          desc: "Guides you through a quick 4-question call check, sends an instant WhatsApp emergency alert to your trusted family member, and gives you a 1-tap button to call the 1930 cyber helpline.",
        },
      ],
      easyBadge: "For Elders & Low-Tech Users",
      easyTitle: "How to Access & Use Easily (4 Simple Steps)",
      easySubtitle:
        "No technical skills or downloads needed. Follow these 4 easy steps on any phone:",
      easySteps: [
        {
          step: "Step 1",
          title: "No App Install Needed",
          desc: "Open the website link directly in Chrome or your WhatsApp browser on any Android phone or iPhone — no Play Store download and no mandatory login needed.",
        },
        {
          step: "Step 2",
          title: "Add to Home Screen (2 Taps)",
          desc: "Tap your browser menu (⋮ in Chrome or Share in Safari) and tap 'Add to Home Screen'. KavachAI now sits on your phone screen like a one-tap SOS button.",
        },
        {
          step: "Step 3",
          title: "Can't Type? Upload or Listen",
          desc: "Simply take a screenshot and upload the picture, or tap the speaker icon / Veer — Your Voice Helper at the bottom right to hear everything read aloud in Kannada, Hindi, Telugu, or English.",
        },
        {
          step: "Step 4",
          title: "Emergency Panic Shortcut",
          desc: "Save just one trusted family member's name and WhatsApp number in Scam SOS. Whenever a High-Risk scam is spotted or you tap SOS, your family gets an instant emergency rescue message.",
        },
      ],
    },
    scannerTabs: {
      digital_arrest: "DIGITAL ARREST",
      cybercrime_attack: "CYBERCRIME ATTACK",
      spam_call: "SPAM / FRAUD CALL",
      bank_otp: "BANK ALERT / FAKE OTP",
    },
    emergencyInputs: {
      spamValidationRequired:
        "Please enter the caller's phone number or call script before analyzing.",
      digital_arrest: {
        label: "Digital Arrest Call / Fake Police Notice Check",
        helper:
          "Describe what the caller claiming to be CBI, Police, Customs, ED, or FedEx is telling you on call or video.",
        placeholder:
          "Example: CBI officer claiming courier has drugs and demanding video call on Skype right now...",
        sampleBtn: "Try Digital Arrest Sample",
      },
      cybercrime_attack: {
        label: "Cybercrime Attack / Phishing / Hack Alert Check",
        helper:
          "Paste the threatening message, spoofed login alert, ransomware warning, or suspicious download prompt.",
        placeholder:
          "Example: Unusual login on your account, download security-fix.apk or verify password immediately...",
        sampleBtn: "Try Cyber Attack Sample",
      },
      spam_call: {
        phoneLabel: "Suspicious Caller Phone Number",
        phonePlaceholder: "e.g., +91 98450-11223 or unknown international number",
        scriptLabel: "What Did the Caller or IVR Recording Say?",
        helper:
          "Enter both the phone number and what the caller or automated voice claimed (SIM block, courier, KYC, prize).",
        placeholder:
          "Example: Automated caller claiming my SIM will be disconnected in 2 hours and telling me to press 9...",
        sampleBtn: "Try Spam Call Sample",
      },
      bank_otp: {
        label: "Bank Alert / Fake OTP / UPI Collect Message Check",
        senderLabel: "SMS Sender Header or Number",
        senderPlaceholder: "e.g., AD-HDFCBK, VM-SBIINB, or +91 98450-11223",
        helper:
          "Enter who sent the SMS (6-letter bank header like AD-HDFCBK or a mobile number) and paste the alert text.",
        placeholder:
          "Example: Approve UPI collect request or share OTP to cancel debit of Rs 49,999 from your SBI account...",
        sampleBtn: "Try Fake OTP Sample",
        genuineSampleBtn: "Try Real Bank DLT Sample",
      },
    },
    govtActions: {
      badge: "Official Government Helpline & Reporting Card",
      categories: {
        digital_arrest: {
          title: "Digital Arrest Emergency Actions (Hang Up Immediately)",
          subtitle:
            "Police, CBI, Customs, and ED never interrogate or arrest via video calls. Disconnect now and report officially:",
        },
        cybercrime_attack: {
          title: "Official Cybercrime Incident Reporting Channels",
          subtitle:
            "Report online fraud, hacking, extortion, or malicious apps immediately on official national and state portals:",
        },
        spam_call: {
          title: "Report Fraud Caller & Protect Your Number",
          subtitle:
            "Report suspected scam callers directly to the Department of Telecommunications (Chakshu) or call 1930 if money was lost:",
        },
        bank_otp: {
          title: "Bank / UPI Fraud Emergency — Freeze Funds Fast",
          subtitle:
            "Report unauthorized debits within the Golden Hour to freeze stolen funds, and escalate unresolved bank issues via RBI portals:",
        },
      },
      buttons: {
        call1930: "Call 1930 Now",
        call1930IfMoneyLost: "Call 1930 (If Money Was Lost)",
        call1930Freeze: "Call 1930 Immediately (Freeze Funds)",
        cybercrimePortal: "Report at cybercrime.gov.in",
        karnatakaCyberPortal: "Karnataka Police Cyber Portal",
        sancharSaathi: "Report on DoT Sanchar Saathi Chakshu",
        rbi14448: "RBI Helpline 14448",
        rbiSachet: "RBI Sachet Portal",
        rbiCms: "RBI CMS Complaint Portal",
      },
    },
    darkwebScannerExtra: {
      checkEmailMode: "Check Email Exposure",
      checkPasswordMode: "Check Password Safety",
      passwordLabel: "Password to check privately against known data breaches",
      passwordPlaceholder: "Enter any password to verify (only first 5 SHA-1 characters checked)",
      passwordPrivacyNote:
        "Zero-Knowledge Privacy: Your password is hashed locally with SHA-1 in Python and only the first 5 characters are sent to the free HIBP k-Anonymity API. Your real password never leaves.",
      invalidPassword: "Please enter a password to check against known breaches.",
    },
    darkwebResultExtra: {
      passwordTitle: "Password Breach Check (k-Anonymity)",
      passwordCountLabel: "Times Found in Breaches",
      passwordCleanStatus: "Found 0 times in known public password breaches.",
      passwordExposedHeader: "Password Privacy Check",
      sha1PrefixLabel: "SHA-1 Prefix Checked",
    },
  },
  kn: {
    navAbout: "ಮಾಹಿತಿ ಮತ್ತು ಮಾರ್ಗದರ್ಶಿ",
    translate: {
      btnLabel: "ಪಠ್ಯ ಅನುವಾದಿಸಿ",
      translatingLabel: "ಅನುವಾದಿಸಲಾಗುತ್ತಿದೆ...",
      showOriginalLabel: "ಮೂಲ ಪಠ್ಯ ತೋರಿಸಿ",
      translatedBadge: "ಅನುವಾದಿತ",
    },
    resultExtra: {
      evasionTitle: "ಪತ್ತೆಯಾದ ತಪ್ಪಿಸಿಕೊಳ್ಳುವಿಕೆ ಮತ್ತು ಭದ್ರತಾ ಸಂಕೇತಗಳು",
      urlTitle: "URL ರೀಡೈರೆಕ್ಟ್ ಮತ್ತು ತಾಣದ ಪರಿಶೀಲನೆ",
      ocrTitle: "ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ನಿಂದ ಓದಿದ ಪಠ್ಯ",
      audioTitle: "ಆಡಿಯೋ ಪ್ರತಿಲೇಖನ",
      sosBoxTitle: "ತುರ್ತು ಕುಟುಂಬ WhatsApp SOS",
      sosFallbackLabel: "WhatsApp ಫಾಲ್‌ಬ್ಯಾಕ್ ಲಿಂಕ್ ತೆರೆಯಿರಿ",
      callTitle: "ಟೆಲಿಕಾಂ ಮತ್ತು ಕರೆ ಸಂಖ್ಯೆ ಪರಿಶೀಲನೆ",
      callRegion: "ದೇಶ / ಪ್ರದೇಶ",
      callCarrier: "ಕ್ಯಾರಿಯರ್",
      callType: "ಸಂಖ್ಯೆ ಪ್ರಕಾರ",
      callStatus: "ಸಿಂಧುತ್ವ",
      callReports: "ಸಮುದಾಯ ವರದಿಗಳು",
      validLabel: "ಮಾನ್ಯ ಟೆಲಿಕಾಂ ಸಂಖ್ಯೆ",
      invalidLabel: "ಅಮಾನ್ಯ / ನಕಲಿ ಸಂಖ್ಯೆ",
      reportsSuffix: "ಕವಚ್ AI ವರದಿಗಳು",
      bankSmsTitle: "ಭಾರತೀಯ ಬ್ಯಾಂಕ್ SMS ಮತ್ತು TRAI DLT ಪರಿಶೀಲನೆ",
      bankHeaderLabel: "SMS ಕಳುಹಿಸಿದವರ ಹೆಡರ್ / ಸಂಖ್ಯೆ",
      bankIssuerLabel: "ಗುರುತಿಸಿದ ಬ್ಯಾಂಕ್",
      bankDltRuleLabel: "TRAI DLT ನಿಯಮ ಸ್ಥಿತಿ",
      bankUpiTrapLabel: "UPI ಕಲೆಕ್ಟ್ / PIN ಬಲೆ",
      officialDltBadge: "ಅಧಿಕೃತ 6-ಅಕ್ಷರ TRAI DLT ಹೆಡರ್",
      mobileSenderBadge: "10-ಅಂಕಿಯ ಮೊಬೈಲ್ (ಹೆಚ್ಚಿನ ಅಪಾಯ)",
      unverifiedHeaderBadge: "ಪರಿಶೀಲಿಸದ / ನಕಲಿ ಹೆಡರ್",
      dltValidText: "ಅಧಿಕೃತ ಭಾರತೀಯ ಬ್ಯಾಂಕ್ DLT ಸ್ವರೂಪಕ್ಕೆ ಹೊಂದುತ್ತದೆ",
      dltMobileFlagText: "ಬ್ಯಾಂಕ್‌ಗಳು ಎಂದಿಗೂ 10-ಅಂಕಿಯ ಮೊಬೈಲ್ ಸಂಖ್ಯೆಯಿಂದ OTP ಕಳುಹಿಸುವುದಿಲ್ಲ",
      upiTrapDetectedText: "ವಂಚನೆ ಬಲೆ ಪತ್ತೆಯಾಗಿದೆ",
      upiTrapNoneText: "ಯಾವುದೇ UPI ಕಲೆಕ್ಟ್ ಬಲೆ ಕಂಡುಬಂದಿಲ್ಲ",
    },
    dashboardExtra: {
      allAlerts: "ಎಲ್ಲಾ ಎಚ್ಚರಿಕೆಗಳು",
      topChannel: "ಪ್ರಮುಖ ಮಾಧ್ಯಮ",
      sqliteSubtitle: "ಅನಾಮಧೇಯ ಸಮುದಾಯ ಅಂಕಿಅಂಶಗಳು",
      databaseTitle: "ದಾಖಲಾದ ವಂಚನೆ ಚಟುವಟಿಕೆ",
      scansSuffix: "ದಾಖಲಾದ ಸ್ಕ್ಯಾನ್‌ಗಳು",
      liveSummaryPrefix: "ವಾರದ ವಂಚನೆ ಬೆಳವಣಿಗೆ",
      savedPrefix: "ನಾಗರಿಕರ ಉಳಿತಾಯ ರಕ್ಷಣೆ",
    },
    learnExtra: {
      scenarioWord: "ಸನ್ನಿವೇಶ",
      ofWord: "ರಲ್ಲಿ",
      fromWord: "ಇಂದ",
      scoreWord: "ಅಂಕ",
      openPortalBtn: "ಅಧಿಕೃತ ಪೋರ್ಟಲ್ ತೆರೆಯಿರಿ",
      call1930Btn: "ಈಗಲೇ 1930 ಗೆ ಕರೆ ಮಾಡಿ",
      quizScenarios: [
        {
          id: 1,
          channel: "WhatsApp ಸಂದೇಶ",
          sender: "+91 98210-XX412 (ಅಪರಿಚಿತ)",
          message:
            "ಪ್ರಿಯ ಗ್ರಾಹಕರೇ, ಬಿಲ್ ಬಾಕಿ ಇರುವುದರಿಂದ ಇಂದು ರಾತ್ರಿ 9:30 ಕ್ಕೆ ನಿಮ್ಮ BESCOM ವಿದ್ಯುತ್ ಕಡಿತಗೊಳ್ಳಲಿದೆ. ತಕ್ಷಣ ಅಧಿಕಾರಿ ರಮೇಶ್ 98210-XX412 ಗೆ ಕರೆ ಮಾಡಿ ಅಥವಾ http://bescom-fastpay.xyz ನಲ್ಲಿ ಪಾವತಿಸಿ",
          answer: "SCAM",
          explanation:
            "ವಂಚನೆ! BESCOM ಎಂದಿಗೂ ವೈಯಕ್ತಿಕ ಮೊಬೈಲ್ ಸಂಖ್ಯೆಯಿಂದ ಅಥವಾ .xyz ಲಿಂಕ್‌ನಿಂದ ಬೆದರಿಕೆ ಹಾಕುವುದಿಲ್ಲ. ಯಾವಾಗಲೂ bescom.co.in ಬಳಸಿ.",
        },
        {
          id: 2,
          channel: "ಅಧಿಕೃತ SMS",
          sender: "AD-HDFCBK-S",
          message:
            "INR 1,250.00 debited from A/c **4821 via UPI on 05-Dec-26. Info: Swiggy Order. If not done by you, call 1800-202-6161 or visit hdfcbank.com.",
          answer: "SAFE",
          explanation:
            "ಸುರಕ್ಷಿತ! ಇದರಲ್ಲಿ ಯಾವುದೇ ಅನುಮಾನಾಸ್ಪದ ಲಿಂಕ್ ಇಲ್ಲ, OTP ಅಥವಾ UPI PIN ಕೇಳಿಲ್ಲ ಮತ್ತು ಅಧಿಕೃತ ಟೋಲ್-ಫ್ರೀ ಸಂಖ್ಯೆ ಇದೆ.",
        },
        {
          id: 3,
          channel: "WhatsApp ಫೈಲ್",
          sender: "ಅಪರಿಚಿತ ಮದುವೆ ಗುಂಪು",
          message:
            "ನಮಸ್ಕಾರ! ನಮ್ಮ ಕುಟುಂಬದ ಮದುವೆಗೆ ತಮಗೆ ಪ್ರೀತಿಯ ಆಮಂತ್ರಣ. ಡಿಜಿಟಲ್ ಕಾರ್ಡ್ ನೋಡಲು ತೆರೆಯಿರಿ: Marriage_Invitation_2026.apk (4.8 MB)",
          answer: "SCAM",
          explanation:
            "ವಂಚನೆ! ಮದುವೆ ಕಾರ್ಡ್‌ಗಳು ಫೋಟೋ ಅಥವಾ PDF ಆಗಿರುತ್ತವೆ — ಎಂದಿಗೂ .apk ಫೈಲ್ ಅಲ್ಲ! .apk ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಿದರೆ ಬ್ಯಾಂಕ್ OTP ಕದಿಯಲ್ಪಡುತ್ತದೆ.",
        },
        {
          id: 4,
          channel: "Skype / WhatsApp ವೀಡಿಯೋ ಕರೆ",
          sender: "ಇನ್‌ಸ್ಪೆಕ್ಟರ್ ವಿಕ್ರಮ್ (ನಕಲಿ CBI)",
          message:
            "ನಿಮ್ಮ ಆಧಾರ್ ತೈವಾನ್‌ಗೆ ಕಳುಹಿಸಿದ ಅಕ್ರಮ ಪಾರ್ಸೆಲ್‌ನಲ್ಲಿ ಬಳಕೆಯಾಗಿದೆ. ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ಪರಿಶೀಲನೆಗೆ ವೀಡಿಯೋ ಕರೆಯಲ್ಲಿಯೇ ಇರಿ ಮತ್ತು RBI ಸೇಫ್ ಕಸ್ಟಡಿ ಖಾತೆಗೆ ₹50,000 ಕಳುಹಿಸಿ.",
          answer: "SCAM",
          explanation:
            "ವಂಚನೆ! ಪೊಲೀಸ್, CBI ಅಥವಾ RBI ಎಂದಿಗೂ ವೀಡಿಯೋ ಕರೆಯಲ್ಲಿ ಬಂಧನ ಮಾಡುವುದಿಲ್ಲ ಅಥವಾ ಹಣ ಕಳುಹಿಸಲು ಕೇಳುವುದಿಲ್ಲ.",
        },
        {
          id: 5,
          channel: "UPI ಆ್ಯಪ್ ಪರದೆ",
          sender: "ಆನ್‌ಲೈನ್ ಖರೀದಿದಾರ",
          message:
            "ನಿಮ್ಮ ಹಳೆಯ ಸೋಫಾಕ್ಕಾಗಿ ನಾನು ₹5,000 ಕಳುಹಿಸುತ್ತಿದ್ದೇನೆ. ನಿಮ್ಮ ಖಾತೆಗೆ ಹಣ ಬರಲು ಈ ಪಾಪ್-ಅಪ್‌ನಲ್ಲಿ ನಿಮ್ಮ UPI PIN ನಮೂದಿಸಿ!",
          answer: "SCAM",
          explanation:
            "ವಂಚನೆ! ಹಣ ಸ್ವೀಕರಿಸಲು ಎಂದಿಗೂ UPI PIN ಹಾಕಬೇಕಾಗಿಲ್ಲ. PIN ಹಾಕಿದರೆ ನಿಮ್ಮ ಖಾತೆಯಿಂದ ಹಣ ಕಡಿತವಾಗುತ್ತದೆ.",
        },
      ],
      officialPortals: [
        {
          name: "ರಾಷ್ಟ್ರೀಯ ಸೈಬರ್ ಅಪರಾಧ ವರದಿ ಪೋರ್ಟಲ್",
          url: "https://cybercrime.gov.in",
          description:
            "ಹಣಕಾಸು ವಂಚನೆ, ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ಮತ್ತು ಆನ್‌ಲೈನ್ ಬೆದರಿಕೆಗಳನ್ನು ದೂರು ನೀಡಲು ಭಾರತ ಸರ್ಕಾರದ ಅಧಿಕೃತ ಜಾಲತಾಣ.",
          badge: "MHA ಅಧಿಕೃತ",
        },
        {
          name: "ಸಂಚಾರ್ ಸಾಥಿ — ಚಕ್ಷು",
          url: "https://sancharsaathi.gov.in/sfc/",
          description:
            "ಅನುಮಾನಾಸ್ಪದ ವಂಚನೆ ಕರೆಗಳು, SMS ಮತ್ತು WhatsApp ಸಂಖ್ಯೆಗಳನ್ನು ದೂರಸಂಪರ್ಕ ಇಲಾಖೆಗೆ ವರದಿ ಮಾಡಿ.",
          badge: "DoT ಅಧಿಕೃತ",
        },
        {
          name: "ರಾಷ್ಟ್ರೀಯ ಸೈಬರ್ ಸಹಾಯವಾಣಿ 1930",
          url: "tel:1930",
          description:
            "24x7 ಉಚಿತ ಸಹಾಯವಾಣಿ. ಮೊದಲ ಗಂಟೆಯಲ್ಲೇ ಕರೆ ಮಾಡಿದರೆ ಕಳೆದುಹೋದ ಹಣವನ್ನು ತಡೆಯಲು ಸಹಾಯವಾಗುತ್ತದೆ.",
          badge: "ತುರ್ತು ಕರೆ",
        },
      ],
    },
    voiceGuideAbout:
      "ಕವಚ್ AI ಸುಲಭ ಬಳಕೆ ಮಾರ್ಗದರ್ಶಿಗೆ ಸ್ವಾಗತ. ಯಾವುದೇ ಆ್ಯಪ್ ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಬೇಕಾಗಿಲ್ಲ. ಸಂದೇಶ ಅಂಟಿಸಿ, ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಅಥವಾ ಕನ್ನಡದಲ್ಲಿ ಧ್ವನಿ ಸಹಾಯಕ್ಕಾಗಿ ಸ್ಪೀಕರ್ ಬಟನ್ ಒತ್ತಿ.",
    scrollHero: {
      shortAppDesc:
        "ನಕಲಿ ಲಿಂಕ್‌ಗಳು, ಅನುಮಾನಾಸ್ಪದ ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ಗಳು, ವಂಚನೆ ಕರೆಗಳು ಮತ್ತು ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ಬಲೆಗಳಿಂದ ರಕ್ಷಿಸುವ ನಿಮ್ಮ ಉಚಿತ ಸಹಾಯಕ — ಕನ್ನಡ, ಇಂಗ್ಲಿಷ್, ಹಿಂದಿ ಮತ್ತು ತೆಲುಗಿನಲ್ಲಿ ಲಭ್ಯ.",
      beginBriefing: "ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ ನೋಡಿ +",
      startScan: "ಈಗಲೇ ಸಂದೇಶ ಪರೀಕ್ಷಿಸಿ ↓",
      scrollToEnter: "ಹೆಚ್ಚು ತಿಳಿಯಲು ಕೆಳಗೆ ಸ್ಕ್ರಾಲ್ ಮಾಡಿ",
      openScanner: "ಸ್ಕ್ಯಾನರ್ ತೆರೆಯಿರಿ +",
      chaptersLabel: "ತ್ವರಿತ ಮಾರ್ಗದರ್ಶಿ ▾",
      mapTitle: "ಕವಚ್ AI ನಿಮ್ಮನ್ನು ಸುರಕ್ಷಿತವಾಗಿಡುವ 5 ಸುಲಭ ವಿಧಾನಗಳು",
      warpText: "ಸುಲಭ ವಂಚನೆ ಮಾರ್ಗದರ್ಶಿ ಲೋಡ್ ಆಗುತ್ತಿದೆ",
      nodes: [
        { t: "ಲಿಂಕ್ ಪರಿಶೀಲನೆ", s: "ನಕಲಿ ಪಾವತಿ ಮತ್ತು ಬಿಲ್ ಸೈಟ್ ಪತ್ತೆ" },
        { t: "ನಕಲಿ ಬಂಧನ ಕರೆ", s: "ಪೊಲೀಸ್/CBI ವೀಡಿಯೋ ಬೆದರಿಕೆ ತಡೆಯಿರಿ" },
        { t: "ಅಪಾಯಕಾರಿ ಆ್ಯಪ್", s: "ಇನ್‌ಸ್ಟಾಲ್ ಮುನ್ನ .apk ಫೈಲ್ ಪರೀಕ್ಷೆ" },
        { t: "ಕುಟುಂಬಕ್ಕೆ ಎಚ್ಚರಿಕೆ", s: "1 ಟ್ಯಾಪ್‌ನಲ್ಲಿ ಕುಟುಂಬಕ್ಕೆ ತುರ್ತು ಸಂದೇಶ" },
        { t: "ಕಲಿಕೆ ಮತ್ತು ಅಭ್ಯಾಸ", s: "ಹಿರಿಯರಿಗಾಗಿ ಸರಳ ವಂಚನೆ ಪಾಠಗಳು" },
      ],
      menu: [
        ["5 ಸುರಕ್ಷತಾ ಸಾಧನಗಳು", 0.27],
        ["ಬಳಸುವ ವಿಧಾನ", 0.67],
        ["ನಿಯಮಗಳು ಮತ್ತು ಹಂತಗಳು", 0.8],
        ["ಆ್ಯಪ್ ಸುರಕ್ಷತೆ", 0.93],
      ],
      chapter1: {
        eyebrow: "ಈ ಆ್ಯಪ್ ಬಳಸುವ ವಿಧಾನ",
        title: "ಯಾವುದೇ ಸಂದೇಶ ಪರೀಕ್ಷಿಸಲು 3 ಸುಲಭ ಹಂತಗಳು",
        body: "ಅನುಮಾನಾಸ್ಪದ SMS ಅಥವಾ WhatsApp ಸಂದೇಶವನ್ನು ಕಾಪಿ-ಪೇಸ್ಟ್ ಮಾಡಿ, ಅಥವಾ ಸ್ಕ್ರೀನ್‌ಶಾಟ್/ಕರೆ ಆಡಿಯೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ. 'ಈಗಲೇ ವಿಶ್ಲೇಷಿಸಿ' ಒತ್ತಿ ಮತ್ತು ವೀರ್ ಧ್ವನಿಯಲ್ಲಿ ಶಾಂತ ಸಲಹೆ ಕೇಳಿ.",
      },
      chapter2: {
        eyebrow: "ಹಂತಗಳು ಮತ್ತು ಮಾರ್ಗದರ್ಶನ",
        title: "ಹಿರಿಯರು ಮತ್ತು ಎಲ್ಲರಿಗೂ ಸರಳ ಬಳಕೆ ಮಾರ್ಗದರ್ಶಿ",
        body: "ಎಲ್ಲಿ ಒತ್ತಬೇಕು ಅಥವಾ ಫೋನ್ ಮುಖಪುಟಕ್ಕೆ ಹೇಗೆ ಸೇರಿಸಬೇಕು ಎಂದು ತಿಳಿಯದಿದ್ದರೆ, ಸರಳ ಭಾಷೆಯ ಹಂತ-ಹಂತದ ಮಾರ್ಗದರ್ಶಿಯನ್ನು ತೆರೆಯಿರಿ.",
        buttonLabel: "ಆ್ಯಪ್ ಬಳಸುವ ಹಂತಗಳು ಮತ್ತು ಮಾರ್ಗದರ್ಶಿ",
      },
      chapter3: {
        eyebrow: "ಆ್ಯಪ್ ಸುರಕ್ಷತೆ ಪರೀಕ್ಷೆ",
        title: "ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡುವ ಮುನ್ನ ಆ್ಯಪ್ ಪರೀಕ್ಷಿಸಿ",
        body: "WhatsApp ನಲ್ಲಿ ಬರುವ .apk ಫೈಲ್‌ಗಳನ್ನು ಎಂದಿಗೂ ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಬೇಡಿ. ನಿಮ್ಮ ಬ್ಯಾಂಕ್ OTP ಕದಿಯುತ್ತದೆಯೇ ಎಂದು ಇಲ್ಲಿ ಮೊದಲು ಪರೀಕ್ಷಿಸಿ.",
        buttonLabel: "ಉಚಿತ ಪರೀಕ್ಷೆ ಪ್ರಾರಂಭಿಸಿ +",
      },
      arrestTypes: [
        {
          title: "1. ನಕಲಿ ಪೊಲೀಸ್ / CBI ವೀಡಿಯೋ ಕರೆ",
          desc: "ನಕಲಿ ಸಮವಸ್ತ್ರ ಧರಿಸಿದ ವ್ಯಕ್ತಿ ವೀಡಿಯೋ ಕರೆಯಲ್ಲಿ ನಿಮ್ಮ ಆಧಾರ್ ಅಪರಾಧ ಪ್ರಕರಣದಲ್ಲಿದೆ ಎಂದು ಹೆದರಿಸಿ ಕರೆ ಕತ್ತರಿಸದಂತೆ ತಡೆಯುತ್ತಾನೆ.",
        },
        {
          title: "2. ನಕಲಿ ಕೊರಿಯರ್ / ಕಸ್ಟಮ್ಸ್ ಪಾರ್ಸೆಲ್ ಭಯ",
          desc: "ನಿಮ್ಮ ಹೆಸರಿನ ಪಾರ್ಸೆಲ್‌ನಲ್ಲಿ ಅಕ್ರಮ ವಸ್ತು ಇದೆ ಎಂದು ಹೇಳಿ ಕುಟುಂಬದವರಿಗೆ ತಿಳಿಸದಂತೆ ರಹಸ್ಯವಾಗಿಡಲು ಒತ್ತಡ ಹಾಕುತ್ತಾರೆ.",
        },
        {
          title: "3. ನಕಲಿ 'ಪರಿಶೀಲನೆ ಖಾತೆ' ಹಣದ ಬೇಡಿಕೆ",
          desc: "ನ್ಯಾಯಾಲಯ ಅಥವಾ RBI ಪರಿಶೀಲನೆಗಾಗಿ ಹಣ ಕಳುಹಿಸಲು ಹೇಳುತ್ತಾರೆ — ನಿಜವಾದ ಪೊಲೀಸರು ಎಂದಿಗೂ ಕರೆಯಲ್ಲಿ ಹಣ ಕೇಳುವುದಿಲ್ಲ.",
        },
      ],
    },
    about: {
      badge: "ಮಾಹಿತಿ, ಇತಿಹಾಸ ಮತ್ತು ಸುಲಭ ಬಳಕೆ ಮಾರ್ಗದರ್ಶಿ",
      title: "ಕವಚ್ AI ಏಕೆ ನಿರ್ಮಿಸಲಾಯಿತು ಮತ್ತು ಇದನ್ನು ಸುಲಭವಾಗಿ ಬಳಸುವುದು ಹೇಗೆ",
      subtitle:
        "ನಾಗರಿಕರು, ಪೋಷಕರು ಮತ್ತು ಹಿರಿಯರು ವಂಚಕರ ಎದುರು ಒಂಟಿಯಾಗದಿರಲು ನಿರ್ಮಿಸಲಾದ ಉಚಿತ, ಆ್ಯಪ್-ರಹಿತ ಪ್ಯಾನಿಕ್-ಶೀಲ್ಡ್.",
      listenBtn: "🔊 ಈ ಮಾರ್ಗದರ್ಶಿಯನ್ನು ಕೇಳಿ",
      stopListenBtn: "⏹ ಧ್ವನಿ ನಿಲ್ಲಿಸಿ",
      ctaScanner: "ಸ್ಕ್ಯಾನರ್ ತೆರೆಯಿರಿ",
      ctaSos: "Scam SOS ತೆರೆಯಿರಿ",
      storyBadge: "ನಮ್ಮ ಕಥೆ",
      storyTitle: "ನಾವು ಇದನ್ನು ಏಕೆ ನಿರ್ಮಿಸಿದ್ದೇವೆ (ಇತಿಹಾಸ)",
      storyBody:
        "ಕರ್ನಾಟಕದಲ್ಲಿ ಸಮುದಾಯ ಕೇಂದ್ರಿತ AI ಮತ್ತು ಸೈಬರ್ ಸುರಕ್ಷತಾ ಉಪಕ್ರಮವಾಗಿ ಜನಿಸಿದ ಕವಚ್ AI, ಸಾಮಾನ್ಯ ಫೋನ್ ಸ್ಪ್ಯಾಮ್ ಫಿಲ್ಟರ್‌ಗಳನ್ನು ತಪ್ಪಿಸಿಕೊಳ್ಳುವ ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ವೀಡಿಯೋ ಕರೆಗಳು, ನಕಲಿ CBI/ಪೊಲೀಸ್ ನೋಟಿಸ್‌ಗಳು, TinyURL ಫಿಶಿಂಗ್ ಲಿಂಕ್‌ಗಳು ಮತ್ತು ಅಪಾಯಕಾರಿ .apk ಫೈಲ್‌ಗಳಿಂದ ನಾಗರಿಕರು ಮತ್ತು ಹಿರಿಯರನ್ನು ರಕ್ಷಿಸಲು ರೂಪಿಸಲಾಗಿದೆ.",
      whatBadge: "ಸರಳ ಸುರಕ್ಷತಾ ಸಹಾಯಕ",
      whatTitle: "ಈ ಆ್ಯಪ್ ಏನು ಮಾಡುತ್ತದೆ?",
      whatBody:
        "ಕವಚ್ AI ಒಂದು ಉಚಿತ, ಆ್ಯಪ್-ಇನ್‌ಸ್ಟಾಲ್ ಇಲ್ಲದ, ಬಹುಭಾಷಾ 'ಪ್ಯಾನಿಕ್-ಶೀಲ್ಡ್' ಆಗಿದ್ದು, ಕರೆ ಅಥವಾ WhatsApp ನಲ್ಲಿ ವಂಚಕರು ಭಯಪಡಿಸುವ ಆ ಕ್ಷಣದಲ್ಲಿಯೇ ಸರಳ ಭಾಷೆಯಲ್ಲಿ ಸ್ಪಷ್ಟ ಉತ್ತರ ನೀಡುತ್ತದೆ.",
      layersTitle: "ಇದು ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ (4-ಹಂತದ ರಕ್ಷಣೆ)",
      layersSubtitle: "ನಿಮ್ಮನ್ನು ರಕ್ಷಿಸಲು ಹಿನ್ನೆಲೆಯಲ್ಲಿ ಒಟ್ಟಿಗೆ ಕೆಲಸ ಮಾಡುವ 4 ಸುರಕ್ಷತಾ ಪದರಗಳು:",
      layers: [
        {
          num: "01",
          title: "ಸಂಪೂರ್ಣ ಸಂದೇಶ ಮತ್ತು ಆ್ಯಪ್ ತಪಾಸಣೆ",
          desc: "ಅನುಮಾನಾಸ್ಪದ ಸಂದೇಶಗಳನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ, ಗುಪ್ತ ಶಾರ್ಟ್ ಲಿಂಕ್‌ಗಳು ನಿಜವಾಗಿ ಎಲ್ಲಿಗೆ ಹೋಗುತ್ತವೆ ಎಂದು ತೋರಿಸುತ್ತದೆ, ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ಗಳನ್ನು ಓದುತ್ತದೆ, ಧ್ವನಿ ಸಂದೇಶಗಳನ್ನು ಕೇಳುತ್ತದೆ ಮತ್ತು ನಿಮ್ಮ ಫೋನ್‌ನಲ್ಲಿ ಏನನ್ನೂ ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡದೆಯೇ ಆ್ಯಪ್ ಫೈಲ್ ಸುರಕ್ಷಿತವಾಗಿದೆಯೇ ಎಂದು ಪರಿಶೀಲಿಸುತ್ತದೆ.",
        },
        {
          num: "02",
          title: "ಸ್ಮಾರ್ಟ್ ವಂಚನೆ ಮತ್ತು ಒತ್ತಡ ಪತ್ತೆದಾರ",
          desc: "ನೀವು ಭಯಪಡುವ ಅಥವಾ ಹಣ ಕಳುಹಿಸುವ ಮೊದಲೇ ನಕಲಿ ಪೊಲೀಸ್ ಬೆದರಿಕೆಗಳು, ಸುಳ್ಳು ತುರ್ತು ಮತ್ತು ಹೆದರಿಸುವ ತಂತ್ರಗಳಂತಹ ಗುಪ್ತ ವಂಚನೆ ಮಾದರಿಗಳನ್ನು ಗುರುತಿಸುತ್ತದೆ.",
        },
        {
          num: "03",
          title: "ವೀರ್ — ನಿಮ್ಮ ಧ್ವನಿ ಸಹಾಯಕ",
          desc: "ಸಣ್ಣ ಅಕ್ಷರಗಳನ್ನು ಓದಲು ಕಷ್ಟವಾಗದಂತೆ ವೀರ್ ಇಂಗ್ಲಿಷ್, ಕನ್ನಡ, ಹಿಂದಿ ಅಥವಾ ತೆಲುಗು ಭಾಷೆಯಲ್ಲಿ ಶಾಂತ, ಸ್ಪಷ್ಟ ಎಚ್ಚರಿಕೆಗಳು ಮತ್ತು ಮುಂದಿನ ಹಂತಗಳನ್ನು ಗಟ್ಟಿಯಾಗಿ ಹೇಳುತ್ತಾನೆ.",
        },
        {
          num: "04",
          title: "ಲೈವ್ Scam SOS ಮೋಡ್",
          desc: "4-ಪ್ರಶ್ನೆಗಳ ತ್ವರಿತ ಕರೆ ಪರೀಕ್ಷೆಯ ಮೂಲಕ ಮಾರ್ಗದರ್ಶನ ನೀಡುತ್ತದೆ, ನಿಮ್ಮ ನಂಬಿಕಸ್ತ ಕುಟುಂಬ ಸದಸ್ಯರಿಗೆ ತಕ್ಷಣ WhatsApp ತುರ್ತು ಎಚ್ಚರಿಕೆ ಕಳುಹಿಸುತ್ತದೆ ಮತ್ತು 1930 ಸೈಬರ್ ಸಹಾಯವಾಣಿಗೆ ಕರೆ ಮಾಡಲು 1-ಟ್ಯಾಪ್ ಬಟನ್ ನೀಡುತ್ತದೆ.",
        },
      ],
      easyBadge: "ಹಿರಿಯರು ಮತ್ತು ಎಲ್ಲರಿಗೂ",
      easyTitle: "ಸುಲಭವಾಗಿ ಪ್ರವೇಶಿಸುವುದು ಮತ್ತು ಬಳಸುವುದು ಹೇಗೆ (4 ಸರಳ ಹಂತಗಳು)",
      easySubtitle:
        "ಯಾವುದೇ ತಾಂತ್ರಿಕ ಜ್ಞಾನ ಅಥವಾ ಡೌನ್‌ಲೋಡ್ ಅಗತ್ಯವಿಲ್ಲ. ಯಾವುದೇ ಫೋನ್‌ನಲ್ಲಿ ಈ 4 ಹಂತಗಳನ್ನು ಅನುಸರಿಸಿ:",
      easySteps: [
        {
          step: "ಹಂತ 1",
          title: "ಯಾವುದೇ ಆ್ಯಪ್ ಇನ್‌ಸ್ಟಾಲ್ ಬೇಕಾಗಿಲ್ಲ",
          desc: "ಯಾವುದೇ Android ಅಥವಾ iPhone ನಲ್ಲಿ Chrome ಅಥವಾ WhatsApp ಬ್ರೌಸರ್‌ನಲ್ಲಿ ನೇರವಾಗಿ ವೆಬ್‌ಸೈಟ್ ಲಿಂಕ್ ತೆರೆಯಿರಿ — Play Store ಡೌನ್‌ಲೋಡ್ ಅಥವಾ ಲಾಗಿನ್ ಕಡ್ಡಾಯವಿಲ್ಲ.",
        },
        {
          step: "ಹಂತ 2",
          title: "ಹೋಮ್ ಸ್ಕ್ರೀನ್‌ಗೆ ಸೇರಿಸಿ (2 ಟ್ಯಾಪ್)",
          desc: "ಬ್ರೌಸರ್ ಮೆನು (Chrome ನಲ್ಲಿ ⋮ ಅಥವಾ Safari ನಲ್ಲಿ Share) ಒತ್ತಿ 'Add to Home Screen' ಆಯ್ಕೆಮಾಡಿ. ಈಗ ಇದು ನಿಮ್ಮ ಫೋನ್‌ನಲ್ಲಿ ಒನ್-ಟ್ಯಾಪ್ SOS ಬಟನ್‌ನಂತೆ ಇರುತ್ತದೆ.",
        },
        {
          step: "ಹಂತ 3",
          title: "ಟೈಪ್ ಮಾಡಲು ಕಷ್ಟವೇ? ಫೋಟೋ ಹಾಕಿ ಅಥವಾ ಕೇಳಿ",
          desc: "ಸಂದೇಶದ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ತೆಗೆದು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ, ಅಥವಾ ಕೆಳಗಿರುವ ವೀರ್ — ನಿಮ್ಮ ಧ್ವನಿ ಸಹಾಯಕ ಬಟನ್ ಒತ್ತಿದರೆ ಕನ್ನಡ, ಹಿಂದಿ, ತೆಲುಗು ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಎಲ್ಲವನ್ನೂ ಓದಿ ಹೇಳುತ್ತದೆ.",
        },
        {
          step: "ಹಂತ 4",
          title: "ತುರ್ತು ರಕ್ಷಣಾ ಶಾರ್ಟ್‌ಕಟ್",
          desc: "Scam SOS ನಲ್ಲಿ ಒಬ್ಬ ನಂಬಿಕಸ್ತ ಕುಟುಂಬ ಸದಸ್ಯರ ಹೆಸರು ಮತ್ತು WhatsApp ಸಂಖ್ಯೆ ಉಳಿಸಿ. ಅಪಾಯ ಕಂಡಾಗಲೆಲ್ಲಾ ಕುಟುಂಬಕ್ಕೆ ತಕ್ಷಣ ತುರ್ತು ಸಂದೇಶ ಹೋಗುತ್ತದೆ.",
        },
      ],
    },
    scannerTabs: {
      digital_arrest: "ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್",
      cybercrime_attack: "ಸೈಬರ್ ಅಪರಾಧ ದಾಳಿ",
      spam_call: "ಸ್ಪ್ಯಾಮ್ / ವಂಚನೆ ಕರೆ",
      bank_otp: "ಬ್ಯಾಂಕ್ ಎಚ್ಚರಿಕೆ / ನಕಲಿ OTP",
    },
    emergencyInputs: {
      spamValidationRequired:
        "ಪರಿಶೀಲಿಸುವ ಮೊದಲು ದಯವಿಟ್ಟು ಕರೆ ಮಾಡಿದವರ ಸಂಖ್ಯೆ ಅಥವಾ ಕರೆಯಲ್ಲಿ ಹೇಳಿದ ವಿವರವನ್ನು ನಮೂದಿಸಿ.",
      digital_arrest: {
        label: "ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ಕರೆ / ನಕಲಿ ಪೊಲೀಸ್ ನೋಟಿಸ್ ತಪಾಸಣೆ",
        helper:
          "CBI, ಪೊಲೀಸ್, ಕಸ್ಟಮ್ಸ್ ಅಥವಾ ಕೊರಿಯರ್ ಹೆಸರಿನಲ್ಲಿ ವೀಡಿಯೊ ಕರೆ ಮಾಡಿದವರು ಏನು ಹೇಳುತ್ತಿದ್ದಾರೆ ಎಂದು ಬರೆಯಿರಿ.",
        placeholder:
          "ಉದಾಹರಣೆ: ಕೊರಿಯರ್‌ನಲ್ಲಿ ಡ್ರಗ್ಸ್ ಇದೆ ಎಂದು CBI ಅಧಿಕಾರಿ ಹೆಸರಿನಲ್ಲಿ ವೀಡಿಯೊ ಕರೆ ಮಾಡುತ್ತಿದ್ದಾರೆ...",
        sampleBtn: "ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ಮಾದರಿ ನೋಡಿ",
      },
      cybercrime_attack: {
        label: "ಸೈಬರ್ ಅಪರಾಧ ದಾಳಿ / ಫಿಶಿಂಗ್ / ಹ್ಯಾಕ್ ಎಚ್ಚರಿಕೆ ತಪಾಸಣೆ",
        helper:
          "ಬೆದರಿಕೆ ಸಂದೇಶ, ನಕಲಿ ಲಾಗಿನ್ ಎಚ್ಚರಿಕೆ ಅಥವಾ ಅನುಮಾನಾಸ್ಪದ ಡೌನ್‌ಲೋಡ್ ಲಿಂಕ್ ಅನ್ನು ಇಲ್ಲಿ ಅಂಟಿಸಿ.",
        placeholder:
          "ಉದಾಹರಣೆ: ನಿಮ್ಮ ಖಾತೆ ಹ್ಯಾಕ್ ಆಗಿದೆ, ತಕ್ಷಣ security-fix.apk ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಿ ಅಥವಾ ಪಾಸ್‌ವರ್ಡ್ ಪರಿಶೀಲಿಸಿ...",
        sampleBtn: "ಸೈಬರ್ ದಾಳಿ ಮಾದರಿ ನೋಡಿ",
      },
      spam_call: {
        phoneLabel: "ಸಂಶಯಾಸ್ಪದ ಕರೆ ಮಾಡಿದವರ ಫೋನ್ ಸಂಖ್ಯೆ",
        phonePlaceholder: "ಉದಾ: +91 98450-11223 ಅಥವಾ ಅಪರಿಚಿತ ಸಂಖ್ಯೆ",
        scriptLabel: "ಕರೆ ಮಾಡಿದವರು ಅಥವಾ ರೆಕಾರ್ಡೆಡ್ ಧ್ವನಿ ಏನು ಹೇಳಿತು?",
        helper:
          "ಕರೆ ಬಂದ ಫೋನ್ ಸಂಖ್ಯೆ ಮತ್ತು ಕರೆಯಲ್ಲಿ SIM ಬ್ಲಾಕ್, ಕೊರಿಯರ್ ಅಥವಾ KYC ಬಗ್ಗೆ ಏನು ಹೇಳಿದರು ಎಂದು ನಮೂದಿಸಿ.",
        placeholder:
          "ಉದಾಹರಣೆ: 2 ಗಂಟೆಯಲ್ಲಿ ನಿಮ್ಮ SIM ಬ್ಲಾಕ್ ಆಗುತ್ತದೆ, 9 ಒತ್ತಿ ಎಂದು ಆಟೋಮೇಟೆಡ್ ಕರೆ ಬಂದಿದೆ...",
        sampleBtn: "ಸ್ಪ್ಯಾಮ್ ಕರೆ ಮಾದರಿ ನೋಡಿ",
      },
      bank_otp: {
        label: "ಬ್ಯಾಂಕ್ ಎಚ್ಚರಿಕೆ / ನಕಲಿ OTP / UPI ತಪಾಸಣೆ",
        senderLabel: "SMS ಕಳುಹಿಸಿದವರ ಹೆಡರ್ ಅಥವಾ ಸಂಖ್ಯೆ",
        senderPlaceholder: "ಉದಾ: AD-HDFCBK, VM-SBIINB, ಅಥವಾ +91 98450-11223",
        helper:
          "SMS ಕಳುಹಿಸಿದವರ ಹೆಡರ್ (AD-HDFCBK ನಂತಹ 6-ಅಕ್ಷರದ ಬ್ಯಾಂಕ್ ಹೆಡರ್ ಅಥವಾ ಫೋನ್ ಸಂಖ್ಯೆ) ಮತ್ತು ಸಂದೇಶವನ್ನು ನಮೂದಿಸಿ.",
        placeholder:
          "ಉದಾಹರಣೆ: Rs 49,999 ಕಡಿತ ರದ್ದುಗೊಳಿಸಲು UPI request ಅನುಮೋದಿಸಿ ಅಥವಾ 6-ಅಂಕಿಯ OTP ಹಂಚಿಕೊಳ್ಳಿ...",
        sampleBtn: "ನಕಲಿ OTP ಮಾದರಿ ನೋಡಿ",
        genuineSampleBtn: "ನಿಜವಾದ ಬ್ಯಾಂಕ್ DLT ಮಾದರಿ ನೋಡಿ",
      },
    },
    govtActions: {
      badge: "ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಸಹಾಯವಾಣಿ ಮತ್ತು ದೂರು ಪೋರ್ಟಲ್",
      categories: {
        digital_arrest: {
          title: "ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ತುರ್ತು ಕ್ರಮ (ತಕ್ಷಣ ಕರೆ ಕಡಿತಗೊಳಿಸಿ)",
          subtitle:
            "ಪೊಲೀಸರು, CBI ಅಥವಾ ED ಎಂದಿಗೂ ವೀಡಿಯೊ ಕರೆಯಲ್ಲಿ ಬಂಧನ ಮಾಡುವುದಿಲ್ಲ. ತಕ್ಷಣ ಕರೆ ನಿಲ್ಲಿಸಿ ಅಧಿಕೃತವಾಗಿ ದೂರು ನೀಡಿ:",
        },
        cybercrime_attack: {
          title: "ಅಧಿಕೃತ ಸೈಬರ್ ಅಪರಾಧ ದೂರು ತಾಣಗಳು",
          subtitle:
            "ಆನ್‌ಲೈನ್ ವಂಚನೆ, ಹ್ಯಾಕಿಂಗ್ ಅಥವಾ ಅಪಾಯಕಾರಿ ಆ್ಯಪ್‌ಗಳ ಬಗ್ಗೆ ತಕ್ಷಣ ರಾಷ್ಟ್ರೀಯ ಮತ್ತು ರಾಜ್ಯ ಪೋರ್ಟಲ್‌ಗಳಲ್ಲಿ ದೂರು ನೀಡಿ:",
        },
        spam_call: {
          title: "ವಂಚನೆ ಕರೆ ಸಂಖ್ಯೆಯನ್ನು ವರದಿ ಮಾಡಿ",
          subtitle:
            "ಅನುಮಾನಾಸ್ಪದ ಕರೆ ಸಂಖ್ಯೆಯನ್ನು DoT ಸಂಚಾರ್ ಸಾಥಿ ಚಕ್ಷು ನಲ್ಲಿ ವರದಿ ಮಾಡಿ; ಹಣ ಕಳೆದುಕೊಂಡಿದ್ದರೆ ತಕ್ಷಣ 1930 ಗೆ ಕರೆ ಮಾಡಿ:",
        },
        bank_otp: {
          title: "ಬ್ಯಾಂಕ್ / UPI ವಂಚನೆ ತುರ್ತು ಕ್ರಮ — ಹಣ ತಕ್ಷಣ ತಡೆಹಿಡಿಯಿರಿ",
          subtitle:
            "ಹಣ ಕಡಿತವಾದ ತಕ್ಷಣ 1930 ಗೆ ಕರೆ ಮಾಡಿ ಹಣ ಫ್ರೀಜ್ ಮಾಡಿಸಿ ಮತ್ತು RBI ಸಹಾಯವಾಣಿ ಹಾಗೂ ಪೋರ್ಟಲ್ ಬಳಸಿ:",
        },
      },
      buttons: {
        call1930: "ತಕ್ಷಣ 1930 ಗೆ ಕರೆ ಮಾಡಿ",
        call1930IfMoneyLost: "ಹಣ ಕಳೆದುಕೊಂಡರೆ 1930 ಗೆ ಕರೆ ಮಾಡಿ",
        call1930Freeze: "ಹಣ ಫ್ರೀಜ್ ಮಾಡಲು ತಕ್ಷಣ 1930 ಗೆ ಕರೆ ಮಾಡಿ",
        cybercrimePortal: "cybercrime.gov.in ನಲ್ಲಿ ದೂರು ನೀಡಿ",
        karnatakaCyberPortal: "ಕರ್ನಾಟಕ ಪೊಲೀಸ್ ಸೈಬರ್ ಪೋರ್ಟಲ್",
        sancharSaathi: "DoT ಸಂಚಾರ್ ಸಾಥಿ ಚಕ್ಷು ನಲ್ಲಿ ವರದಿ ಮಾಡಿ",
        rbi14448: "RBI ಸಹಾಯವಾಣಿ 14448",
        rbiSachet: "RBI ಸಚೇತ್ ಪೋರ್ಟಲ್",
        rbiCms: "RBI CMS ದೂರು ಪೋರ್ಟಲ್",
      },
    },
    darkwebScannerExtra: {
      checkEmailMode: "ಇಮೇಲ್ ಸೋರಿಕೆ ತಪಾಸಣೆ",
      checkPasswordMode: "ಪಾಸ್‌ವರ್ಡ್ ಸುರಕ್ಷತೆ ತಪಾಸಣೆ",
      passwordLabel: "ತಿಳಿದಿರುವ ಡೇಟಾ ಸೋರಿಕೆಗಳಲ್ಲಿ ಪರೀಕ್ಷಿಸಲು ಪಾಸ್‌ವರ್ಡ್",
      passwordPlaceholder: "ಪರೀಕ್ಷಿಸಲು ಪಾಸ್‌ವರ್ಡ್ ನಮೂದಿಸಿ (ಮೊದಲ 5 SHA-1 ಅಕ್ಷರಗಳನ್ನು ಮಾತ್ರ ಕಳುಹಿಸಲಾಗುತ್ತದೆ)",
      passwordPrivacyNote:
        "ಸಂಪೂರ್ಣ ಗೌಪ್ಯತೆ: ನಿಮ್ಮ ಪಾಸ್‌ವರ್ಡ್ ಅನ್ನು ಸ್ಥಳೀಯವಾಗಿ SHA-1 ಮಾಡಲಾಗುತ್ತದೆ ಮತ್ತು ಮೊದಲ 5 ಅಕ್ಷರಗಳನ್ನು ಮಾತ್ರ HIBP k-Anonymity API ಗೆ ಕಳುಹಿಸಲಾಗುತ್ತದೆ.",
      invalidPassword: "ದಯವಿಟ್ಟು ಪರೀಕ್ಷಿಸಲು ಪಾಸ್‌ವರ್ಡ್ ನಮೂದಿಸಿ.",
    },
    darkwebResultExtra: {
      passwordTitle: "ಪಾಸ್‌ವರ್ಡ್ ಸೋರಿಕೆ ವರದಿ (k-Anonymity)",
      passwordCountLabel: "ಸೋರಿಕೆಗಳಲ್ಲಿ ಕಂಡುಬಂದ ಸಂಖ್ಯೆ",
      passwordCleanStatus: "ತಿಳಿದಿರುವ ಪಾಸ್‌ವರ್ಡ್ ಸೋರಿಕೆಗಳಲ್ಲಿ 0 ಬಾರಿ ಕಂಡುಬಂದಿದೆ.",
      passwordExposedHeader: "ಪಾಸ್‌ವರ್ಡ್ ಗೌಪ್ಯತಾ ತಪಾಸಣೆ",
      sha1PrefixLabel: "ಪರೀಕ್ಷಿಸಿದ SHA-1 ಪ್ರಿಫಿಕ್ಸ್",
    },
  },
  hi: {
    navAbout: "परिचय और गाइड",
    translate: {
      btnLabel: "टेक्स्ट अनुवाद करें",
      translatingLabel: "अनुवाद हो रहा है...",
      showOriginalLabel: "मूल टेक्स्ट देखें",
      translatedBadge: "अनुवादित",
    },
    resultExtra: {
      evasionTitle: "पकड़े गए चकमा और सुरक्षा संकेत",
      urlTitle: "URL रीडायरेक्ट और वेबसाइट जांच",
      ocrTitle: "स्क्रीनशॉट से पढ़ा गया टेक्स्ट",
      audioTitle: "ऑडियो ट्रांसक्रिप्ट",
      sosBoxTitle: "आपातकालीन परिवार WhatsApp SOS",
      sosFallbackLabel: "WhatsApp फ़ॉलबैक लिंक खोलें",
      callTitle: "टेलीकॉम और कॉलर सत्यापन",
      callRegion: "देश / क्षेत्र",
      callCarrier: "नेटवर्क / कैरियर",
      callType: "नंबर प्रकार",
      callStatus: "सत्यापन स्थिति",
      callReports: "सामुदायिक रिपोर्ट",
      validLabel: "मान्य टेलीकॉम नंबर",
      invalidLabel: "अमान्य / फर्जी नंबर",
      reportsSuffix: "कवच AI रिपोर्ट",
      bankSmsTitle: "भारतीय बैंक SMS और TRAI DLT सत्यापन",
      bankHeaderLabel: "SMS भेजने वाला हेडर / नंबर",
      bankIssuerLabel: "पहचाना गया बैंक",
      bankDltRuleLabel: "TRAI DLT नियम स्थिति",
      bankUpiTrapLabel: "UPI कलेक्ट / PIN जाल",
      officialDltBadge: "आधिकारिक 6-अक्षर TRAI DLT हेडर",
      mobileSenderBadge: "10-अंकीय मोबाइल नंबर (उच्च जोखिम)",
      unverifiedHeaderBadge: "असत्यापित / गैर-बैंक हेडर",
      dltValidText: "पंजीकृत भारतीय बैंक DLT प्रारूप से मेल खाता है",
      dltMobileFlagText: "बैंक कभी भी 10-अंकीय मोबाइल नंबर से OTP नहीं भेजते",
      upiTrapDetectedText: "ठगी जाल पकड़ा गया",
      upiTrapNoneText: "कोई UPI कलेक्ट जाल नहीं मिला",
    },
    dashboardExtra: {
      allAlerts: "सभी अलर्ट",
      topChannel: "मुख्य माध्यम",
      sqliteSubtitle: "अनाम सामुदायिक आंकड़े",
      databaseTitle: "दर्ज स्कैम गतिविधि",
      scansSuffix: "दर्ज स्कैन",
      liveSummaryPrefix: "साप्ताहिक खतरा वृद्धि",
      savedPrefix: "नागरिकों की बचत सुरक्षित",
    },
    learnExtra: {
      scenarioWord: "स्थिति",
      ofWord: "में से",
      fromWord: "प्रेषक",
      scoreWord: "स्कोर",
      openPortalBtn: "आधिकारिक पोर्टल खोलें",
      call1930Btn: "अभी 1930 पर कॉल करें",
      quizScenarios: [
        {
          id: 1,
          channel: "WhatsApp संदेश",
          sender: "+91 98210-XX412 (अनजान)",
          message:
            "प्रिय उपभोक्ता, बिल अपडेट न होने के कारण आज रात 9:30 बजे आपकी BESCOM बिजली काट दी जाएगी। तुरंत अधिकारी रमेश 98210-XX412 पर कॉल करें या http://bescom-fastpay.xyz पर भुगतान करें",
          answer: "SCAM",
          explanation:
            "स्कैम! बिजली विभाग कभी निजी मोबाइल नंबर या .xyz लिंक से रात को बिजली काटने की धमकी नहीं देता। हमेशा आधिकारिक वेबसाइट इस्तेमाल करें।",
        },
        {
          id: 2,
          channel: "आधिकारिक SMS",
          sender: "AD-HDFCBK-S",
          message:
            "INR 1,250.00 debited from A/c **4821 via UPI on 05-Dec-26. Info: Swiggy Order. If not done by you, call 1800-202-6161 or visit hdfcbank.com.",
          answer: "SAFE",
          explanation:
            "सुरक्षित! इसमें कोई संदिग्ध लिंक नहीं है, कोई OTP या UPI PIN नहीं मांगा गया है और बैंक का सही टोल-फ्री नंबर दिया गया है।",
        },
        {
          id: 3,
          channel: "WhatsApp फाइल",
          sender: "अनजान शादी ग्रुप",
          message:
            "नमस्ते! हमारे परिवार की शादी में आपका स्वागत है। डिजिटल कार्ड देखने के लिए इसे खोलें: Marriage_Invitation_2026.apk (4.8 MB)",
          answer: "SCAM",
          explanation:
            "स्कैम! शादी का कार्ड फोटो या PDF होता है — कभी .apk फाइल नहीं! .apk इंस्टॉल करने से ठग आपके बैंक के OTP चुरा सकते हैं।",
        },
        {
          id: 4,
          channel: "Skype / WhatsApp वीडियो कॉल",
          sender: "इंस्पेक्टर विक्रम (नकली CBI)",
          message:
            "आपके आधार का इस्तेमाल ताइवान भेजे गए अवैध पार्सल में हुआ है। डिजिटल अरेस्ट जांच के लिए वीडियो कॉल पर बने रहें और RBI सेफ कस्टडी खाते में ₹50,000 भेजें।",
          answer: "SCAM",
          explanation:
            "स्कैम! असली पुलिस, CBI या RBI कभी भी वीडियो कॉल पर गिरफ्तारी नहीं करते और न ही पैसे भेजने को कहते हैं।",
        },
        {
          id: 5,
          channel: "UPI ऐप स्क्रीन",
          sender: "ऑनलाइन खरीदार",
          message:
            "मैं आपके पुराने सोफे के ₹5,000 भेज रहा हूँ। पैसे पाने के लिए बस इस पॉप-अप में अपना UPI PIN दर्ज करें!",
          answer: "SCAM",
          explanation:
            "स्कैम! पैसे प्राप्त करने के लिए कभी भी UPI PIN नहीं डालना होता। PIN डालने से पैसे आपके खाते से कट जाते हैं।",
        },
      ],
      officialPortals: [
        {
          name: "राष्ट्रीय साइबर अपराध रिपोर्टिंग पोर्टल",
          url: "https://cybercrime.gov.in",
          description:
            "ऑनलाइन ठगी, डिजिटल अरेस्ट और साइबर धमकी की शिकायत दर्ज करने के लिए भारत सरकार का आधिकारिक पोर्टल।",
          badge: "MHA आधिकारिक",
        },
        {
          name: "संचार साथी — चक्षु",
          url: "https://sancharsaathi.gov.in/sfc/",
          description:
            "संदिग्ध धोखाधड़ी कॉल, SMS और WhatsApp नंबरों की रिपोर्ट सीधे दूरसंचार विभाग को करें।",
          badge: "DoT आधिकारिक",
        },
        {
          name: "राष्ट्रीय साइबर हेल्पलाइन 1930",
          url: "tel:1930",
          description:
            "24x7 निःशुल्क हेल्पलाइन। ठगी के पहले घंटे में कॉल करने से पैसे फ्रीज़ करने में मदद मिलती है।",
          badge: "आपातकालीन कॉल",
        },
      ],
    },
    voiceGuideAbout:
      "कवच AI आसान उपयोग गाइड में आपका स्वागत है। कोई ऐप इंस्टॉल करने की ज़रूरत नहीं है। कोई भी संदेश पेस्ट करें, फोटो अपलोड करें या हिंदी में सुनने के लिए स्पीकर बटन दबाएं।",
    scrollHero: {
      shortAppDesc:
        "नकली लिंक, संदिग्ध स्क्रीनशॉट, स्कैम कॉल और डिजिटल अरेस्ट जाल से बचाने वाला आपका निःशुल्क सुरक्षा सहायक — हिन्दी, अंग्रेज़ी, कन्नड़ और तेलुगु में उपलब्ध।",
      beginBriefing: "जानें यह कैसे काम करता है +",
      startScan: "अभी संदेश जांचें ↓",
      scrollToEnter: "आगे देखने के लिए स्क्रॉल करें",
      openScanner: "स्कैनर खोलें +",
      chaptersLabel: "त्वरित गाइड ▾",
      mapTitle: "कवच AI आपको सुरक्षित रखने के 5 आसान तरीके",
      warpText: "आसान सुरक्षा गाइड लोड हो रहा है",
      nodes: [
        { t: "लिंक जांचें", s: "नकली पेमेंट और बिल साइट पहचानें" },
        { t: "नकली गिरफ्तारी", s: "डराने वाले पुलिस/CBI कॉल से बचें" },
        { t: "खतरनाक ऐप", s: "इंस्टॉल से पहले .apk फाइल जांचें" },
        { t: "परिवार को अलर्ट", s: "1 टैप में परिवार को आपात संदेश" },
        { t: "सीखें और अभ्यास", s: "बुजुर्गों के लिए सरल सुरक्षा पाठ" },
      ],
      menu: [
        ["5 सुरक्षा उपकरण", 0.27],
        ["ऐप कैसे चलाएं", 0.67],
        ["नियम और कदम", 0.8],
        ["ऐप सुरक्षा जांच", 0.93],
      ],
      chapter1: {
        eyebrow: "इस ऐप का उपयोग कैसे करें",
        title: "किसी भी संदेश को जांचने के 3 आसान कदम",
        body: "किसी भी SMS या WhatsApp संदेश को कॉपी-पेस्ट करें, या स्क्रीनशॉट/कॉल रिकॉर्डिंग डालें। 'अभी जांचें' दबाएं और वीर की शांत आवाज़ में सुरक्षा सलाह सुनें।",
      },
      chapter2: {
        eyebrow: "कदम और दिशानिर्देश",
        title: "बुजुर्गों और नए उपयोगकर्ताओं के लिए आसान गाइड",
        body: "समझ नहीं आ रहा कि शुरुआत कैसे करें या फ़ोन स्क्रीन पर कैसे जोड़ें? हर किसी के लिए सरल भाषा में बनी गाइड देखें।",
        buttonLabel: "ऐप उपयोग के कदम और दिशानिर्देश",
      },
      chapter3: {
        eyebrow: "ऐप सुरक्षा जांच",
        title: "इंस्टॉल करने से पहले ऐप की जांच करें",
        body: "WhatsApp पर आई कोई भी .apk फाइल इंस्टॉल न करें। पहले यहाँ जांचें कि कहीं वह आपके बैंक OTP तो नहीं चुराती।",
        buttonLabel: "निःशुल्क स्कैन शुरू करें +",
      },
      arrestTypes: [
        {
          title: "1. नकली पुलिस / CBI वीडियो कॉल",
          desc: "नकली वर्दी में कॉलर वीडियो पर कहता है कि आपका आधार अपराध में फंसा है और फोन न काटने की धमकी देता है।",
        },
        {
          title: "2. पार्सल / कस्टम डर का जाल",
          desc: "कॉलर दावा करता है कि आपके नाम के पार्सल में अवैध सामान मिला है और परिवार को न बताने का दबाव डालता है।",
        },
        {
          title: "3. नकली 'सेफ अकाउंट' पैसे की मांग",
          desc: "ठग 'कोर्ट या RBI जांच' के नाम पर पैसे भेजने को कहते हैं — असली पुलिस या जज कभी कॉल पर पैसे नहीं मांगते।",
        },
      ],
    },
    about: {
      badge: "परिचय, इतिहास और आसान उपयोग गाइड",
      title: "हमने कवच AI क्यों बनाया और इसे आसानी से कैसे इस्तेमाल करें",
      subtitle:
        "एक निःशुल्क, बिना इंस्टॉल वाला पैनिक-शील्ड ताकि कोई भी नागरिक या बुजुर्ग ठगों के सामने अकेला न पड़े।",
      listenBtn: "🔊 यह गाइड जोर से सुनें",
      stopListenBtn: "⏹ आवाज़ रोकें",
      ctaScanner: "स्कैनर खोलें",
      ctaSos: "Scam SOS खोलें",
      storyBadge: "शुरुआत की कहानी",
      storyTitle: "हमने इसे क्यों बनाया (इतिहास)",
      storyBody:
        "कर्नाटक में एक समुदाय-केंद्रित AI और साइबर सुरक्षा पहल के रूप में जन्मे कवच AI को आम नागरिकों और बुजुर्गों को डिजिटल अरेस्ट वीडियो कॉल, नकली CBI/पुलिस नोटिस, TinyURL फ़िशिंग लिंक और खतरनाक .apk फाइलों से बचाने के लिए बनाया गया है जो सामान्य स्पैम फ़िल्टर से बच निकलती हैं।",
      whatBadge: "सरल सुरक्षा और बचाव साथी",
      whatTitle: "यह ऐप क्या है?",
      whatBody:
        "कवच AI एक निःशुल्क, बिना इंस्टॉल वाला बहुभाषी 'पैनिक-शील्ड' है, जिसे खास उस डरावने पल के लिए बनाया गया है जब कोई ठग कॉल या WhatsApp पर आप पर दबाव बना रहा हो।",
      layersTitle: "यह कैसे काम करता है (4-स्तरीय सुरक्षा)",
      layersSubtitle: "आपकी सुरक्षा के लिए एक साथ काम करने वाली 4 सरल परतें:",
      layers: [
        {
          num: "01",
          title: "पूरा संदेश और ऐप जांच",
          desc: "संदिग्ध संदेशों की जांच करता है, छिपे हुए छोटे लिंक असल में कहाँ जाते हैं यह दिखाता है, स्क्रीनशॉट पढ़ता है, वॉइस नोट्स सुनता है और बिना कुछ इंस्टॉल किए जांचता है कि कोई ऐप फाइल सुरक्षित है या नहीं।",
        },
        {
          num: "02",
          title: "स्मार्ट स्कैम और दबाव पहचानकर्ता",
          desc: "आपके घबराने या पैसे भेजने से पहले ही नकली पुलिस धमकी, झूठी जल्दबाजी और डराने वाली चालों जैसे छिपे स्कैम तरीकों को पकड़ लेता है।",
        },
        {
          num: "03",
          title: "वीर — आपका वॉइस सहायक",
          desc: "वीर अंग्रेज़ी, कन्नड़, हिन्दी या तेलुगु में शांत, स्पष्ट चेतावनी और आगे के कदम बोलकर सुनाता है ताकि आपको छोटे अक्षर पढ़ने की परेशानी न हो।",
        },
        {
          num: "04",
          title: "लाइव Scam SOS मोड",
          desc: "4-सवालों वाली त्वरित कॉल जांच में आपकी मदद करता है, आपके भरोसेमंद परिवार के सदस्य को तुरंत WhatsApp आपातकालीन अलर्ट भेजता है और 1930 साइबर हेल्पलाइन पर कॉल करने के लिए 1-टैप बटन देता है।",
        },
      ],
      easyBadge: "बुजुर्गों और नए उपयोगकर्ताओं के लिए",
      easyTitle: "आसानी से इस्तेमाल करने के 4 सरल कदम",
      easySubtitle:
        "किसी तकनीकी जानकारी या ऐप डाउनलोड की जरूरत नहीं। बस इन 4 कदमों का पालन करें:",
      easySteps: [
        {
          step: "कदम 1",
          title: "कोई ऐप इंस्टॉल जरूरी नहीं",
          desc: "किसी भी Android या iPhone पर Chrome या WhatsApp ब्राउज़र में सीधे लिंक खोलें — न Play Store डाउनलोड की जरूरत और न लॉगिन की।",
        },
        {
          step: "कदम 2",
          title: "होम स्क्रीन पर जोड़ें (2 टैप)",
          desc: "ब्राउज़र मेन्यू (⋮ या Share) दबाकर 'Add to Home Screen' चुनें। अब यह आपके फोन पर एक 1-टैप SOS बटन की तरह रहेगा।",
        },
        {
          step: "कदम 3",
          title: "टाइप नहीं कर सकते? फोटो डालें या सुनें",
          desc: "बस स्क्रीनशॉट अपलोड करें या नीचे दाईं ओर 'वीर — आपका वॉइस सहायक' / स्पीकर बटन दबाएं — सब कुछ आपकी भाषा में पढ़कर सुनाया जाएगा।",
        },
        {
          step: "कदम 4",
          title: "आपातकालीन पैनिक शॉर्टकट",
          desc: "Scam SOS में किसी एक भरोसेमंद परिजन का नाम और WhatsApp नंबर सेव करें। किसी भी बड़े खतरे पर तुरंत परिवार को अलर्ट पहुंच जाएगा।",
        },
      ],
    },
    scannerTabs: {
      digital_arrest: "डिजिटल अरेस्ट",
      cybercrime_attack: "साइबर अपराध हमला",
      spam_call: "स्पैम / फ्रॉड कॉल",
      bank_otp: "बैंक अलर्ट / फर्जी OTP",
    },
    emergencyInputs: {
      spamValidationRequired:
        "कृपया जांच से पहले कॉलर का फोन नंबर या कॉल में कही गई बात दर्ज करें।",
      digital_arrest: {
        label: "डिजिटल अरेस्ट कॉल / नकली पुलिस नोटिस जांच",
        helper:
          "लिखें कि CBI, पुलिस, कस्टम्स या कूरियर के नाम पर वीडियो कॉल करने वाला आपसे क्या कह रहा है।",
        placeholder:
          "उदाहरण: CBI अधिकारी बताकर कहा गया कि पार्सल में ड्रग्स हैं और तुरंत Skype वीडियो कॉल पर आएं...",
        sampleBtn: "डिजिटल अरेस्ट सैंपल आज़माएं",
      },
      cybercrime_attack: {
        label: "साइबर हमला / फ़िशिंग / हैक अलर्ट जांच",
        helper:
          "धमकी भरा संदेश, नकली लॉगिन अलर्ट या संदिग्ध ऐप/वेबसाइट लिंक यहाँ पेस्ट करें।",
        placeholder:
          "उदाहरण: आपके खाते में संदिग्ध लॉगिन हुआ है, तुरंत security-fix.apk डाउनलोड करें या पासवर्ड डालें...",
        sampleBtn: "साइबर हमला सैंपल आज़माएं",
      },
      spam_call: {
        phoneLabel: "संदिग्ध कॉलर का फोन नंबर",
        phonePlaceholder: "जैसे: +91 98450-11223 या कोई अनजान नंबर",
        scriptLabel: "कॉलर या रिकॉर्डेड आवाज़ ने क्या कहा?",
        helper:
          "कॉल आने वाला नंबर और कॉल पर सिम बंद होने, कूरियर या KYC के बारे में कही गई बात दर्ज करें।",
        placeholder:
          "उदाहरण: ऑटोमैटिक कॉल में कहा गया कि 2 घंटे में सिम बंद हो जाएगी, अधिकारी से बात करने के लिए 9 दबाएं...",
        sampleBtn: "स्पैम कॉल सैंपल आज़माएं",
      },
      bank_otp: {
        label: "बैंक अलर्ट / फर्जी OTP / UPI रिक्वेस्ट जांच",
        senderLabel: "SMS भेजने वाला हेडर या नंबर",
        senderPlaceholder: "जैसे: AD-HDFCBK, VM-SBIINB, या +91 98450-11223",
        helper:
          "SMS भेजने वाला ID (जैसे AD-HDFCBK जैसा 6-अक्षर बैंक हेडर या मोबाइल नंबर) और संदेश दर्ज करें।",
        placeholder:
          "उदाहरण: आपके SBI खाते से Rs 49,999 कटने से रोकने के लिए UPI collect request मंजूर करें या OTP बताएं...",
        sampleBtn: "फर्जी OTP सैंपल आज़माएं",
        genuineSampleBtn: "असली बैंक DLT सैंपल आज़माएं",
      },
    },
    govtActions: {
      badge: "आधिकारिक सरकारी हेल्पलाइन और रिपोर्टिंग कार्ड",
      categories: {
        digital_arrest: {
          title: "डिजिटल अरेस्ट आपातकालीन कदम (तुरंत कॉल काटें)",
          subtitle:
            "असली पुलिस, CBI या ED कभी वीडियो कॉल पर पूछताछ या गिरफ्तारी नहीं करते। तुरंत कॉल काटकर रिपोर्ट करें:",
        },
        cybercrime_attack: {
          title: "आधिकारिक साइबर अपराध रिपोर्टिंग पोर्टल",
          subtitle:
            "ऑनलाइन ठगी, हैकिंग या संदिग्ध ऐप हमले की सूचना तुरंत राष्ट्रीय और राज्य साइबर पोर्टल पर दर्ज करें:",
        },
        spam_call: {
          title: "फर्जी कॉलर नंबर की रिपोर्ट करें",
          subtitle:
            "संदिग्ध कॉल नंबर को DoT संचार साथी चक्षु पोर्टल पर रिपोर्ट करें; पैसे कटने पर तुरंत 1930 पर कॉल करें:",
        },
        bank_otp: {
          title: "बैंक / UPI ठगी अलर्ट — तुरंत पैसे फ्रीज़ कराएं",
          subtitle:
            "खाते से पैसे बचाने के लिए तुरंत 1930 पर कॉल करें और RBI हेल्पलाइन व आधिकारिक पोर्टल का उपयोग करें:",
        },
      },
      buttons: {
        call1930: "अभी 1930 पर कॉल करें",
        call1930IfMoneyLost: "पैसे कटे हों तो 1930 पर कॉल करें",
        call1930Freeze: "पैसे फ्रीज़ करने के लिए तुरंत 1930 डायल करें",
        cybercrimePortal: "cybercrime.gov.in पर रिपोर्ट करें",
        karnatakaCyberPortal: "कर्नाटक पुलिस साइबर पोर्टल",
        sancharSaathi: "DoT संचार साथी चक्षु पर रिपोर्ट करें",
        rbi14448: "RBI हेल्पलाइन 14448",
        rbiSachet: "RBI सचेत पोर्टल",
        rbiCms: "RBI CMS शिकायत पोर्टल",
      },
    },
    darkwebScannerExtra: {
      checkEmailMode: "ईमेल लीक जांचें",
      checkPasswordMode: "पासवर्ड सुरक्षा जांचें",
      passwordLabel: "ज्ञात डेटा लीक में जांचने के लिए पासवर्ड दर्ज करें",
      passwordPlaceholder: "जांचने के लिए पासवर्ड लिखें (केवल पहले 5 SHA-1 अक्षर जांचे जाते हैं)",
      passwordPrivacyNote:
        "पूर्ण गोपनीयता: आपका पासवर्ड स्थानीय रूप से SHA-1 में बदला जाता है और केवल पहले 5 अक्षर HIBP k-Anonymity API को भेजे जाते हैं।",
      invalidPassword: "कृपया जांचने के लिए कोई पासवर्ड दर्ज करें।",
    },
    darkwebResultExtra: {
      passwordTitle: "पासवर्ड लीक जांच (k-Anonymity)",
      passwordCountLabel: "डेटा लीक में पाए जाने की संख्या",
      passwordCleanStatus: "ज्ञात सार्वजनिक पासवर्ड लीक में 0 बार मिला।",
      passwordExposedHeader: "पासवर्ड गोपनीयता जांच",
      sha1PrefixLabel: "जांचा गया SHA-1 प्रिफ़िक्स",
    },
  },
  te: {
    navAbout: "పరిచయం & గైడ్",
    translate: {
      btnLabel: "టెక్స్ట్ అనువదించండి",
      translatingLabel: "అనువదిస్తోంది...",
      showOriginalLabel: "అసలు టెక్స్ట్ చూపించు",
      translatedBadge: "అనువదించబడింది",
    },
    resultExtra: {
      evasionTitle: "గుర్తించిన తప్పించుకునే & భద్రతా సంకేతాలు",
      urlTitle: "URL రీడైరెక్ట్ & గమ్యస్థాన తనిఖీ",
      ocrTitle: "స్క్రీన్‌షాట్ నుండి చదివిన టెక్స్ట్",
      audioTitle: "ఆడియో ట్రాన్స్క్రిప్ట్",
      sosBoxTitle: "అత్యవసర కుటుంబ WhatsApp SOS",
      sosFallbackLabel: "WhatsApp ఫాల్‌బ్యాక్ లింక్ తెరవండి",
      callTitle: "టెలికాం & కాలర్ తనిఖీ",
      callRegion: "దేశం / ప్రాంతం",
      callCarrier: "క్యారియర్",
      callType: "నంబర్ రకం",
      callStatus: "నంబర్ స్థితి",
      callReports: "కమ్యూనిటీ రిపోర్ట్‌లు",
      validLabel: "సరైన టెలికాం నంబర్",
      invalidLabel: "నకిలీ / చెల్లని నంబర్",
      reportsSuffix: "కవచ్ AI రిపోర్ట్‌లు",
      bankSmsTitle: "భారతీయ బ్యాంక్ SMS & TRAI DLT తనిఖీ",
      bankHeaderLabel: "SMS పంపినవారి హెడర్ / నంబర్",
      bankIssuerLabel: "గుర్తించిన బ్యాంక్",
      bankDltRuleLabel: "TRAI DLT నియమ స్థితి",
      bankUpiTrapLabel: "UPI కలెక్ట్ / PIN ఉచ్చు",
      officialDltBadge: "అధికారిక 6-అక్షరాల TRAI DLT హెడర్",
      mobileSenderBadge: "10-అంకెల మొబైల్ (అధిక ప్రమాదం)",
      unverifiedHeaderBadge: "ధృవీకరించని / నకిలీ హెడర్",
      dltValidText: "రిజిస్టర్డ్ భారతీయ బ్యాంక్ DLT ఫార్మాట్‌కు సరిపోతుంది",
      dltMobileFlagText: "బ్యాంకులు ఎప్పుడూ 10-అంకెల మొబైల్ నంబర్ నుండి OTP పంపవు",
      upiTrapDetectedText: "మోసపూరిత ఉచ్చు గుర్తించబడింది",
      upiTrapNoneText: "UPI కలెక్ట్ ఉచ్చు కనుగొనబడలేదు",
    },
    dashboardExtra: {
      allAlerts: "అన్ని అలర్ట్‌లు",
      topChannel: "ప్రధాన మాధ్యమం",
      sqliteSubtitle: "అనామక కమ్యూనిటీ గణాంకాలు",
      databaseTitle: "నమోదైన స్కామ్ కార్యకలాపాలు",
      scansSuffix: "నమోదైన స్కాన్‌లు",
      liveSummaryPrefix: "వారపు ముప్పు పెరుగుదల",
      savedPrefix: "పౌరుల పొదుపు రక్షించబడింది",
    },
    learnExtra: {
      scenarioWord: "సందర్భం",
      ofWord: "లో",
      fromWord: "నుండి",
      scoreWord: "స్కోర్",
      openPortalBtn: "అధికారిక పోర్టల్ తెరవండి",
      call1930Btn: "ఇప్పుడే 1930 కు కాల్ చేయండి",
      quizScenarios: [
        {
          id: 1,
          channel: "WhatsApp సందేశం",
          sender: "+91 98210-XX412 (తెలియని నంబర్)",
          message:
            "ప్రియమైన వినియోగదారులారా, బిల్లు పెండింగ్‌లో ఉన్నందున ఈ రాత్రి 9:30 గంటలకు మీ BESCOM విద్యుత్ కట్ అవుతుంది. వెంటనే ఆఫీసర్ రమేష్ 98210-XX412 కు కాల్ చేయండి లేదా http://bescom-fastpay.xyz లో చెల్లించండి",
          answer: "SCAM",
          explanation:
            "స్కామ్! కరెంట్ ఆఫీసు ఎప్పుడూ వ్యక్తిగత మొబైల్ నంబర్ లేదా .xyz లింక్‌లతో రాత్రికి రాత్రే కరెంట్ తీసేస్తామని బెదిరించదు.",
        },
        {
          id: 2,
          channel: "అధికారిక SMS",
          sender: "AD-HDFCBK-S",
          message:
            "INR 1,250.00 debited from A/c **4821 via UPI on 05-Dec-26. Info: Swiggy Order. If not done by you, call 1800-202-6161 or visit hdfcbank.com.",
          answer: "SAFE",
          explanation:
            "సురక్షితం! ఇందులో అనుమానాస్పద లింక్ లేదు, OTP లేదా UPI PIN అడగలేదు మరియు అసలు కస్టమర్ కేర్ నంబర్ ఉంది.",
        },
        {
          id: 3,
          channel: "WhatsApp ఫైల్",
          sender: "తెలియని పెళ్లి గ్రూప్",
          message:
            "నమస్కారం! మా కుటుంబ వివాహానికి మిమ్మల్ని ఆహ్వానిస్తున్నాము. డిజిటల్ కార్డ్ చూడటానికి తెరవండి: Marriage_Invitation_2026.apk (4.8 MB)",
          answer: "SCAM",
          explanation:
            "స్కామ్! పెళ్లి కార్డులు ఫోటో లేదా PDF గా ఉంటాయి — ఎప్పుడూ .apk ఫైల్ కాదు! .apk ఇన్‌స్టాల్ చేస్తే బ్యాంక్ OTP లు దొంగిలించబడతాయి.",
        },
        {
          id: 4,
          channel: "Skype / WhatsApp వీడియో కాల్",
          sender: "ఇన్‌స్పెక్టర్ విక్రమ్ (నకిలీ CBI)",
          message:
            "మీ ఆధార్ తైవాన్ వెళ్లే అక్రమ పార్సెల్‌లో ఉపయోగించబడింది. డిజిటల్ అరెస్ట్ తనిఖీ కోసం ఈ వీడియో కాల్‌లోనే ఉండండి మరియు RBI సేఫ్ కస్టడీ ఖాతాకు ₹50,000 పంపండి.",
          answer: "SCAM",
          explanation:
            "స్కామ్! పోలీసులు, CBI లేదా RBI ఎప్పుడూ వీడియో కాల్‌లో అరెస్ట్ చేయరు మరియు డబ్బు పంపమని అడగరు.",
        },
        {
          id: 5,
          channel: "UPI యాప్ స్క్రీన్",
          sender: "ఆన్‌లైన్ కొనుగోలుదారు",
          message:
            "మీ పాత సోఫా కోసం ₹5,000 పంపుతున్నాను. మీ బ్యాంక్ ఖాతాలో డబ్బు రావడానికి ఈ పాప్-అప్‌లో మీ UPI PIN నమోదు చేయండి!",
          answer: "SCAM",
          explanation:
            "స్కామ్! డబ్బు అందుకోవడానికి ఎప్పుడూ UPI PIN నమోదు చేయనవసరం లేదు. PIN వేస్తే మీ ఖాతా నుండి డబ్బు పోతుంది.",
        },
      ],
      officialPortals: [
        {
          name: "జాతీయ సైబర్ క్రైమ్ రిపోర్టింగ్ పోర్టల్",
          url: "https://cybercrime.gov.in",
          description:
            "ఆర్థిక మోసాలు, డిజిటల్ అరెస్ట్ మరియు ఆన్‌లైన్ బెదిరింపులను ఫిర్యాదు చేయడానికి భారత ప్రభుత్వ అధికారిక వెబ్‌సైట్.",
          badge: "MHA అధికారిక",
        },
        {
          name: "సంచార్ సాథీ — చక్షు",
          url: "https://sancharsaathi.gov.in/sfc/",
          description:
            "అనుమానాస్పద మోసపూరిత కాల్స్, SMS మరియు WhatsApp నంబర్లను టెలికాం శాఖకు ఫిర్యాదు చేయండి.",
          badge: "DoT అధికారిక",
        },
        {
          name: "జాతీయ సైబర్ హెల్ప్‌లైన్ 1930",
          url: "tel:1930",
          description:
            "24x7 ఉచిత హెల్ప్‌లైన్. మొదటి గంటలోపే కాల్ చేస్తే పోయిన డబ్బును ఆపడానికి సహాయపడుతుంది.",
          badge: "అత్యవసర కాల్",
        },
      ],
    },
    voiceGuideAbout:
      "కవచ్ AI సులభ వినియోగ గైడ్‌కు స్వాగతం. ఎలాంటి యాప్ ఇన్‌స్టాల్ చేయనవసరం లేదు. మెసేజ్ పేస్ట్ చేయండి, ఫోటో అప్‌లోడ్ చేయండి లేదా తెలుగులో వినడానికి స్పీకర్ బటన్ నొక్కండి.",
    scrollHero: {
      shortAppDesc:
        "నకిలీ లింక్‌లు, అనుమానాస్పద స్క్రీన్‌షాట్‌లు, స్కామ్ కాల్స్ మరియు డిజిటల్ అరెస్ట్ వలల నుండి మిమ్మల్ని రక్షించే ఉచిత సహాయకుడు — తెలుగు, ఇంగ్లీష్, కన్నడ మరియు హిందీలో అందుబాటులో ఉంది.",
      beginBriefing: "ఇది ఎలా పనిచేస్తుందో చూడండి +",
      startScan: "ఇప్పుడే మెసేజ్ తనిఖీ చేయండి ↓",
      scrollToEnter: "మరింత తెలుసుకోవడానికి క్రిందికి స్క్రోల్ చేయండి",
      openScanner: "స్కానర్ తెరవండి +",
      chaptersLabel: "త్వరిత గైడ్ ▾",
      mapTitle: "కవచ్ AI మిమ్మల్ని సురక్షితంగా ఉంచే 5 సులభ మార్గాలు",
      warpText: "సులభ భద్రతా గైడ్ లోడ్ అవుతోంది",
      nodes: [
        { t: "లింక్ తనిఖీ", s: "నకిలీ పేమెంట్ & బిల్ సైట్లను గుర్తించండి" },
        { t: "నకిలీ అరెస్ట్", s: "భయపెట్టే పోలీసు/CBI వీడియో కాల్స్ ఆపండి" },
        { t: "హానికర యాప్స్", s: "ఇన్‌స్టాల్ ముందే .apk ఫైల్స్ తనిఖీ చేయండి" },
        { t: "కుటుంబానికి అలర్ట్", s: "1 ట్యాప్‌లో కుటుంబ సభ్యులకు SOS సందేశం" },
        { t: "నేర్చుకోండి", s: "పెద్దల కోసం సులభమైన స్కామ్ పాఠాలు" },
      ],
      menu: [
        ["5 రక్షణ సాధనాలు", 0.27],
        ["యాప్ ఎలా వాడాలి", 0.67],
        ["దశలు & సూచనలు", 0.8],
        ["యాప్ భద్రతా తనిఖీ", 0.93],
      ],
      chapter1: {
        eyebrow: "ఈ యాప్‌ను ఎలా ఉపయోగించాలి",
        title: "ఏదైనా మెసేజ్‌ను తనిఖీ చేసే 3 సులభ దశలు",
        body: "అనుమానాస్పద SMS లేదా WhatsApp మెసేజ్‌ను కాపీ-పేస్ట్ చేయండి లేదా స్క్రీన్‌షాట్ / కాల్ ఆడియో అప్‌లోడ్ చేయండి. 'ఇప్పుడే విశ్లేషించండి' నొక్కి వీర్ వాయిస్ గైడ్‌లో సురక్షిత సలహా వినండి.",
      },
      chapter2: {
        eyebrow: "దశలు & సూచనలు",
        title: "పెద్దలు మరియు కొత్త వినియోగదారుల కోసం సులభ గైడ్",
        body: "ఎలా ప్రారంభించాలో లేదా ఫోన్ స్క్రీన్‌కు ఎలా యాడ్ చేయాలో తెలియకపోతే, అందరికీ అర్థమయ్యే సులభ గైడ్ తెరవండి.",
        buttonLabel: "యాప్ ఉపయోగించే దశలు & సూచనలు",
      },
      chapter3: {
        eyebrow: "యాప్ భద్రతా తనిఖీ",
        title: "ఇన్‌స్టాల్ చేసే ముందే యాప్‌ను తనిఖీ చేయండి",
        body: "WhatsApp లో వచ్చిన .apk ఫైళ్లను ఎప్పుడూ ఇన్‌స్టాల్ చేయకండి. అది మీ బ్యాంక్ OTP లను దొంగిలిస్తుందో లేదో ఇక్కడ ముందే చూడండి.",
        buttonLabel: "ఉచిత స్కాన్ ప్రారంభించండి +",
      },
      arrestTypes: [
        {
          title: "1. నకిలీ పోలీసు / CBI వీడియో కాల్",
          desc: "నకిలీ యూనిఫాంలో ఉన్న వ్యక్తి వీడియో కాల్‌లో మీ ఆధార్ కేసులో ఉందని భయపెట్టి కాల్ కట్ చేయవద్దని చెబుతాడు.",
        },
        {
          title: "2. కొరియర్ / కస్టమ్స్ పార్సెల్ భయం",
          desc: "మీ పేరు మీద ఉన్న పార్సెల్‌లో అక్రమ వస్తువులు ఉన్నాయని చెప్పి కుటుంబ సభ్యులకు చెప్పవద్దని ఒత్తిడి చేస్తారు.",
        },
        {
          title: "3. నకిలీ 'సేఫ్ అకౌంట్' డబ్బు డిమాండ్",
          desc: "కోర్టు లేదా RBI తనిఖీ పేరుతో డబ్బు పంపమని అడుగుతారు — నిజమైన అధికారులు ఎప్పుడూ కాల్‌లో డబ్బు అడగరు.",
        },
      ],
    },
    about: {
      badge: "పరిచయం, చరిత్ర & సులభ వినియోగ గైడ్",
      title: "కవచ్ AI ఎందుకు నిర్మించబడింది మరియు ఎవరైనా సులభంగా ఎలా వాడవచ్చు",
      subtitle:
        "పౌరులు, తల్లిదండ్రులు మరియు పెద్దలు మోసగాళ్ల ముందు ఒంటరిగా ఉండకూడదని రూపొందించిన ఉచిత, యాప్-రహిత ప్యానిక్-షీల్డ్.",
      listenBtn: "🔊 ఈ గైడ్‌ను బిగ్గరగా వినండి",
      stopListenBtn: "⏹ వాయిస్ ఆపండి",
      ctaScanner: "స్కానర్ తెరవండి",
      ctaSos: "Scam SOS తెరవండి",
      storyBadge: "మా కథ",
      storyTitle: "మేము దీనిని ఎందుకు నిర్మించాము (చరిత్ర)",
      storyBody:
        "కర్ణాటకలో కమ్యూనిటీ-కేంద్రీకృత AI మరియు సైబర్ భద్రతా కార్యక్రమంగా ప్రారంభమైన కవచ్ AI, సాధారణ ఫోన్ స్పామ్ ఫిల్టర్లను దాటుకుని వచ్చే డిజిటల్ అరెస్ట్ వీడియో కాల్ మోసాలు, నకిలీ CBI/పోలీస్ నోటీసులు, TinyURL ఫిషింగ్ లింక్‌లు మరియు హానికరమైన .apk ఫైల్స్ నుండి పౌరులు మరియు పెద్దలను రక్షించడానికి నిర్మించబడింది.",
      whatBadge: "సులభమైన భద్రతా సహాయకుడు",
      whatTitle: "ఈ యాప్ దేని గురించి?",
      whatBody:
        "కవచ్ AI అనేది ఉచిత, ఇన్‌స్టాల్ అవసరం లేని బహుభాషా 'ప్యానిక్-షీల్డ్', ముఖ్యంగా ఎవరైనా కాల్ లేదా WhatsApp లో మిమ్మల్ని భయపెడుతున్న ఆ కష్ట సమయంలో తక్షణ స్పష్టత ఇవ్వడానికి రూపొందించబడింది.",
      layersTitle: "ఇది ఎలా పనిచేస్తుంది (4-దశల రక్షణ)",
      layersSubtitle: "మిమ్మల్ని రక్షించడానికి కలిసి పనిచేసే 4 సులభ భద్రతా పొరలు:",
      layers: [
        {
          num: "01",
          title: "పూర్తి సందేశం & యాప్ తనిఖీ",
          desc: "అనుమానాస్పద సందేశాలను తనిఖీ చేస్తుంది, దాగి ఉన్న చిన్న లింక్‌లు నిజంగా ఎక్కడికి వెళ్తాయో చూపిస్తుంది, స్క్రీన్‌షాట్‌లను చదువుతుంది, వాయిస్ నోట్‌లను వింటుంది మరియు మీ ఫోన్‌లో ఏమీ ఇన్‌స్టాల్ చేయకుండానే యాప్ ఫైల్ సురక్షితమేనా అని చూస్తుంది.",
        },
        {
          num: "02",
          title: "స్మార్ట్ స్కామ్ & ఒత్తిడి గుర్తింపు",
          desc: "మీరు భయపడకముందే లేదా డబ్బు పంపకముందే నకిలీ పోలీసు బెదిరింపులు, తప్పుడు అత్యవసరం మరియు భయపెట్టే ఎత్తుగడల వంటి రహస్య మోసాలను గుర్తిస్తుంది.",
        },
        {
          num: "03",
          title: "వీర్ — మీ వాయిస్ సహాయకుడు",
          desc: "చిన్న అక్షరాలు చదవలేక ఇబ్బంది పడకుండా వీర్ ఇంగ్లీష్, కన్నడ, హిందీ లేదా తెలుగులో ప్రశాంతమైన, స్పష్టమైన హెచ్చరికలు మరియు తదుపరి చర్యలను బిగ్గరగా చెబుతాడు.",
        },
        {
          num: "04",
          title: "లైవ్ Scam SOS మోడ్",
          desc: "4-ప్రశ్నల త్వరిత కాల్ తనిఖీ ద్వారా మార్గనిర్దేశం చేస్తుంది, మీ నమ్మకమైన కుటుంబ సభ్యునికి తక్షణ WhatsApp అత్యవసర అలర్ట్ పంపుతుంది మరియు 1930 సైబర్ హెల్ప్‌లైన్‌కు కాల్ చేయడానికి 1-ట్యాప్ బటన్ ఇస్తుంది.",
        },
      ],
      easyBadge: "పెద్దలు & కొత్త వినియోగదారుల కోసం",
      easyTitle: "సులభంగా చేరుకోవడం & ఉపయోగించడం ఎలా (4 సులభ దశలు)",
      easySubtitle:
        "ఎలాంటి టెక్నికల్ నైపుణ్యం లేదా డౌన్‌లోడ్ అవసరం లేదు. ఏ ఫోన్‌లోనైనా ఈ 4 సులభ దశలను అనుసరించండి:",
      easySteps: [
        {
          step: "దశ 1",
          title: "యాప్ ఇన్‌స్టాల్ అవసరం లేదు",
          desc: "ఏ Android లేదా iPhone లోనైనా Chrome లేదా WhatsApp బ్రౌజర్‌లో నేరుగా వెబ్‌సైట్ లింక్ తెరవండి — Play Store డౌన్‌లోడ్ లేదా లాగిన్ అవసరం లేదు.",
        },
        {
          step: "దశ 2",
          title: "హోమ్ స్క్రీన్‌కు యాడ్ చేయండి (2 ట్యాప్స్)",
          desc: "బ్రౌజర్ మెనూ (⋮ లేదా Share) నొక్కి 'Add to Home Screen' ఎంచుకోండి. ఇప్పుడు ఇది మీ ఫోన్‌లో వన్-ట్యాప్ SOS బటన్ లాగా ఉంటుంది.",
        },
        {
          step: "దశ 3",
          title: "టైప్ చేయలేరా? ఫోటో అప్‌లోడ్ చేయండి లేదా వినండి",
          desc: "స్క్రీన్‌షాట్ అప్‌లోడ్ చేయండి లేదా క్రింద కుడివైపున ఉన్న 'వీర్ — మీ వాయిస్ సహాయకుడు' / స్పీకర్ బటన్ నొక్కి తెలుగు, కన్నడ, హిందీ లేదా ఇంగ్లీష్‌లో వినండి.",
        },
        {
          step: "దశ 4",
          title: "అత్యవసర ప్యానిక్ షార్ట్‌కట్",
          desc: "Scam SOS లో నమ్మకమైన కుటుంబ సభ్యుని పేరు మరియు WhatsApp నంబర్ సేవ్ చేయండి. ప్రమాదకరమైన స్కామ్ కనిపించిన ప్రతిసారీ కుటుంబానికి తక్షణ అలర్ట్ వెళుతుంది.",
        },
      ],
    },
    scannerTabs: {
      digital_arrest: "డిజిటల్ అరెస్ట్",
      cybercrime_attack: "సైబర్ క్రైమ్ దాడి",
      spam_call: "స్పామ్ / ఫ్రాడ్ కాల్",
      bank_otp: "బ్యాంక్ అలర్ట్ / ఫేక్ OTP",
    },
    emergencyInputs: {
      spamValidationRequired:
        "తనిఖీ చేసే ముందు దయచేసి కాల్ చేసిన ఫోన్ నంబర్ లేదా కాల్‌లో చెప్పిన విషయాన్ని నమోదు చేయండి.",
      digital_arrest: {
        label: "డిజిటల్ అరెస్ట్ కాల్ / నకిలీ పోలీసు నోటీసు తనిఖీ",
        helper:
          "CBI, పోలీసు, కస్టమ్స్ లేదా కొరియర్ పేరుతో వీడియో కాల్ చేసినవారు ఏమి చెబుతున్నారో ఇక్కడ వ్రాయండి.",
        placeholder:
          "ఉదాహరణ: కొరియర్‌లో డ్రగ్స్ ఉన్నాయని CBI అధికారి పేరుతో వెంటనే Skype వీడియో కాల్ చేయమంటున్నారు...",
        sampleBtn: "డిజిటల్ అరెస్ట్ నమూనా చూడండి",
      },
      cybercrime_attack: {
        label: "సైబర్ క్రైమ్ దాడి / ఫిషింగ్ / హ్యాక్ అలర్ట్ తనిఖీ",
        helper:
          "బెదిరింపు మెసేజ్, నకిలీ లాగిన్ అలర్ట్ లేదా అనుమానాస్పద డౌన్‌లోడ్ లింక్‌ను ఇక్కడ పేస్ట్ చేయండి.",
        placeholder:
          "ఉదాహరణ: మీ ఖాతా హ్యాక్ అయింది, వెంటనే security-fix.apk ఇన్‌స్టాల్ చేయండి లేదా పాస్‌వర్డ్ నిర్ధారించండి...",
        sampleBtn: "సైబర్ దాడి నమూనా చూడండి",
      },
      spam_call: {
        phoneLabel: "అనుమానాస్పద కాల్ వచ్చిన ఫోన్ నంబర్",
        phonePlaceholder: "ఉదా: +91 98450-11223 లేదా అపరిచిత నంబర్",
        scriptLabel: "కాల్ చేసినవారు లేదా రికార్డ్ చేసిన వాయిస్ ఏమి చెప్పింది?",
        helper:
          "కాల్ చేసిన నంబర్ మరియు SIM బ్లాక్, కొరియర్ లేదా KYC గురించి వారు ఏమి చెప్పారో నమోదు చేయండి.",
        placeholder:
          "ఉదాహరణ: 2 గంటల్లో మీ SIM బ్లాక్ అవుతుందని ఆటోమేటెడ్ కాల్ వచ్చి 9 నొక్కమని చెప్పింది...",
        sampleBtn: "స్పామ్ కాల్ నమూనా చూడండి",
      },
      bank_otp: {
        label: "బ్యాంక్ అలర్ట్ / ఫేక్ OTP / UPI మోసం తనిఖీ",
        senderLabel: "SMS పంపినవారి హెడర్ లేదా నంబర్",
        senderPlaceholder: "ఉదా: AD-HDFCBK, VM-SBIINB, లేదా +91 98450-11223",
        helper:
          "SMS పంపిన ID (AD-HDFCBK వంటి 6-అక్షరాల బ్యాంక్ హెడర్ లేదా మొబైల్ నంబర్) మరియు మెసేజ్‌ను నమోదు చేయండి.",
        placeholder:
          "ఉదాహరణ: మీ SBI ఖాతా నుండి Rs 49,999 డెబిట్ ఆపడానికి UPI కలెక్ట్ రిక్వెస్ట్ ఆమోదించండి లేదా OTP చెప్పండి...",
        sampleBtn: "ఫేక్ OTP నమూనా చూడండి",
        genuineSampleBtn: "అసలైన బ్యాంక్ DLT నమూనా చూడండి",
      },
    },
    govtActions: {
      badge: "అధికారిక ప్రభుత్వ హెల్ప్‌లైన్ & రిపోర్టింగ్ కార్డ్",
      categories: {
        digital_arrest: {
          title: "డిజిటల్ అరెస్ట్ అత్యవసర చర్యలు (వెంటనే కాల్ కట్ చేయండి)",
          subtitle:
            "నిజమైన పోలీసు, CBI లేదా ED ఎప్పుడూ వీడియో కాల్‌లో అరెస్ట్ చేయరు. వెంటనే కాల్ ఆపి అధికారికంగా ఫిర్యాదు చేయండి:",
        },
        cybercrime_attack: {
          title: "అధికారిక సైబర్ క్రైమ్ ఫిర్యాదు పోర్టల్స్",
          subtitle:
            "ఆన్‌లైన్ మోసం, హ్యాకింగ్ లేదా హానికరమైన యాప్ దాడిపై వెంటనే జాతీయ మరియు రాష్ట్ర పోర్టల్స్‌లో ఫిర్యాదు చేయండి:",
        },
        spam_call: {
          title: "మోసపూరిత కాల్ నంబర్‌ను రిపోర్ట్ చేయండి",
          subtitle:
            "అనుమానాస్పద నంబర్‌ను DoT సంచార్ సాథీ చక్షు లో రిపోర్ట్ చేయండి; డబ్బు పోయినట్లయితే వెంటనే 1930 కు కాల్ చేయండి:",
        },
        bank_otp: {
          title: "బ్యాంక్ / UPI మోసం — వెంటనే డబ్బును ఫ్రీజ్ చేయండి",
          subtitle:
            "ఖాతా నుండి డబ్బు పోకుండా వెంటనే 1930 కు కాల్ చేసి ఫ్రీజ్ చేయండి మరియు RBI హెల్ప్‌లైన్ & పోర్టల్స్ వాడండి:",
        },
      },
      buttons: {
        call1930: "వెంటనే 1930 కు కాల్ చేయండి",
        call1930IfMoneyLost: "డబ్బు పోయినట్లయితే 1930 కు కాల్ చేయండి",
        call1930Freeze: "డబ్బు ఫ్రీజ్ చేయడానికి వెంటనే 1930 కు కాల్ చేయండి",
        cybercrimePortal: "cybercrime.gov.in లో ఫిర్యాదు చేయండి",
        karnatakaCyberPortal: "కర్ణాటక పోలీస్ సైబర్ పోర్టల్",
        sancharSaathi: "DoT సంచార్ సాథీ చక్షు లో రిపోర్ట్ చేయండి",
        rbi14448: "RBI హెల్ప్‌లైన్ 14448",
        rbiSachet: "RBI సచేత్ పోర్టల్",
        rbiCms: "RBI CMS ఫిర్యాదు పోర్టల్",
      },
    },
    darkwebScannerExtra: {
      checkEmailMode: "ఇమెయిల్ లీక్ తనిఖీ",
      checkPasswordMode: "పాస్‌వర్డ్ భద్రత తనిఖీ",
      passwordLabel: "తెలిసిన డేటా లీక్‌లలో తనిఖీ చేయాల్సిన పాస్‌వర్డ్",
      passwordPlaceholder: "తనిఖీ చేయడానికి పాస్‌వర్డ్ ఇవ్వండి (మొదటి 5 SHA-1 అక్షరాలు మాత్రమే పంపబడతాయి)",
      passwordPrivacyNote:
        "గోప్యతా రక్షణ: మీ పాస్‌వర్డ్ స్థానికంగా SHA-1 చేయబడుతుంది మరియు మొదటి 5 అక్షరాలు మాత్రమే HIBP k-Anonymity API కి పంపబడతాయి.",
      invalidPassword: "దయచేసి తనిఖీ చేయడానికి పాస్‌వర్డ్ నమోదు చేయండి.",
    },
    darkwebResultExtra: {
      passwordTitle: "పాస్‌వర్డ్ లీక్ నివేదిక (k-Anonymity)",
      passwordCountLabel: "లీక్‌లలో కనిపించిన సార్లు",
      passwordCleanStatus: "తెలిసిన పబ్లిక్ పాస్‌వర్డ్ లీక్‌లలో 0 సార్లు కనిపించింది.",
      passwordExposedHeader: "పాస్‌వర్డ్ గోప్యతా తనిఖీ",
      sha1PrefixLabel: "తనిఖీ చేసిన SHA-1 ప్రిఫిక్స్",
    },
  },
};
