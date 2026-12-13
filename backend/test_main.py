import io
import zipfile

from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_health_and_cors():
    res = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert res.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_analyze_json_text():
    res = client.post(
        "/api/analyze",
        json={
            "type": "text",
            "content": "URGENT BESCOM ALERT: disconnect tonight at 9:30 PM http://bescom-bill-verify.top/pay",
            "recorded_audio_sample": False,
            "language": "en",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["riskLevel"] == "HIGH_RISK"
    assert isinstance(body["score"], int) and 0 <= body["score"] <= 100
    assert isinstance(body["redFlags"], list)
    assert isinstance(body["recommendedActions"], list)
    assert body["category"]
    assert body["explanation"]


def test_analyze_multipart_apk():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("AndroidManifest.xml", "android.permission.READ_SMS")
    buf.seek(0)

    res = client.post(
        "/api/analyze",
        data={"type": "apk", "language": "en", "input": "RTO-eChallan-Notice-v4.apk"},
        files={"file": ("RTO-eChallan-Notice-v4.apk", buf.read(), "application/vnd.android.package-archive")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["riskLevel"] == "HIGH_RISK"
    assert body["score"] >= 70


def test_dashboard_endpoint():
    res = client.get("/api/dashboard")
    assert res.status_code == 200
    body = res.json()
    assert "kpis" in body
    assert "totalScans" in body["kpis"]
    assert len(body["categories"]) == 4
    assert len(body["riskBreakdown"]) == 3
    assert len(body["liveTicker"]) >= 5


def test_auth_endpoints():
    req_otp = client.post("/api/auth/request-otp", json={"phone": "+919876543210"})
    assert req_otp.status_code == 200
    assert req_otp.json()["ok"] is True

    verify_ok = client.post(
        "/api/auth/verify-otp", json={"phone": "+919876543210", "otp": "123456"}
    )
    assert verify_ok.status_code == 200
    assert verify_ok.json()["user"]["role"] == "Citizen Shield"

    login_ok = client.post(
        "/api/auth/login", json={"email": "demo@kavach.in", "password": "kavach123"}
    )
    assert login_ok.status_code == 200
    assert login_ok.json()["user"]["identifier"] == "demo@kavach.in"

    login_bad = client.post(
        "/api/auth/login", json={"email": "demo@kavach.in", "password": "wrongpass"}
    )
    assert login_bad.status_code == 401


def test_cors_preflight_and_media_uploads():
    preflight = client.options(
        "/api/analyze",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-control-allow-origin") == "http://localhost:3000"

    # Minimal 1x1 PNG bytes
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
        b"\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    img_res = client.post(
        "/api/analyze",
        data={"type": "screenshot", "language": "kn"},
        files={"file": ("call_screen.png", png_bytes, "image/png")},
    )
    assert img_res.status_code == 200
    assert img_res.json()["riskLevel"] in ("SAFE", "CAUTION", "HIGH_RISK")

    audio_res = client.post(
        "/api/analyze",
        json={
            "type": "audio",
            "content": "",
            "recorded_audio_sample": True,
            "language": "en",
        },
    )
    assert audio_res.status_code == 200
    assert audio_res.json()["riskLevel"] == "HIGH_RISK"


def test_scan_text_three_layers():
    # 1. Multi-bucket + suspicious URL scam -> HIGH_RISK
    scam_res = client.post(
        "/api/scan-text",
        json={
            "text": (
                "CBI Digital Arrest Warrant: Your electricity will disconnect within 1 hour "
                "and arrest warrant is active. Stay on video call, don't tell anyone, and "
                "install http://103.44.12.9/kyc-update.apk immediately."
            ),
            "language": "hi",
        },
    )
    assert scam_res.status_code == 200
    scam_body = scam_res.json()
    assert scam_body["riskLevel"] == "HIGH_RISK"
    assert scam_body["score"] >= 75
    rules = scam_body["layers"]["rules"]
    assert rules["ruleHighRisk"] is True
    assert rules["bucketCount"] == 3
    assert set(rules["triggeredBuckets"]) == {"Urgency", "Fear/Authority", "Secrecy"}
    assert "http://103.44.12.9/kyc-update.apk" in rules["extractedUrls"]
    assert len(rules["suspiciousUrls"]) >= 1
    ml = scam_body["layers"]["ml"]
    assert ml["modelLoaded"] is True
    assert 0 <= ml["mlScore"] <= 100
    assert ml["scamProbability"] > 0.5
    assert len(ml["topScamWords"]) >= 1
    assert len(ml["topWeightedWords"]) >= 1
    assert ml["topWeightedWords"][0]["weight"] > 0
    assert len(scam_body["riskyWords"]) >= 3
    assert scam_body["explanation"]
    assert len(scam_body["recommendedActions"]) >= 1

    # 2. Normal/safe SMS -> SAFE
    safe_res = client.post(
        "/api/scan-text",
        json={
            "text": "Your Swiggy order from Meghana Foods Indiranagar is out for delivery. Delivery partner Suresh will arrive in 12 mins.",
            "language": "en",
        },
    )
    assert safe_res.status_code == 200
    safe_body = safe_res.json()
    assert safe_body["riskLevel"] == "SAFE"
    assert safe_body["layers"]["rules"]["ruleHighRisk"] is False
    assert safe_body["layers"]["ml"]["modelLoaded"] is True
    assert safe_body["layers"]["ml"]["scamProbability"] < 0.5


def test_scan_image_ocr():
    from pathlib import Path
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (1000, 360), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    arial = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
    font = (
        ImageFont.truetype(str(arial), 36)
        if arial.exists()
        else ImageFont.load_default(size=32)
    )
    draw.text(
        (40, 40),
        "URGENT CBI DIGITAL ARREST\nPay immediately within 1 hour\nDo not tell anyone and stay on video call",
        fill=(0, 0, 0),
        font=font,
        spacing=18,
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    res = client.post(
        "/api/scan-image",
        data={"language": "en"},
        files={"file": ("scam_notice.png", buf.read(), "image/png")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["ocrEngine"] in ("easyocr", "pytesseract")
    assert len(body["ocrLanguages"]) >= 1
    assert "ARREST" in body["extractedText"].upper() or "CBI" in body["extractedText"].upper()
    assert body["riskLevel"] == "HIGH_RISK"
    assert body["layers"]["rules"]["bucketCount"] >= 2

    bad_res = client.post(
        "/api/scan-image",
        files={"file": ("malware.txt", b"hello", "text/plain")},
    )
    assert bad_res.status_code == 400


def test_scan_audio_endpoint():
    import audio_scanner

    # Reject invalid format
    bad_ext = client.post(
        "/api/scan-audio",
        files={"file": ("notes.txt", b"not audio", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # Reject empty audio file
    empty_audio = client.post(
        "/api/scan-audio",
        files={"file": ("empty.mp3", b"", "audio/mpeg")},
    )
    assert empty_audio.status_code == 400

    # Mock Groq Whisper transcription for offline sandbox test
    original_transcribe = audio_scanner.transcribe_audio_with_groq

    async def fake_transcribe(file_bytes: bytes, filename: str):
        assert len(file_bytes) > 0
        assert filename.endswith((".mp3", ".wav", ".ogg", ".m4a"))
        return (
            "This is CBI Cyber Cell. Your Aadhaar parcel is seized. "
            "Do not tell anyone, stay on video call, and pay immediately within 1 hour.",
            "en",
            "whisper-large-v3",
        )

    audio_scanner.transcribe_audio_with_groq = fake_transcribe
    try:
        for fname, mime in [
            ("call.mp3", "audio/mpeg"),
            ("call.wav", "audio/wav"),
            ("call.ogg", "audio/ogg"),
            ("call.m4a", "audio/mp4"),
        ]:
            res = client.post(
                "/api/scan-audio",
                data={"language": "en"},
                files={"file": (fname, b"RIFF....WAVEfmt ", mime)},
            )
            assert res.status_code == 200
            body = res.json()
            assert body["transcriptionModel"] == "whisper-large-v3"
            assert body["detectedLanguage"] == "en"
            assert "CBI Cyber Cell" in body["transcript"]
            assert body["riskLevel"] == "HIGH_RISK"
            assert body["layers"]["rules"]["bucketCount"] >= 2
    finally:
        audio_scanner.transcribe_audio_with_groq = original_transcribe


def test_scan_apk_endpoint():
    from androguard.core.apk import APK

    assert APK is not None

    # 1. Reject non-.apk extension
    bad_ext = client.post(
        "/api/scan-apk",
        files={"file": ("app.txt", b"hello", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # 2. Reject non-ZIP .apk
    bad_zip = client.post(
        "/api/scan-apk",
        files={"file": ("fake.apk", b"not-a-zip", "application/vnd.android.package-archive")},
    )
    assert bad_zip.status_code == 400

    # 3. Malicious APK with dangerous permissions & combinations -> RED
    malicious_manifest = (
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
        'package="com.rto.echallan.fake">'
        '<uses-permission android:name="android.permission.READ_SMS"/>'
        '<uses-permission android:name="android.permission.RECEIVE_SMS"/>'
        '<uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW"/>'
        '<uses-permission android:name="android.permission.READ_CONTACTS"/>'
        '<uses-permission android:name="android.permission.INTERNET"/>'
        '<application android:label="RTO eChallan Update">'
        '<service android:name=".StealerAccessibilityService" '
        'android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE"/>'
        '</application>'
        '</manifest>'
    )
    red_buf = io.BytesIO()
    with zipfile.ZipFile(red_buf, "w") as zf:
        zf.writestr("AndroidManifest.xml", malicious_manifest)
    red_buf.seek(0)

    red_res = client.post(
        "/api/scan-apk",
        data={"language": "en"},
        files={
            "file": (
                "RTO-eChallan-Notice-v4.apk",
                red_buf.read(),
                "application/vnd.android.package-archive",
            )
        },
    )
    assert red_res.status_code == 200
    red_body = red_res.json()
    assert red_body["verdict"] == "RED"
    assert red_body["riskLevel"] == "HIGH_RISK"
    assert red_body["packageName"] == "com.rto.echallan.fake"
    short_names = {p["shortName"] for p in red_body["dangerousPermissions"]}
    assert {
        "READ_SMS",
        "RECEIVE_SMS",
        "SYSTEM_ALERT_WINDOW",
        "BIND_ACCESSIBILITY_SERVICE",
        "READ_CONTACTS",
    }.issubset(short_names)
    assert len(red_body["flaggedCombinations"]) >= 3
    assert "OTP" in red_body["explanation"]

    # 4. Safe minimal APK -> GREEN
    safe_manifest = (
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
        'package="com.example.simplecalc">'
        '<application android:label="Simple Calc"/>'
        '</manifest>'
    )
    green_buf = io.BytesIO()
    with zipfile.ZipFile(green_buf, "w") as zf:
        zf.writestr("AndroidManifest.xml", safe_manifest)
    green_buf.seek(0)

    green_res = client.post(
        "/api/scan-apk",
        data={"language": "en"},
        files={
            "file": (
                "SimpleCalc.apk",
                green_buf.read(),
                "application/vnd.android.package-archive",
            )
        },
    )
    assert green_res.status_code == 200
    green_body = green_res.json()
    assert green_body["verdict"] == "GREEN"
    assert green_body["riskLevel"] == "SAFE"
    assert green_body["packageName"] == "com.example.simplecalc"

    # 5. Real compiled binary AXML AndroidManifest.xml parsed directly by androguard -> RED
    import struct

    def build_binary_axml(package_name: str, permissions: list[str]) -> bytes:
        strings = [
            "http://schemas.android.com/apk/res/android",
            "manifest",
            "package",
            "uses-permission",
            "name",
            package_name,
        ] + permissions
        str_data = bytearray()
        offsets = []
        for s in strings:
            offsets.append(len(str_data))
            b = s.encode("utf-8")
            str_data.append(len(s))
            str_data.append(len(b))
            str_data.extend(b)
            str_data.append(0)
        while len(str_data) % 4:
            str_data.append(0)
        sp_header_size = 28
        offsets_bytes = b"".join(struct.pack("<I", o) for o in offsets)
        strings_start = sp_header_size + len(offsets_bytes)
        sp_size = strings_start + len(str_data)
        sp_chunk = (
            struct.pack(
                "<HHIIIIII",
                0x0001,
                sp_header_size,
                sp_size,
                len(strings),
                0,
                0x0100,
                strings_start,
                0,
            )
            + offsets_bytes
            + str_data
        )

        def start_elem(name_idx: int, attrs: list[tuple[int, int, int]]) -> bytes:
            ab = bytearray()
            for ns, n, v in attrs:
                ab.extend(struct.pack("<IIIHBBi", ns, n, v, 8, 0, 3, v))
            ext = (
                struct.pack(
                    "<IIHHHHHH", 0xFFFFFFFF, name_idx, 20, 20, len(attrs), 0, 0, 0
                )
                + ab
            )
            node = struct.pack("<HHIII", 0x0102, 16, 16 + len(ext), 1, 0xFFFFFFFF)
            return node + ext

        def end_elem(name_idx: int) -> bytes:
            return struct.pack("<HHIIIII", 0x0103, 16, 24, 1, 0xFFFFFFFF, 0xFFFFFFFF, name_idx)

        body = bytearray()
        body.extend(start_elem(1, [(0xFFFFFFFF, 2, 5)]))
        for i in range(len(permissions)):
            body.extend(start_elem(3, [(0, 4, 6 + i)]))
            body.extend(end_elem(3))
        body.extend(end_elem(1))
        total = 8 + len(sp_chunk) + len(body)
        return struct.pack("<HHI", 0x0003, 8, total) + sp_chunk + body

    axml_bytes = build_binary_axml(
        "com.rto.echallan.trojan",
        [
            "android.permission.READ_SMS",
            "android.permission.RECEIVE_SMS",
            "android.permission.SYSTEM_ALERT_WINDOW",
            "android.permission.BIND_ACCESSIBILITY_SERVICE",
        ],
    )
    bin_buf = io.BytesIO()
    with zipfile.ZipFile(bin_buf, "w") as zf:
        zf.writestr("AndroidManifest.xml", axml_bytes)
    bin_buf.seek(0)

    bin_res = client.post(
        "/api/scan-apk",
        data={"language": "en"},
        files={
            "file": (
                "RTO-Trojan.apk",
                bin_buf.read(),
                "application/vnd.android.package-archive",
            )
        },
    )
    assert bin_res.status_code == 200
    bin_body = bin_res.json()
    assert bin_body["inspectorLibrary"] == "androguard"
    assert bin_body["packageName"] == "com.rto.echallan.trojan"
    assert bin_body["verdict"] == "RED"
    assert bin_body["riskLevel"] == "HIGH_RISK"
    assert len(bin_body["flaggedCombinations"]) >= 2


def test_sqlite_stats_endpoint():
    import sqlite3
    from database import DB_PATH

    assert DB_PATH.exists()
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cols = [row[1] for row in conn.execute("PRAGMA table_info(scan_logs)").fetchall()]
        assert cols == ["id", "timestamp", "scan_type", "scam_category", "risk_level"]
    finally:
        conn.close()

    before = client.get("/api/stats")
    assert before.status_code == 200
    before_body = before.json()
    before_total = before_body["summary"]["totalScans"]

    # Verify Chart.js shapes
    assert before_body["riskDistributionChart"]["labels"] == ["High Risk", "Caution", "Safe"]
    assert len(before_body["riskDistributionChart"]["datasets"][0]["data"]) == 3
    assert before_body["scanTypeChart"]["labels"] == ["text", "url", "image", "audio", "apk"]
    assert len(before_body["dailyTrendChart"]["labels"]) == 7
    assert len(before_body["dailyTrendChart"]["datasets"]) == 3

    # Trigger one URL scan and confirm count increments without storing raw text
    client.post(
        "/api/scan-text",
        json={"text": "Pay immediately at http://bescom-verify.top/pay", "language": "en"},
    )
    after = client.get("/api/stats")
    assert after.status_code == 200
    after_body = after.json()
    assert after_body["summary"]["totalScans"] == before_total + 1
    assert after_body["recentMetadata"][0]["scanType"] == "url"


def test_url_inspector_and_redirect_chain():
    import asyncio
    import httpx
    import url_inspector

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method in ("HEAD", "POST")
        if str(request.url) == "https://tinyurl.com/epfo-kyc":
            return httpx.Response(
                302,
                headers={"Location": "https://epf0-claim-verify.loan/kyc-update.apk"},
            )
        if str(request.url) == "https://epf0-claim-verify.loan/kyc-update.apk":
            return httpx.Response(
                200,
                headers={"Content-Type": "application/vnd.android.package-archive"},
            )
        if str(request.url) == url_inspector.URLHAUS_API_URL:
            return httpx.Response(
                200,
                json={"query_status": "ok", "threat": "malware_download", "tags": ["apk", "banker"]},
            )
        return httpx.Response(404)

    async def run_check():
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(
            transport=transport, follow_redirects=True, timeout=5.0
        ) as mock_client:
            inspections = await url_inspector.inspect_urls_in_text(
                "Update your EPFO KYC immediately via https://tinyurl.com/epfo-kyc",
                http_client=mock_client,
            )
        assert len(inspections) == 1
        item = inspections[0]
        assert item["isShortener"] is True
        assert item["originalUrl"] == "https://tinyurl.com/epfo-kyc"
        assert item["finalUrl"] == "https://epf0-claim-verify.loan/kyc-update.apk"
        assert item["redirectChain"] == [
            "https://tinyurl.com/epfo-kyc",
            "https://epf0-claim-verify.loan/kyc-update.apk",
        ]
        assert "→" in item["chainSummary"]
        joined_flags = " | ".join(item["redFlags"])
        assert "Redirect mismatch" in joined_flags
        assert ".apk" in joined_flags
        assert ".loan" in joined_flags
        assert "EPFO" in joined_flags
        assert "URLhaus" in joined_flags
        assert item["urlhausStatus"] == "listed"

    asyncio.run(run_check())


def test_evasion_hardening():
    import asyncio
    import wave
    import cv2
    import httpx
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    import audio_scanner
    import url_inspector

    # 1. @ credential masking + Punycode / IDN homograph + 3-hop redirect (Mobile UA)
    def multi_hop_handler(request: httpx.Request) -> httpx.Response:
        assert "Mobile" in request.headers.get("User-Agent", "")
        url_str = str(request.url)
        if url_str == "https://evil-phish.top/step1":
            return httpx.Response(302, headers={"Location": "https://bit.ly/hop2"})
        if url_str == "https://bit.ly/hop2":
            return httpx.Response(302, headers={"Location": "https://xn--sb-via.xyz/kyc.zip"})
        if url_str == "https://xn--sb-via.xyz/kyc.zip":
            return httpx.Response(200)
        return httpx.Response(404)

    async def run_url_hardening():
        transport = httpx.MockTransport(multi_hop_handler)
        async with httpx.AsyncClient(
            transport=transport, follow_redirects=True, max_redirects=10, timeout=5.0
        ) as mock_client:
            # Includes @ credential-masking prefix
            inspections = await url_inspector.inspect_urls_in_text(
                "Verify SBI at https://sbi.co.in@evil-phish.top/step1",
                http_client=mock_client,
            )
        assert len(inspections) == 1
        item = inspections[0]
        assert len(item["redirectChain"]) >= 3
        sec = item["securityFlags"]
        assert "Credential-masking @ prefix" in sec
        assert "Multi-hop redirect" in sec
        assert "Punycode domain" in sec
        assert "Direct .zip download" in sec
        assert "High-risk TLD (.xyz)" in sec

    asyncio.run(run_url_hardening())

    # 2. Leetspeak normalizer (@->a, 0->o, 1->i, $->s, 3->e) & security_flags
    leet_res = client.post(
        "/api/scan-text",
        json={
            "text": "CBI d1g1t@l @rr3$t w@rr@nt! P@y 0tp 1mm3d1@t3ly & st@y 0n v1d30 c@ll.",
            "language": "en",
        },
    )
    assert leet_res.status_code == 200
    leet_body = leet_res.json()
    assert leet_body["riskLevel"] == "HIGH_RISK"
    assert "Leetspeak obfuscation" in leet_body["security_flags"]
    assert leet_body["layers"]["rules"]["leetspeakNormalized"] is True
    assert leet_body["layers"]["rules"]["bucketCount"] >= 2

    # 3. QR code detection + OpenCV OCR preprocessing (grayscale, 2x upscale, adaptive threshold)
    qr_encoder = cv2.QRCodeEncoder.create()
    qr_mat = qr_encoder.encode("http://bescom-verify.top/pay.apk")
    qr_mat_resized = cv2.resize(qr_mat, (220, 220), interpolation=cv2.INTER_NEAREST)
    qr_pil = Image.fromarray(qr_mat_resized).convert("RGB")

    canvas = Image.new("RGB", (680, 420), (255, 255, 255))
    canvas.paste(qr_pil, (420, 90))
    draw = ImageDraw.Draw(canvas)
    from pathlib import Path

    arial = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
    font = ImageFont.truetype(str(arial), 24) if arial.exists() else ImageFont.load_default(size=20)
    draw.text((25, 110), "BESCOM URGENT\nScan QR to pay\nimmediately!", fill=(0, 0, 0), font=font, spacing=12)

    img_buf = io.BytesIO()
    canvas.save(img_buf, format="PNG")
    img_res = client.post(
        "/api/scan-image",
        data={"language": "en"},
        files={"file": ("qr_scam.png", img_buf.getvalue(), "image/png")},
    )
    assert img_res.status_code == 200
    img_body = img_res.json()
    assert "http://bescom-verify.top/pay.apk" in img_body["qrUrls"]
    assert "QR code URL" in img_body["security_flags"]
    assert "2x_upscale" in img_body["preprocessingApplied"]
    assert "adaptive_threshold" in img_body["preprocessingApplied"]
    assert img_body["riskLevel"] == "HIGH_RISK"

    # 4. Audio preprocessing to normalized 16kHz mono WAV
    raw_buf = io.BytesIO()
    t = np.linspace(0, 0.25, int(44100 * 0.25), endpoint=False)
    quiet_stereo = np.column_stack([
        (np.sin(2 * np.pi * 440 * t) * 1000).astype(np.int16),
        (np.sin(2 * np.pi * 440 * t) * 1000).astype(np.int16),
    ])
    with wave.open(raw_buf, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(quiet_stereo.tobytes())

    processed_wav, was_pre = audio_scanner.preprocess_audio_to_16khz_mono_wav(
        raw_buf.getvalue(), "quiet_stereo.wav"
    )
    assert was_pre is True
    with wave.open(io.BytesIO(processed_wav), "rb") as out_wf:
        assert out_wf.getnchannels() == 1
        assert out_wf.getframerate() == 16000
        frames = np.frombuffer(out_wf.readframes(out_wf.getnframes()), dtype=np.int16)
        assert int(np.max(np.abs(frames))) > 25000  # Normalized up from 1000

    # 5. Tall scrolling screenshot vertical tiling check
    import image_scanner

    tall_img = np.full((2200, 600, 3), 255, dtype=np.uint8)
    tiles, steps = image_scanner.preprocess_image_for_ocr(tall_img)
    assert len(tiles) >= 2
    assert any(s.startswith("vertical_tiling(") for s in steps)


def test_darkweb_check_endpoint():
    import darkweb_checker

    # 1. Invalid email -> 400
    bad_email = client.post(
        "/api/darkweb-check", json={"email": "not-an-email", "language": "en"}
    )
    assert bad_email.status_code == 400

    # 2. Mocked XposedOrNot breach responses for offline sandbox testing
    original_fetch = darkweb_checker.fetch_xposedornot_breaches

    async def fake_fetch_exposed(email: str):
        return {
            "email": email,
            "breachCount": 4,
            "breaches": ["Ixigo", "DominosIndia", "BigBasket", "LinkedIn"],
            "breachDetails": [{"name": "BigBasket", "domain": "bigbasket.com"}],
            "exposedDataTypes": ["Email addresses", "Passwords", "Phone numbers"],
            "firstBreach": "2020",
            "pastesCount": 1,
            "hasWeakPasswordExposure": True,
        }

    async def fake_fetch_clean(email: str):
        return {
            "email": email,
            "breachCount": 0,
            "breaches": [],
            "breachDetails": [],
            "exposedDataTypes": [],
            "firstBreach": "",
            "pastesCount": 0,
            "hasWeakPasswordExposure": False,
        }

    darkweb_checker.fetch_xposedornot_breaches = fake_fetch_exposed
    try:
        res_high = client.post(
            "/api/darkweb-check",
            json={"email": "citizen@example.com", "language": "hi"},
        )
        assert res_high.status_code == 200
        body_high = res_high.json()
        assert body_high["riskLevel"] == "High"
        assert body_high["breachCount"] == 4
        assert len(body_high["recoverySteps"]) == 3
        assert body_high["language"] == "hi"
        assert body_high["summary"]

        darkweb_checker.fetch_xposedornot_breaches = fake_fetch_clean
        res_low = client.post(
            "/api/darkweb-check",
            json={"email": "clean@example.com", "language": "en"},
        )
        assert res_low.status_code == 200
        body_low = res_low.json()
        assert body_low["riskLevel"] == "Low"
        assert body_low["breachCount"] == 0
        assert len(body_low["recoverySteps"]) == 3
    finally:
        darkweb_checker.fetch_xposedornot_breaches = original_fetch


def test_tts_endpoint():
    import edge_tts
    import gtts as gtts_mod

    res_empty = client.post("/api/tts", json={"text": "   ", "language": "en"})
    assert res_empty.status_code == 400

    res_bad_lang = client.post(
        "/api/tts", json={"text": "Warning test", "language": "fr"}
    )
    assert res_bad_lang.status_code == 400

    edge_captured = []
    gtts_captured = []
    original_communicate = edge_tts.Communicate
    original_gtts_cls = gtts_mod.gTTS

    class FakeCommunicate:
        def __init__(self, text, voice, rate="-4%", pitch="+0Hz", **kwargs):
            edge_captured.append((text, voice, rate, pitch))

        async def stream(self):
            yield {"type": "audio", "data": b"ID3\x03\x00EDGE_NEURAL_MP3"}

    class FailingCommunicate:
        def __init__(self, *args, **kwargs):
            pass

        async def stream(self):
            raise ConnectionError("Simulated edge-tts network error")
            yield  # pragma: no cover

    class FakeGTTS:
        def __init__(self, text, lang="en", **kwargs):
            gtts_captured.append((text, lang))

        def write_to_fp(self, fp):
            fp.write(b"ID3\x03\x00FALLBACK_GTTS_MP3")

    edge_tts.Communicate = FakeCommunicate
    gtts_mod.gTTS = FakeGTTS
    try:
        # 1. Verify primary edge-tts neural voices and calm pacing per language
        for lang_code, expected_voice in [
            ("en", "en-IN-PrabhatNeural"),
            ("hi", "hi-IN-MadhurNeural"),
            ("kn", "kn-IN-GaganNeural"),
            ("te", "te-IN-MohanNeural"),
        ]:
            res = client.post(
                "/api/tts",
                json={"text": "Hang up immediately.", "language": lang_code},
            )
            assert res.status_code == 200
            assert res.headers["content-type"].startswith("audio/mpeg")
            assert res.content.startswith(b"ID3\x03\x00EDGE_NEURAL_MP3")
            assert edge_captured[-1] == (
                "Hang up immediately.",
                expected_voice,
                "-4%",
                "+0Hz",
            )
        assert gtts_captured == []

        # 2. Verify silent fallback to gTTS when edge-tts cannot connect
        edge_tts.Communicate = FailingCommunicate
        res_fb = client.post(
            "/api/tts",
            json={"text": "Stay calm and verify.", "language": "kn"},
        )
        assert res_fb.status_code == 200
        assert res_fb.headers["content-type"].startswith("audio/mpeg")
        assert res_fb.content.startswith(b"ID3\x03\x00FALLBACK_GTTS_MP3")
        assert gtts_captured == [("Stay calm and verify.", "kn")]
    finally:
        edge_tts.Communicate = original_communicate
        gtts_mod.gTTS = original_gtts_cls


def test_llm_analyzer_module():
    import asyncio
    import json
    import os
    from groq import APITimeoutError, RateLimitError
    import httpx
    import llm_analyzer

    captured_calls = []

    class FakeCompletions:
        def __init__(self, behavior="ok"):
            self.behavior = behavior

        async def create(self, **kwargs):
            captured_calls.append(kwargs)
            if self.behavior == "timeout":
                req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
                raise APITimeoutError(request=req)
            if self.behavior == "ratelimit":
                req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
                resp = httpx.Response(429, request=req)
                raise RateLimitError("rate limited", response=resp, body={})

            class Msg:
                content = json.dumps(
                    {
                        "scam_type": "Digital Arrest Scam",
                        "llm_risk_score": 96,
                        "explanation": "ಇದು ನಕಲಿ ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ವಂಚನೆಯಾಗಿದೆ. ಪೊಲೀಸರು ಅಥವಾ CBI ಎಂದಿಗೂ ವೀಡಿಯೊ ಕರೆಯಲ್ಲಿ ಹಣ ಕೇಳುವುದಿಲ್ಲ.",
                        "red_flags": [
                            "Fake CBI video call threat",
                            "Secrecy demand",
                            "Immediate bail transfer demand",
                        ],
                        "recommended_action": "ತಕ್ಷಣ ಕರೆಯನ್ನು ಕಡಿತಗೊಳಿಸಿ ಮತ್ತು 1930 ಸಹಾಯವಾಣಿಗೆ ಕರೆ ಮಾಡಿ.",
                    },
                    ensure_ascii=False,
                )

            class Choice:
                message = Msg()

            class Completion:
                choices = [Choice()]

            return Completion()

    class FakeChat:
        def __init__(self, behavior):
            self.completions = FakeCompletions(behavior)

    class FakeAsyncGroq:
        def __init__(self, behavior="ok"):
            self.chat = FakeChat(behavior)

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

    orig_factory = llm_analyzer._create_async_groq_client
    orig_key = os.environ.get("GROQ_API_KEY")
    os.environ["GROQ_API_KEY"] = "gsk_test_dummy_key_for_unit_test"

    try:
        # 1. Successful call verifies model, json_object, temperature=0.1, and 5 exact keys
        llm_analyzer._create_async_groq_client = lambda api_key: FakeAsyncGroq("ok")
        res = asyncio.run(
            llm_analyzer.analyze_with_llm(
                text="CBI officer says digital arrest warrant issued. Stay on video call.",
                heuristic_flags=["2 Psychological Triggers: Fear/Authority, Secrecy"],
                url_report={},
                language="kn",
            )
        )
        assert set(res.keys()) == {
            "scam_type",
            "llm_risk_score",
            "explanation",
            "red_flags",
            "recommended_action",
        }
        assert res["scam_type"] == "Digital Arrest Scam"
        assert isinstance(res["llm_risk_score"], int) and res["llm_risk_score"] == 96
        assert len(res["red_flags"]) <= 4
        assert captured_calls[0]["model"] == "llama-3.3-70b-versatile"
        assert captured_calls[0]["response_format"] == {"type": "json_object"}
        assert captured_calls[0]["temperature"] == 0.1

        # 2. Timeout falls back cleanly to local ML + rule-based explanation
        llm_analyzer._create_async_groq_client = lambda api_key: FakeAsyncGroq("timeout")
        timeout_res = asyncio.run(
            llm_analyzer.analyze_with_llm(
                text="URGENT BESCOM power will be disconnected tonight. Pay http://bescom-pay.top/bill",
                heuristic_flags=["Urgency", "Fear/Authority"],
                url_report={"urls": ["http://bescom-pay.top/bill"]},
                language="hi",
            )
        )
        assert set(timeout_res.keys()) == {
            "scam_type",
            "llm_risk_score",
            "explanation",
            "red_flags",
            "recommended_action",
        }
        assert timeout_res["llm_risk_score"] >= 70
        assert len(timeout_res["red_flags"]) <= 4
        assert timeout_res["recommended_action"]

        # 3. Rate limit falls back cleanly across languages (te)
        llm_analyzer._create_async_groq_client = lambda api_key: FakeAsyncGroq("ratelimit")
        rate_res = asyncio.run(
            llm_analyzer.analyze_with_llm(
                text="Download RTO_Challan.apk immediately to avoid warrant arrest.",
                heuristic_flags=["Malicious .apk link"],
                url_report={},
                language="te",
            )
        )
        assert set(rate_res.keys()) == {
            "scam_type",
            "llm_risk_score",
            "explanation",
            "red_flags",
            "recommended_action",
        }
        assert rate_res["scam_type"] == "Malicious APK Lure"
    finally:
        llm_analyzer._create_async_groq_client = orig_factory
        if orig_key is None:
            os.environ.pop("GROQ_API_KEY", None)
        else:
            os.environ["GROQ_API_KEY"] = orig_key


def test_chat_endpoint():
    import os
    from groq import APITimeoutError
    import httpx
    import llm_analyzer

    res_empty = client.post("/api/chat", json={"message": "   ", "language": "en"})
    assert res_empty.status_code == 400

    class FakeCompletions:
        def __init__(self, fail=False):
            self.fail = fail

        async def create(self, **kwargs):
            if self.fail:
                req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
                raise APITimeoutError(request=req)

            class Msg:
                content = "ಇದು ನಕಲಿ ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ಕರೆ. ತಕ್ಷಣ ಕರೆ ಕಡಿತಗೊಳಿಸಿ 1930 ಗೆ ಕರೆ ಮಾಡಿ."

            class Choice:
                message = Msg()

            class Completion:
                choices = [Choice()]

            return Completion()

    class FakeChat:
        def __init__(self, fail=False):
            self.completions = FakeCompletions(fail=fail)

    class FakeAsyncGroq:
        def __init__(self, fail=False):
            self.chat = FakeChat(fail=fail)

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

    orig_factory = llm_analyzer._create_async_groq_client
    orig_key = os.environ.get("GROQ_API_KEY")
    os.environ["GROQ_API_KEY"] = "gsk_test_dummy_key_for_unit_test"

    try:
        llm_analyzer._create_async_groq_client = lambda api_key: FakeAsyncGroq(fail=False)
        res_ok = client.post(
            "/api/chat",
            json={
                "message": "Someone on Skype claims to be CBI Digital Arrest",
                "history": [{"role": "user", "content": "Hello"}],
                "language": "kn",
            },
        )
        assert res_ok.status_code == 200
        body_ok = res_ok.json()
        assert body_ok["usedGroq"] is True
        assert body_ok["language"] == "kn"
        assert "1930" in body_ok["reply"]

        llm_analyzer._create_async_groq_client = lambda api_key: FakeAsyncGroq(fail=True)
        res_fb = client.post(
            "/api/chat",
            json={"message": "Is RTO_Challan.apk safe?", "history": [], "language": "hi"},
        )
        assert res_fb.status_code == 200
        body_fb = res_fb.json()
        assert body_fb["usedGroq"] is False
        assert body_fb["language"] == "hi"
        assert "1930" in body_fb["reply"]
    finally:
        llm_analyzer._create_async_groq_client = orig_factory
        if orig_key is None:
            os.environ.pop("GROQ_API_KEY", None)
        else:
            os.environ["GROQ_API_KEY"] = orig_key


def test_whatsapp_alert_module():
    import os
    from twilio.base.exceptions import TwilioRestException
    import whatsapp_alert

    assert whatsapp_alert.format_whatsapp_phone("9845011223") == (
        "whatsapp:+919845011223",
        "919845011223",
    )
    assert whatsapp_alert.format_whatsapp_phone("+91 98450-11223") == (
        "whatsapp:+919845011223",
        "919845011223",
    )
    assert whatsapp_alert.format_whatsapp_phone("whatsapp:+919845011223") == (
        "whatsapp:+919845011223",
        "919845011223",
    )

    import json
    captured = []

    class FakeMessages:
        def __init__(self, fail_mode="none"):
            self.fail_mode = fail_mode

        def create(self, from_, to, body=None, content_sid=None, content_variables=None):
            captured.append(
                {
                    "from_": from_,
                    "to": to,
                    "body": body,
                    "content_sid": content_sid,
                    "content_variables": content_variables,
                }
            )
            if self.fail_mode == "fail_all":
                raise TwilioRestException(
                    status=400,
                    uri="/Messages.json",
                    msg="Unable to create record: ContentSid Required",
                    code=21654,
                )
            if self.fail_mode == "fail_body_only" and body is not None:
                raise TwilioRestException(
                    status=400,
                    uri="/Messages.json",
                    msg="Outside 24-hour session window (63016)",
                    code=63016,
                )

            class Msg:
                sid = "SM1234567890"
                status = "queued"

            return Msg()

    class FakeClient:
        def __init__(self, sid, token, fail_mode="none"):
            assert sid == "AC_TEST_SID"
            assert token == "TEST_TOKEN"
            self.messages = FakeMessages(fail_mode=fail_mode)

    orig_factory = whatsapp_alert._create_twilio_client
    orig_sid = os.environ.get("TWILIO_ACCOUNT_SID")
    orig_tok = os.environ.get("TWILIO_AUTH_TOKEN")
    orig_from = os.environ.get("TWILIO_WHATSAPP_FROM")
    orig_csid = os.environ.get("TWILIO_CONTENT_SID")
    os.environ["TWILIO_ACCOUNT_SID"] = "AC_TEST_SID"
    os.environ["TWILIO_AUTH_TOKEN"] = "TEST_TOKEN"
    os.environ["TWILIO_WHATSAPP_FROM"] = "whatsapp:+17372508034"
    os.environ.pop("TWILIO_CONTENT_SID", None)

    try:
        # 1. Success across supported languages (en, kn, hi, te)
        whatsapp_alert._create_twilio_client = lambda s, t: FakeClient(s, t, fail_mode="none")
        for lang_code in ("en", "kn", "hi", "te"):
            res = whatsapp_alert.send_twilio_whatsapp_sos(
                family_phone="9845011223",
                user_name="Ramesh",
                scam_type="CBI Digital Arrest",
                language=lang_code,
            )
            assert res["sent"] is True
            assert res["sid"] == "SM1234567890"
            assert res["to"] == "whatsapp:+919845011223"
            assert res["from"] == "whatsapp:+17372508034"
            assert res["fallbackUrl"].startswith("https://wa.me/919845011223?text=")
            assert "Ramesh" in res["message"]
            assert "CBI Digital Arrest" in res["message"]
            assert "1930" in res["message"]
        assert len(captured) == 4

        # 1b. Auto-prepend whatsapp: when TWILIO_WHATSAPP_FROM lacks prefix in .env
        for raw_from in ("+17372508034", "17372508034", "WHATSAPP:+17372508034"):
            os.environ["TWILIO_WHATSAPP_FROM"] = raw_from
            res_prefix = whatsapp_alert.send_twilio_whatsapp_sos(
                family_phone="9353420193",
                user_name="Aanya",
                scam_type="Digital Arrest",
                language="en",
            )
            assert res_prefix["sent"] is True
            assert captured[-1]["from_"] == "whatsapp:+17372508034"
            assert captured[-1]["to"] == "whatsapp:+919353420193"
        os.environ["TWILIO_WHATSAPP_FROM"] = "whatsapp:+17372508034"

        # 1c. Automatic ContentSid retry when body send raises 63016 / ContentSid Required
        os.environ["TWILIO_CONTENT_SID"] = "HX_TEST_TEMPLATE_123"
        whatsapp_alert._create_twilio_client = lambda s, t: FakeClient(
            s, t, fail_mode="fail_body_only"
        )
        res_retry = whatsapp_alert.send_twilio_whatsapp_sos(
            family_phone="9353420193",
            user_name="Aanya",
            scam_type="Digital Arrest Call",
            language="en",
        )
        assert res_retry["sent"] is True
        assert res_retry["sid"] == "SM1234567890"
        assert captured[-1]["content_sid"] == "HX_TEST_TEMPLATE_123"
        assert json.loads(captured[-1]["content_variables"]) == {
            "1": "EMERGENCY CYBER SCAM SOS",
            "2": "Call immediately - Digital Arrest alert",
        }

        # 2. If both body and ContentSid fail, return friendly fallback without raw Twilio errors
        whatsapp_alert._create_twilio_client = lambda s, t: FakeClient(
            s, t, fail_mode="fail_all"
        )
        res_fb = whatsapp_alert.send_twilio_whatsapp_sos(
            family_phone="+919845011223",
            user_name="Ananya",
            scam_type="Digital Arrest",
            language="kn",
        )
        assert res_fb["sent"] is False
        assert res_fb["status"] == "fallback"
        assert res_fb["fallbackUrl"].startswith("https://wa.me/919845011223?text=")
        assert "sandbox" in res_fb["error"].lower()
        assert "Unable to create record" not in res_fb["error"]
    finally:
        whatsapp_alert._create_twilio_client = orig_factory
        if orig_sid is None:
            os.environ.pop("TWILIO_ACCOUNT_SID", None)
        else:
            os.environ["TWILIO_ACCOUNT_SID"] = orig_sid
        if orig_tok is None:
            os.environ.pop("TWILIO_AUTH_TOKEN", None)
        else:
            os.environ["TWILIO_AUTH_TOKEN"] = orig_tok
        if orig_from is None:
            os.environ.pop("TWILIO_WHATSAPP_FROM", None)
        else:
            os.environ["TWILIO_WHATSAPP_FROM"] = orig_from
        if orig_csid is None:
            os.environ.pop("TWILIO_CONTENT_SID", None)
        else:
            os.environ["TWILIO_CONTENT_SID"] = orig_csid


def test_sos_alert_endpoint():
    import sqlite3
    import database
    import whatsapp_alert

    res_invalid = client.post(
        "/api/sos-alert",
        json={"family_phone": "123", "language": "en"},
    )
    assert res_invalid.status_code == 400

    orig_send = whatsapp_alert.send_twilio_whatsapp_sos
    stats_before = client.get("/api/stats").json()["summary"]
    total_before = stats_before["totalScans"]
    sos_before = stats_before.get("sosAlertsCount", 0)

    try:
        # 1. Twilio success path
        whatsapp_alert.send_twilio_whatsapp_sos = lambda phone, user_name, scam_type, language="en": {
            "sent": True,
            "status": "queued",
            "sid": "SM_LIVE_998877",
            "to": "whatsapp:+919845011223",
            "from": "whatsapp:+17372508034",
            "language": language,
            "message": f"SOS for {user_name}",
            "fallbackUrl": "https://wa.me/919845011223?text=SOS",
            "error": None,
        }
        res_sent = client.post(
            "/api/sos-alert",
            json={
                "family_phone": "9845011223",
                "user_name": "Kiran",
                "scam_type": "Digital Arrest",
                "language": "kn",
            },
        )
        assert res_sent.status_code == 200
        body_sent = res_sent.json()
        assert body_sent["status"] == "sent"
        assert body_sent["message_sid"] == "SM_LIVE_998877"
        assert body_sent["wa_url"] == "https://wa.me/919845011223?text=SOS"
        assert "whatsapp:+919845011223" in body_sent["detail"]

        # 2. Fallback path (e.g., sandbox opt-in error)
        whatsapp_alert.send_twilio_whatsapp_sos = lambda phone, user_name, scam_type, language="en": {
            "sent": False,
            "status": "fallback",
            "sid": None,
            "to": "whatsapp:+919845011223",
            "from": "whatsapp:+17372508034",
            "language": language,
            "message": "SOS fallback",
            "fallbackUrl": "https://wa.me/919845011223?text=SOS%20fallback",
            "error": "Number is not opted-in to sandbox",
        }
        res_fb = client.post(
            "/api/sos-alert",
            json={"family_phone": "9845011223"},
        )
        assert res_fb.status_code == 200
        body_fb = res_fb.json()
        assert body_fb["status"] == "fallback"
        assert body_fb["message_sid"] == ""
        assert body_fb["wa_url"].startswith("https://wa.me/919845011223?text=")
        assert "sandbox" in body_fb["detail"]

        # 3. Verify anonymized SQLite logging in scam_stats.db and Live Dashboard ticker
        stats_after = client.get("/api/stats").json()["summary"]
        assert stats_after["totalScans"] >= total_before + 2
        assert stats_after.get("sosAlertsCount", 0) >= sos_before + 2

        conn = sqlite3.connect(str(database.DB_PATH))
        try:
            row = conn.execute(
                "SELECT scam_type, delivery_status, language FROM sos_alerts ORDER BY id DESC LIMIT 1"
            ).fetchone()
            assert row is not None
            assert row[1] == "fallback"
            # Confirm zero PII stored in sos_alerts or scan_logs
            scan_row = conn.execute(
                "SELECT scam_category FROM scan_logs ORDER BY id DESC LIMIT 1"
            ).fetchone()
            assert scan_row is not None
            assert "9845011223" not in scan_row[0]
        finally:
            conn.close()

        dash = client.get("/api/dashboard").json()
        assert any(item["id"].startswith("SOS-") for item in dash["liveTicker"])
    finally:
        whatsapp_alert.send_twilio_whatsapp_sos = orig_send


def test_translate_endpoint():
    import os
    from groq import APITimeoutError
    import httpx
    import llm_analyzer

    res_empty = client.post("/api/translate", json={"text": "   ", "target_language": "kn"})
    assert res_empty.status_code == 400

    class FakeCompletions:
        def __init__(self, fail=False):
            self.fail = fail

        async def create(self, **kwargs):
            if self.fail:
                req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
                raise APITimeoutError(request=req)

            class Msg:
                content = "ಇದು ನಕಲಿ ಸಂದೇಶವಾಗಿದೆ. ತಕ್ಷಣ 1930 ಗೆ ಕರೆ ಮಾಡಿ."

            class Choice:
                message = Msg()

            class Completion:
                choices = [Choice()]

            return Completion()

    class FakeChat:
        def __init__(self, fail=False):
            self.completions = FakeCompletions(fail=fail)

    class FakeAsyncGroq:
        def __init__(self, fail=False):
            self.chat = FakeChat(fail=fail)

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

    orig_factory = llm_analyzer._create_async_groq_client
    orig_key = os.environ.get("GROQ_API_KEY")
    os.environ["GROQ_API_KEY"] = "gsk_test_dummy_key_for_unit_test"

    try:
        llm_analyzer._create_async_groq_client = lambda api_key: FakeAsyncGroq(fail=False)
        res_ok = client.post(
            "/api/translate",
            json={"text": "This is a fake message. Call 1930.", "target_language": "kn"},
        )
        assert res_ok.status_code == 200
        body_ok = res_ok.json()
        assert body_ok["usedGroq"] is True
        assert body_ok["targetLanguage"] == "kn"
        assert "1930" in body_ok["translatedText"]

        llm_analyzer._create_async_groq_client = lambda api_key: FakeAsyncGroq(fail=True)
        res_fb = client.post(
            "/api/translate",
            json={"text": "Original alert text.", "target_language": "hi"},
        )
        assert res_fb.status_code == 200
        body_fb = res_fb.json()
        assert body_fb["usedGroq"] is False
        assert body_fb["translatedText"] == "Original alert text."
    finally:
        llm_analyzer._create_async_groq_client = orig_factory
        if orig_key is None:
            os.environ.pop("GROQ_API_KEY", None)
        else:
            os.environ["GROQ_API_KEY"] = orig_key


if __name__ == "__main__":
    test_health_and_cors()
    test_analyze_json_text()
    test_analyze_multipart_apk()
    test_dashboard_endpoint()
    test_auth_endpoints()
    test_cors_preflight_and_media_uploads()
    test_scan_text_three_layers()
    test_scan_image_ocr()
    test_scan_audio_endpoint()
    test_scan_apk_endpoint()
    test_sqlite_stats_endpoint()
    test_url_inspector_and_redirect_chain()
    test_evasion_hardening()
    test_darkweb_check_endpoint()
    test_tts_endpoint()
    test_llm_analyzer_module()
    test_chat_endpoint()
    test_whatsapp_alert_module()
    test_sos_alert_endpoint()
    test_translate_endpoint()
    print("ALL_TESTS_PASSED")
