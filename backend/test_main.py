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
    from telemetry import _format_indian_number

    # 1. Empty isolated DB starts with zero records and clean empty collections
    empty_res = client.get("/api/dashboard")
    assert empty_res.status_code == 200
    empty_body = empty_res.json()
    assert empty_body["isDemoData"] is False
    assert empty_body["dataSource"] == "database"
    assert empty_body["kpis"]["totalScans"] == "0"
    assert empty_body["categories"] == []
    assert empty_body["liveTicker"] == []
    assert len(empty_body["riskBreakdown"]) == 3

    # 2. Log scans across categories and verify /api/dashboard matches real DB counts
    client.post(
        "/api/scan-text",
        json={"text": "CBI Digital Arrest Warrant: transfer bail money immediately http://fake-cbi.top", "language": "en"},
    )
    client.post(
        "/api/scan-text",
        json={"text": "Your Swiggy delivery will arrive in 10 minutes.", "language": "en"},
    )

    stats_body = client.get("/api/stats").json()
    expected_total = _format_indian_number(stats_body["summary"]["totalScans"])

    res = client.get("/api/dashboard")
    assert res.status_code == 200
    body = res.json()
    assert "kpis" in body
    assert body["isDemoData"] is False
    assert body["dataSource"] == "database"
    assert body["kpis"]["totalScans"] == expected_total
    assert stats_body["summary"]["totalScans"] == 2
    assert 1 <= len(body["categories"]) <= 4
    assert len(body["riskBreakdown"]) == 3
    assert 2 <= len(body["liveTicker"]) <= 3
    assert any(item["id"].startswith("DB-") for item in body["liveTicker"])


def test_auth_endpoints():
    # Auth endpoints must be safely disabled (HTTP 501) without OTP backdoors or demo bypasses
    req_otp = client.post("/api/auth/request-otp", json={"phone": "+919876543210"})
    assert req_otp.status_code == 501

    verify_bypass = client.post(
        "/api/auth/verify-otp", json={"phone": "+919876543210", "otp": "123456"}
    )
    assert verify_bypass.status_code == 501

    login_demo = client.post(
        "/api/auth/login", json={"email": "demo@kavach.in", "password": "kavach123"}
    )
    assert login_demo.status_code == 501

    login_bad = client.post(
        "/api/auth/login", json={"email": "user@example.com", "password": "anypassword"}
    )
    assert login_bad.status_code == 501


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

    # Valid WebP screenshot upload must be accepted consistently with frontend rules
    webp_buf = io.BytesIO()
    img.save(webp_buf, format="WEBP")
    webp_buf.seek(0)
    webp_res = client.post(
        "/api/scan-image",
        data={"language": "en"},
        files={"file": ("scam_notice.webp", webp_buf.read(), "image/webp")},
    )
    assert webp_res.status_code == 200
    assert "ARREST" in webp_res.json()["extractedText"].upper() or "CBI" in webp_res.json()["extractedText"].upper()

    # Oversized screenshot (> 5 MB) must be rejected with HTTP 400
    oversized_img = client.post(
        "/api/scan-image",
        files={"file": ("huge.png", b"\x89PNG" + b"0" * (5 * 1024 * 1024 + 128), "image/png")},
    )
    assert oversized_img.status_code == 400
    assert "5 MB" in oversized_img.json()["detail"]

    # Corrupt image bytes with valid extension must return HTTP 400 cleanly
    corrupt_img = client.post(
        "/api/scan-image",
        files={"file": ("broken.webp", b"not-a-real-webp-file", "image/webp")},
    )
    assert corrupt_img.status_code == 400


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

    # Reject oversized audio (> 15 MB)
    oversized_audio = client.post(
        "/api/scan-audio",
        files={"file": ("huge.mp3", b"ID3" + b"0" * (15 * 1024 * 1024 + 128), "audio/mpeg")},
    )
    assert oversized_audio.status_code == 400
    assert "15 MB" in oversized_audio.json()["detail"]

    # Mock Groq Whisper transcription for offline sandbox test
    original_transcribe = audio_scanner.transcribe_audio_with_groq

    async def fake_transcribe(file_bytes: bytes, filename: str):
        assert len(file_bytes) > 0
        assert filename.endswith((".mp3", ".wav", ".ogg", ".m4a", ".webm"))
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
            ("call.webm", "audio/webm"),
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
    from sqlalchemy import inspect
    from database import get_engine, log_scan_metadata

    engine = get_engine()
    insp = inspect(engine)
    cols = [col["name"] for col in insp.get_columns("scan_logs")]
    assert cols == ["id", "timestamp", "scan_type", "scam_category", "risk_level"]

    before = client.get("/api/stats")
    assert before.status_code == 200
    before_body = before.json()
    before_total = before_body["summary"]["totalScans"]

    # Verify Chart.js shapes on 6 scan categories
    assert before_body["riskDistributionChart"]["labels"] == ["High Risk", "Caution", "Safe"]
    assert len(before_body["riskDistributionChart"]["datasets"][0]["data"]) == 3
    assert before_body["scanTypeChart"]["labels"] == ["text", "url", "image", "audio", "call", "apk"]
    assert len(before_body["scanTypeChart"]["datasets"][0]["data"]) == 6
    assert len(before_body["dailyTrendChart"]["labels"]) == 7
    assert len(before_body["dailyTrendChart"]["datasets"]) == 3

    # Log one URL scan via API and verify increment without storing raw text
    client.post(
        "/api/scan-text",
        json={"text": "Pay immediately at http://bescom-verify.top/pay", "language": "en"},
    )
    after = client.get("/api/stats")
    assert after.status_code == 200
    after_body = after.json()
    assert after_body["summary"]["totalScans"] == before_total + 1
    assert after_body["recentMetadata"][0]["scanType"] == "url"

    # Log all remaining 5 scan types and confirm every channel count increments accurately
    for stype in ("text", "image", "audio", "call", "apk"):
        log_scan_metadata(stype, f"Sample {stype}", "CAUTION")  # type: ignore[arg-type]

    all_six = client.get("/api/stats").json()
    assert all_six["summary"]["totalScans"] == before_total + 6
    assert all_six["scanTypeChart"]["datasets"][0]["data"] == [1, 1, 1, 1, 1, 1]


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

    async def fake_public_dns(host: str, port: int):
        return ["93.184.216.34"]

    async def run_check():
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(
            transport=transport, follow_redirects=False, timeout=5.0
        ) as mock_client:
            inspections = await url_inspector.inspect_urls_in_text(
                "Update your EPFO KYC immediately via https://tinyurl.com/epfo-kyc",
                http_client=mock_client,
                dns_resolver=fake_public_dns,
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

    async def fake_public_dns(host: str, port: int):
        return ["93.184.216.34"]

    async def run_url_hardening():
        transport = httpx.MockTransport(multi_hop_handler)
        async with httpx.AsyncClient(
            transport=transport, follow_redirects=False, timeout=5.0
        ) as mock_client:
            # Includes @ credential-masking prefix
            inspections = await url_inspector.inspect_urls_in_text(
                "Verify SBI at https://sbi.co.in@evil-phish.top/step1",
                http_client=mock_client,
                dns_resolver=fake_public_dns,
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
    orig_model = os.environ.get("GROQ_TEXT_MODEL")
    os.environ["GROQ_API_KEY"] = "gsk_test_dummy_key_for_unit_test"
    os.environ.pop("GROQ_TEXT_MODEL", None)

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
        if orig_model is None:
            os.environ.pop("GROQ_TEXT_MODEL", None)
        else:
            os.environ["GROQ_TEXT_MODEL"] = orig_model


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
    orig_model = os.environ.get("GROQ_TEXT_MODEL")
    os.environ["GROQ_API_KEY"] = "gsk_test_dummy_key_for_unit_test"
    os.environ.pop("GROQ_TEXT_MODEL", None)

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
        if orig_model is None:
            os.environ.pop("GROQ_TEXT_MODEL", None)
        else:
            os.environ["GROQ_TEXT_MODEL"] = orig_model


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
    from sqlalchemy import select
    import database
    from database import ScanLog, SosAlert, get_engine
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

        # 3. Verify anonymized DB logging via SQLAlchemy and Live Dashboard ticker
        stats_after = client.get("/api/stats").json()["summary"]
        assert stats_after["totalScans"] >= total_before + 2
        assert stats_after.get("sosAlertsCount", 0) >= sos_before + 2

        with get_engine().connect() as conn:
            row = conn.execute(
                select(SosAlert.scam_type, SosAlert.delivery_status, SosAlert.language)
                .order_by(SosAlert.id.desc())
                .limit(1)
            ).fetchone()
            assert row is not None
            assert row[1] == "fallback"
            scan_row = conn.execute(
                select(ScanLog.scam_category).order_by(ScanLog.id.desc()).limit(1)
            ).fetchone()
            assert scan_row is not None
            assert "9845011223" not in scan_row[0]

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
    orig_model = os.environ.get("GROQ_TEXT_MODEL")
    os.environ["GROQ_API_KEY"] = "gsk_test_dummy_key_for_unit_test"
    os.environ.pop("GROQ_TEXT_MODEL", None)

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
        if orig_model is None:
            os.environ.pop("GROQ_TEXT_MODEL", None)
        else:
            os.environ["GROQ_TEXT_MODEL"] = orig_model


def test_health_database_readiness_and_degraded(monkeypatch):
    import main

    ok_res = client.get("/health")
    assert ok_res.status_code == 200
    ok_body = ok_res.json()
    assert ok_body["status"] == "ok"
    assert ok_body["database"]["status"] == "ok"
    assert ok_body["database"]["dialect"] == "sqlite"

    # Simulated DB failure must report 503 degraded cleanly without exposing secrets/DSN
    monkeypatch.setattr(
        main,
        "check_db_health",
        lambda: {"status": "error", "dialect": "unavailable"},
    )
    err_res = client.get("/health")
    assert err_res.status_code == 503
    err_body = err_res.json()
    assert err_body["status"] == "degraded"
    assert err_body["database"]["status"] == "error"
    assert "sqlite:///" not in str(err_body).lower()
    assert "postgresql://" not in str(err_body).lower()


def test_empty_db_and_optional_seed_config(tmp_path, monkeypatch):
    from database import get_chartjs_stats, init_db

    fresh_db = tmp_path / "fresh_zero.db"
    monkeypatch.setenv("ENABLE_DB_SEED", "false")
    init_db(db_path=fresh_db, seed=False)

    empty_stats = get_chartjs_stats(db_path=fresh_db)
    assert empty_stats["summary"]["totalScans"] == 0
    assert empty_stats["summary"]["highRiskCount"] == 0
    assert empty_stats["summary"]["sosAlertsCount"] == 0
    assert empty_stats["recentMetadata"] == []

    # Opt-in seeding populates sample rows cleanly only when enabled
    seeded_db = tmp_path / "seeded.db"
    monkeypatch.setenv("ENABLE_DB_SEED", "true")
    init_db(db_path=seeded_db)
    seeded_stats = get_chartjs_stats(db_path=seeded_db)
    assert seeded_stats["summary"]["totalScans"] == 7


def test_reported_numbers_crud_privacy_and_concurrency():
    from concurrent.futures import ThreadPoolExecutor
    from sqlalchemy import select
    from database import (
        ReportedNumber,
        get_engine,
        get_reported_number_count,
        hash_phone_key,
        increment_reported_number,
    )

    raw_number = "+919876501234"
    assert get_reported_number_count(raw_number) == 0

    def bump(_idx: int) -> int:
        return increment_reported_number(
            phone_key=raw_number,
            display_number="+91 98765 01234",
            scam_type="Digital Arrest Call",
            country_code="+91",
            region="Karnataka",
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(bump, range(8)))

    assert max(results) == 8
    assert get_reported_number_count(raw_number) == 8

    # Verify stored DB row protects raw phone number (hashed key + masked display)
    with get_engine().connect() as conn:
        row = conn.execute(
            select(ReportedNumber.phone_key, ReportedNumber.display_number)
        ).fetchone()
    assert row is not None
    assert row[0] == hash_phone_key(raw_number)
    assert raw_number not in row[0]
    assert "9876501234" not in row[1]
    assert row[1].endswith("1234")


def test_transaction_rollback_and_sos_db_failure_resilience(monkeypatch):
    import pytest
    from sqlalchemy import func, select
    from sqlalchemy.exc import OperationalError
    from database import ScanLog, SosAlert, get_engine, log_sos_alert
    import main
    import whatsapp_alert

    # 1. Atomicity check: if ScanLog insert fails inside log_sos_alert, SosAlert rolls back too
    orig_scan_insert = ScanLog.__table__.insert

    def fail_scan_insert(*args, **kwargs):
        raise OperationalError("INSERT scan_logs", {}, Exception("simulated disk error"))

    monkeypatch.setattr(ScanLog.__table__, "insert", fail_scan_insert)
    with pytest.raises(OperationalError):
        log_sos_alert("Digital Arrest", delivery_status="sent", language="en")
    monkeypatch.setattr(ScanLog.__table__, "insert", orig_scan_insert)

    with get_engine().connect() as conn:
        sos_cnt = conn.execute(select(func.count()).select_from(SosAlert)).scalar_one()
        scan_cnt = conn.execute(select(func.count()).select_from(ScanLog)).scalar_one()
    assert sos_cnt == 0
    assert scan_cnt == 0

    # 2. Resilience check: /api/sos-alert still returns 200 + wa_url if DB write fails temporarily
    monkeypatch.setattr(
        whatsapp_alert,
        "send_twilio_whatsapp_sos",
        lambda phone, user_name, scam_type, language="en": {
            "sent": False,
            "status": "fallback",
            "sid": None,
            "to": "whatsapp:+919845011223",
            "from": "whatsapp:+17372508034",
            "language": language,
            "message": "Emergency SOS",
            "fallbackUrl": "https://wa.me/919845011223?text=Emergency%20SOS",
            "error": "Sandbox fallback",
        },
    )

    def broken_log_sos(*args, **kwargs):
        raise OperationalError("INSERT sos_alerts", {}, Exception("db down"))

    monkeypatch.setattr(main, "log_sos_alert", broken_log_sos)
    res = client.post(
        "/api/sos-alert",
        json={"family_phone": "9845011223", "scam_type": "Digital Arrest", "language": "en"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "fallback"
    assert body["wa_url"].startswith("https://wa.me/919845011223")


def test_alembic_upgrade_and_downgrade(tmp_path):
    from pathlib import Path
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, inspect

    alembic_db = tmp_path / "alembic_verify.db"
    cfg = Config(str(Path(__file__).resolve().parent / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{alembic_db.resolve()}")

    command.upgrade(cfg, "head")
    eng = create_engine(f"sqlite:///{alembic_db.resolve()}", future=True)
    try:
        tables = set(inspect(eng).get_table_names())
        assert {"scan_logs", "sos_alerts", "reported_numbers", "alembic_version"}.issubset(tables)
    finally:
        eng.dispose()

    command.downgrade(cfg, "base")
    eng = create_engine(f"sqlite:///{alembic_db.resolve()}", future=True)
    try:
        tables_after = set(inspect(eng).get_table_names())
        assert "scan_logs" not in tables_after
        assert "sos_alerts" not in tables_after
        assert "reported_numbers" not in tables_after
    finally:
        eng.dispose()

    command.upgrade(cfg, "head")
    eng = create_engine(f"sqlite:///{alembic_db.resolve()}", future=True)
    try:
        assert {"scan_logs", "sos_alerts", "reported_numbers"}.issubset(
            set(inspect(eng).get_table_names())
        )
    finally:
        eng.dispose()


def test_postgres_dialect_sql_compilation():
    from datetime import datetime, timezone
    from sqlalchemy.dialects import postgresql
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    from sqlalchemy.schema import CreateTable
    from database import ReportedNumber, ScanLog, SosAlert

    pg_dialect = postgresql.dialect()
    scan_ddl = str(CreateTable(ScanLog.__table__).compile(dialect=pg_dialect))
    sos_ddl = str(CreateTable(SosAlert.__table__).compile(dialect=pg_dialect))
    rep_ddl = str(CreateTable(ReportedNumber.__table__).compile(dialect=pg_dialect))

    assert "BIGSERIAL" in scan_ddl or "BIGINT" in scan_ddl
    assert "TIMESTAMP WITH TIME ZONE" in scan_ddl
    assert "ck_scan_logs_scan_type" in scan_ddl
    assert "ck_sos_alerts_delivery_status" in sos_ddl
    assert "CHARACTER VARYING(64)" in rep_ddl or "VARCHAR(64)" in rep_ddl

    now = datetime.now(timezone.utc)
    upsert_sql = str(
        pg_insert(ReportedNumber)
        .values(
            phone_key="a" * 64,
            display_number="+91 ******1234",
            report_count=1,
            last_scam_type="Digital Arrest",
            country_code="+91",
            region="Karnataka",
            last_reported_at=now,
        )
        .on_conflict_do_update(
            index_elements=[ReportedNumber.phone_key],
            set_={"report_count": ReportedNumber.report_count + 1},
        )
        .compile(dialect=pg_dialect)
    )
    assert "ON CONFLICT (phone_key) DO UPDATE SET" in upsert_sql


def test_sqlite_to_target_migration_idempotency(tmp_path):
    import sqlite3
    from sqlalchemy import create_engine, func, select
    from database import ReportedNumber, ScanLog, SosAlert, hash_phone_key
    from migrate_sqlite_to_pg import migrate_sqlite_to_target

    src_db = tmp_path / "source.db"
    dst_db = tmp_path / "target.db"

    # Build a synthetic source SQLite DB matching historical layout (legacy string dates + plaintext phone)
    conn = sqlite3.connect(str(src_db))
    try:
        conn.execute(
            "CREATE TABLE scan_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, scan_type TEXT, scam_category TEXT, risk_level TEXT)"
        )
        conn.execute(
            "CREATE TABLE sos_alerts (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, scam_type TEXT, delivery_status TEXT, language TEXT)"
        )
        conn.execute(
            "CREATE TABLE reported_numbers (phone_key TEXT PRIMARY KEY, display_number TEXT, report_count INTEGER, last_scam_type TEXT, country_code TEXT, region TEXT, last_reported_at TEXT)"
        )
        # 1) Legacy starter seed row (id=1) -> should be filtered by default
        conn.execute(
            "INSERT INTO scan_logs (timestamp, scan_type, scam_category, risk_level) VALUES ('2026-12-01T10:00:00Z', 'text', 'Digital Arrest (Fake CBI / Police)', 'HIGH_RISK')"
        )
        # 2) Paired pytest SOS artifact burst -> should be filtered by default
        conn.execute(
            "INSERT INTO sos_alerts (timestamp, scam_type, delivery_status, language) VALUES ('2026-12-14T04:10:24Z', 'Digital Arrest', 'sent', 'kn')"
        )
        conn.execute(
            "INSERT INTO sos_alerts (timestamp, scam_type, delivery_status, language) VALUES ('2026-12-14T04:10:24Z', 'Suspected Cyber Scam', 'fallback', 'en')"
        )
        # 3) Genuine historical records -> MUST migrate
        conn.execute(
            "INSERT INTO scan_logs (timestamp, scan_type, scam_category, risk_level) VALUES ('2026-12-10T11:22:33Z', 'url', 'Fake BESCOM / Utility Bill', 'HIGH_RISK')"
        )
        conn.execute(
            "INSERT INTO sos_alerts (timestamp, scam_type, delivery_status, language) VALUES ('2026-12-11T09:15:00Z', 'UPI Fraud', 'sent', 'hi')"
        )
        conn.execute(
            "INSERT INTO reported_numbers VALUES ('+919988776655', '+91 99887 76655', 4, 'Cyber Extortion', '+91', 'Karnataka', '2026-12-11T09:16:00Z')"
        )
        conn.execute(
            "INSERT INTO reported_numbers VALUES ('+919845011223', '+91 98450 11223', 2, 'Sample Test Caller', '+91', 'Karnataka', '2026-12-11T09:17:00Z')"
        )
        conn.commit()
    finally:
        conn.close()

    target_url = f"sqlite:///{dst_db.resolve()}"

    # Dry-run leaves target non-existent and distinguishes genuine vs seed vs test
    dry = migrate_sqlite_to_target(source_path=src_db, target_url=target_url, dry_run=True)
    assert dry["dryRun"] is True
    assert dry["classification"]["scan_logs"]["genuine"] == 1
    assert dry["classification"]["scan_logs"]["seed"] == 1
    assert dry["classification"]["sos_alerts"]["genuine"] == 1
    assert dry["classification"]["sos_alerts"]["likely_test"] == 2
    assert dry["classification"]["reported_numbers"]["genuine"] == 1
    assert dry["classification"]["reported_numbers"]["likely_test"] == 1
    assert not dst_db.exists()

    # Run actual migration -> migrates only genuine records + hashes/masks phone number
    run1 = migrate_sqlite_to_target(source_path=src_db, target_url=target_url, dry_run=False)
    assert run1["inserted"] == {"scan_logs": 1, "sos_alerts": 1, "reported_numbers": 1}
    assert run1["targetCounts"] == {"scan_logs": 1, "sos_alerts": 1, "reported_numbers": 1}

    eng = create_engine(target_url, future=True)
    try:
        with eng.connect() as tconn:
            rep = tconn.execute(select(ReportedNumber.phone_key, ReportedNumber.display_number)).fetchone()
            assert rep is not None
            assert rep[0] == hash_phone_key("+919988776655")
            assert "9988776655" not in rep[1]
            assert rep[1].endswith("6655")
    finally:
        eng.dispose()

    # Re-run must be idempotent (0 duplicates added)
    run2 = migrate_sqlite_to_target(source_path=src_db, target_url=target_url, dry_run=False)
    assert run2["inserted"] == {"scan_logs": 0, "sos_alerts": 0, "reported_numbers": 0}
    assert run2["targetCounts"] == {"scan_logs": 1, "sos_alerts": 1, "reported_numbers": 1}


def test_live_postgresql_if_configured(tmp_path, monkeypatch):
    """
    Full live PostgreSQL verification suite (runs automatically when TEST_POSTGRES_URL is set):
      1. Alembic upgrade head -> schema/types/indexes/constraints inspection -> downgrade base -> upgrade head
      2. QueuePool + pool_pre_ping + /health PostgreSQL readiness
      3. All 6 scan categories, CHECK constraints, UTC TIMESTAMPTZ queries
      4. Atomic SOS transaction + rollback behavior
      5. reported_numbers ON CONFLICT upsert, privacy hashing, concurrent QueuePool increments
      6. Disposable copy SQLite->PostgreSQL dry-run, migration, idempotency, sequence advancement, rollback
    """
    import os
    import shutil
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path
    import pytest
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import func, inspect, select, text
    from sqlalchemy.exc import IntegrityError, OperationalError
    from sqlalchemy.pool import QueuePool

    import database
    from database import (
        DB_PATH,
        ReportedNumber,
        ScanLog,
        SosAlert,
        dispose_all_engines,
        get_chartjs_stats,
        get_engine,
        get_reported_number_count,
        hash_phone_key,
        increment_reported_number,
        log_scan_metadata,
        log_sos_alert,
        set_test_database_url,
    )
    import migrate_sqlite_to_pg
    from migrate_sqlite_to_pg import migrate_sqlite_to_target

    pg_url = os.getenv("TEST_POSTGRES_URL", "").strip()
    if not pg_url:
        pytest.skip("TEST_POSTGRES_URL not configured; skipping live PostgreSQL execution.")

    normalized_pg_url = database.normalize_database_url(pg_url)
    cfg = Config(str(Path(__file__).resolve().parent / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", normalized_pg_url)

    # Ensure clean base before testing upgrade head -> downgrade base -> upgrade head
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")

    set_test_database_url(normalized_pg_url)
    try:
        pg_engine = get_engine()
        assert pg_engine.dialect.name == "postgresql"
        assert isinstance(pg_engine.pool, QueuePool)
        assert pg_engine.pool._pre_ping is True

        # Verify PostgreSQL schema, types, indexes, constraints via Inspector + pg_catalog
        insp = inspect(pg_engine)
        assert {"scan_logs", "sos_alerts", "reported_numbers", "alembic_version"}.issubset(
            set(insp.get_table_names())
        )
        scan_cols = {c["name"]: c for c in insp.get_columns("scan_logs")}
        assert getattr(scan_cols["timestamp"]["type"], "timezone", False) is True
        assert "idx_scan_logs_ts" in {ix["name"] for ix in insp.get_indexes("scan_logs")}
        assert "idx_sos_alerts_ts" in {ix["name"] for ix in insp.get_indexes("sos_alerts")}
        scan_checks = {ck["name"] for ck in insp.get_check_constraints("scan_logs")}
        assert {"ck_scan_logs_scan_type", "ck_scan_logs_risk_level"}.issubset(scan_checks)

        # Verify downgrade -> upgrade cycle cleanly drops and restores tables
        dispose_all_engines()
        command.downgrade(cfg, "base")
        set_test_database_url(normalized_pg_url)
        assert "scan_logs" not in set(inspect(get_engine()).get_table_names())
        dispose_all_engines()
        command.upgrade(cfg, "head")
        set_test_database_url(normalized_pg_url)
        pg_engine = get_engine()

        # Verify /health endpoint reports live PostgreSQL dialect
        health_res = client.get("/health")
        assert health_res.status_code == 200
        assert health_res.json()["database"] == {"status": "ok", "dialect": "postgresql"}

        # Verify all 6 scan categories & CHECK constraints
        for stype in ("text", "url", "image", "audio", "call", "apk"):
            log_scan_metadata(stype, f"PG Check {stype}", "HIGH_RISK")  # type: ignore[arg-type]

        with pytest.raises(IntegrityError):
            with pg_engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO scan_logs (timestamp, scan_type, scam_category, risk_level) "
                        "VALUES (NOW(), 'invalid_channel', 'Bad Type', 'HIGH_RISK')"
                    )
                )

        stats_body = client.get("/api/stats").json()
        assert stats_body["summary"]["totalScans"] == 6
        assert stats_body["scanTypeChart"]["labels"] == ["text", "url", "image", "audio", "call", "apk"]
        assert stats_body["scanTypeChart"]["datasets"][0]["data"] == [1, 1, 1, 1, 1, 1]

        dash_body = client.get("/api/dashboard").json()
        assert dash_body["isDemoData"] is False
        assert dash_body["dataSource"] == "database"
        assert dash_body["kpis"]["totalScans"] == "6"

        # Verify atomic SOS commit and rollback on failure
        log_sos_alert("Digital Arrest PG", delivery_status="sent", language="kn")
        with pg_engine.connect() as conn:
            assert conn.execute(select(func.count()).select_from(SosAlert)).scalar_one() == 1
            assert conn.execute(select(func.count()).select_from(ScanLog)).scalar_one() == 7

        orig_scan_insert = ScanLog.__table__.insert
        monkeypatch.setattr(
            ScanLog.__table__,
            "insert",
            lambda *a, **kw: (_ for _ in ()).throw(OperationalError("INSERT", {}, Exception("pg rollback"))),
        )
        with pytest.raises(OperationalError):
            log_sos_alert("Should Rollback", delivery_status="fallback", language="en")
        monkeypatch.setattr(ScanLog.__table__, "insert", orig_scan_insert)

        with pg_engine.connect() as conn:
            assert conn.execute(select(func.count()).select_from(SosAlert)).scalar_one() == 1
            assert conn.execute(select(func.count()).select_from(ScanLog)).scalar_one() == 7

        # Verify PostgreSQL ON CONFLICT DO UPDATE concurrency & privacy hashing
        raw_caller = "+919800012345"
        with ThreadPoolExecutor(max_workers=4) as pool:
            counts = list(
                pool.map(
                    lambda _: increment_reported_number(
                        phone_key=raw_caller,
                        display_number="+91 98000 12345",
                        scam_type="PG Concurrency Test",
                        country_code="+91",
                        region="Karnataka",
                    ),
                    range(8),
                )
            )
        assert max(counts) == 8
        assert get_reported_number_count(raw_caller) == 8

        with pg_engine.connect() as conn:
            rep = conn.execute(select(ReportedNumber.phone_key, ReportedNumber.display_number)).fetchone()
            assert rep[0] == hash_phone_key(raw_caller)
            assert "9800012345" not in rep[1]
            assert rep[1].endswith("2345")

        # Disposable copy SQLite -> PostgreSQL migration tests (rollback, migrate, sequences, idempotency)
        dispose_all_engines()
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")
        set_test_database_url(normalized_pg_url)

        disposable_sqlite = tmp_path / "disposable_scam_stats.db"
        shutil.copy2(DB_PATH, disposable_sqlite)

        dry = migrate_sqlite_to_target(
            source_path=disposable_sqlite, target_url=normalized_pg_url, dry_run=True
        )
        planned = dry["plannedWrites"]
        assert planned["scan_logs"] > 0

        # Verify migration transaction rolls back cleanly if mid-migration insert fails
        orig_rep_insert = migrate_sqlite_to_pg.pg_insert
        monkeypatch.setattr(
            migrate_sqlite_to_pg,
            "pg_insert",
            lambda *a, **kw: (_ for _ in ()).throw(OperationalError("PG", {}, Exception("mid-migration failure"))),
        )
        with pytest.raises(OperationalError):
            migrate_sqlite_to_target(source_path=disposable_sqlite, target_url=normalized_pg_url, dry_run=False)
        monkeypatch.setattr(migrate_sqlite_to_pg, "pg_insert", orig_rep_insert)

        with get_engine().connect() as conn:
            assert conn.execute(select(func.count()).select_from(ScanLog)).scalar_one() == 0
            assert conn.execute(select(func.count()).select_from(SosAlert)).scalar_one() == 0

        # Execute actual migration on disposable copy -> verify row counts, timestamps & sequences
        mig1 = migrate_sqlite_to_target(
            source_path=disposable_sqlite, target_url=normalized_pg_url, dry_run=False
        )
        assert mig1["inserted"] == planned
        assert mig1["targetCounts"] == planned

        with get_engine().connect() as conn:
            max_scan_id = int(conn.execute(select(func.max(ScanLog.id))).scalar_one() or 0)
            seq_val = int(
                conn.execute(
                    text("SELECT last_value FROM pg_sequences WHERE sequencename = 'scan_logs_id_seq'")
                ).scalar_one()
            )
            assert seq_val >= max_scan_id

        # Insert new post-migration rows to prove sequence advancement avoids PK collisions
        log_scan_metadata("call", "Post-Migration Live Call", "HIGH_RISK")
        log_sos_alert("Post-Migration SOS", delivery_status="sent", language="en")

        with get_engine().connect() as conn:
            new_max_scan_id = int(conn.execute(select(func.max(ScanLog.id))).scalar_one())
            assert new_max_scan_id > max_scan_id

        # Verify re-running migration is idempotent (0 duplicates added)
        mig2 = migrate_sqlite_to_target(
            source_path=disposable_sqlite, target_url=normalized_pg_url, dry_run=False
        )
        assert mig2["inserted"] == {"scan_logs": 0, "sos_alerts": 0, "reported_numbers": 0}
        assert mig2["targetCounts"]["scan_logs"] == planned["scan_logs"] + 2
        assert mig2["targetCounts"]["sos_alerts"] == planned["sos_alerts"] + 1
        assert mig2["targetCounts"]["reported_numbers"] == planned["reported_numbers"]

        pg_stats = get_chartjs_stats()
        assert pg_stats["summary"]["totalScans"] == planned["scan_logs"] + 2
    finally:
        dispose_all_engines()
        command.downgrade(cfg, "base")


def test_ssrf_url_validation_and_redirect_protection():
    import asyncio
    import socket
    import httpx
    import url_inspector

    async def run_all():
        # 1. Direct private, loopback, CGNAT, link-local, IPv6-mapped & cloud metadata IPs/hosts must NEVER connect
        blocked_urls = [
            "http://127.0.0.1/admin",
            "http://10.0.0.5/internal",
            "http://172.16.10.1/panel",
            "http://192.168.1.1/router",
            "http://169.254.169.254/latest/meta-data/",
            "http://100.100.100.200/latest/meta-data/",
            "http://0.0.0.0:8000/health",
            "http://[::1]/secret",
            "http://[::ffff:127.0.0.1]/admin",
            "http://[::ffff:169.254.169.254]/latest/meta-data/",
            "http://[fe80::1]/linklocal",
            "http://[fd00:ec2::254]/latest/meta-data/",
            "http://localhost:8000/health",
            "http://metadata.google.internal/computeMetadata/v1/",
        ]
        hit_urls = []

        def strict_no_hit_handler(request: httpx.Request) -> httpx.Response:
            hit_urls.append(str(request.url))
            return httpx.Response(200)

        async with httpx.AsyncClient(transport=httpx.MockTransport(strict_no_hit_handler), follow_redirects=False) as c:
            for bad_url in blocked_urls:
                res = await url_inspector.inspect_urls_in_text(f"Check {bad_url}", http_client=c)
                assert len(res) == 1
                assert res[0]["probeBlocked"] is True
                assert res[0]["urlhausStatus"] == "skipped_blocked"
                assert "Unsafe/private destination" in res[0]["securityFlags"]
        assert hit_urls == []

        # 2. Public domain resolving via DNS A / AAAA to mixed or private/metadata IP must be rejected before connect
        async def evil_dns_resolver(host: str, port: int):
            if "v6rebind" in host:
                return ["93.184.216.34", "::1"]
            if "metarebind" in host:
                return ["169.254.169.254"]
            if "faildns" in host:
                raise socket.gaierror("Name resolution failed")
            if "internal-hop" in host:
                return ["10.20.30.40"]
            return ["93.184.216.34"]

        async with httpx.AsyncClient(transport=httpx.MockTransport(strict_no_hit_handler), follow_redirects=False) as c:
            for domain in ("https://v6rebind.top/x", "https://metarebind.top/y", "https://faildns.top/z"):
                res = await url_inspector.inspect_urls_in_text(
                    domain, http_client=c, dns_resolver=evil_dns_resolver
                )
                assert len(res) == 1
                assert res[0]["probeBlocked"] is True
        assert hit_urls == []

        # 3. Redirect from public domain -> blocked internal/metadata/disallowed scheme/malformed Location
        redirect_targets = {
            "https://tinyurl.com/to-imds": "http://169.254.169.254/latest/meta-data/iam/security-credentials/",
            "https://tinyurl.com/to-loopback": "http://127.0.0.1:8000/api/stats",
            "https://tinyurl.com/to-internal-dns": "https://internal-hop.top/secret",
            "https://tinyurl.com/to-file": "file:///etc/passwd",
            "https://tinyurl.com/to-gopher": "gopher://127.0.0.1:6379/_INFO",
            "https://tinyurl.com/to-empty": "",
            "https://tinyurl.com/to-malformed": "https://exa mple.com/bad",
            "https://tinyurl.com/to-nohost": "http://:80/bad",
        }

        # Confirm control characters & invalid ports are rejected directly by syntax validator
        for bad_syntax in (
            "https://example.com/\r\nX-Injected: 1",
            "https://example.com:99999/badport",
            "javascript:alert(1)",
        ):
            _, _, _, err = url_inspector._validate_url_syntax(bad_syntax)
            assert err is not None
        probed_requests = []

        def redirect_handler(request: httpx.Request) -> httpx.Response:
            u = str(request.url)
            probed_requests.append(u)
            if u in redirect_targets:
                return httpx.Response(302, headers={"Location": redirect_targets[u]})
            if u == url_inspector.URLHAUS_API_URL:
                return httpx.Response(200, json={"query_status": "no_results"})
            raise AssertionError(f"Blocked redirect target must NEVER be requested: {u}")

        async with httpx.AsyncClient(transport=httpx.MockTransport(redirect_handler), follow_redirects=False) as c:
            for src in redirect_targets:
                res = await url_inspector.inspect_urls_in_text(
                    f"Click {src}", http_client=c, dns_resolver=evil_dns_resolver
                )
                assert len(res) == 1
                assert res[0]["probeBlocked"] is True
                assert res[0]["urlhausStatus"] == "skipped_blocked"
        assert all(u in redirect_targets for u in probed_requests)

        # 4. Connected peer IP mismatch / DNS rebinding post-connect guard
        def rebind_peer_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, extensions={"remote_ip": "127.0.0.1"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(rebind_peer_handler), follow_redirects=False) as c:
            res = await url_inspector.inspect_urls_in_text(
                "https://tinyurl.com/rebind-peer", http_client=c, dns_resolver=evil_dns_resolver
            )
            assert res[0]["probeBlocked"] is True
            assert "Non-public" in (res[0]["probeBlockReason"] or "") or "mismatch" in (res[0]["probeBlockReason"] or "").lower()

        # 5. Redirect loop (A -> B -> A) must halt safely
        loop_hits = []

        def loop_handler(request: httpx.Request) -> httpx.Response:
            u = str(request.url)
            loop_hits.append(u)
            if u == "https://loop-a.top/1":
                return httpx.Response(302, headers={"Location": "https://loop-b.top/2"})
            if u == "https://loop-b.top/2":
                return httpx.Response(302, headers={"Location": "https://loop-a.top/1"})
            return httpx.Response(404)

        async with httpx.AsyncClient(transport=httpx.MockTransport(loop_handler), follow_redirects=False) as c:
            res = await url_inspector.inspect_urls_in_text(
                "https://loop-a.top/1", http_client=c, dns_resolver=evil_dns_resolver
            )
            assert res[0]["probeBlocked"] is True
            assert "Redirect loop" in res[0]["securityFlags"]
            assert len(loop_hits) == 2

        # 6. Excessive redirect hops (> MAX_REDIRECT_HOPS) must abort cleanly
        excess_hits = []

        def long_chain_handler(request: httpx.Request) -> httpx.Response:
            u = str(request.url)
            excess_hits.append(u)
            step = int(u.rsplit("/hop", 1)[-1])
            return httpx.Response(302, headers={"Location": f"https://hops.top/hop{step + 1}"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(long_chain_handler), follow_redirects=False) as c:
            res = await url_inspector.inspect_urls_in_text(
                "https://hops.top/hop0", http_client=c, dns_resolver=evil_dns_resolver
            )
            assert res[0]["probeBlocked"] is True
            assert "Excessive redirects" in res[0]["securityFlags"]
            assert len(excess_hits) == url_inspector.MAX_REDIRECT_HOPS + 1

        # 7. Anti-DNS-rebinding pinned IP request target builder preserves Host & TLS SNI
        pinned_url, headers, extensions = url_inspector._build_pinned_ip_request_target(
            "https://example.org/login?ref=1",
            "93.184.216.34",
            "example.org",
            "example.org",
        )
        assert pinned_url == "https://93.184.216.34/login?ref=1"
        assert headers["Host"] == "example.org"
        assert extensions["sni_hostname"] == "example.org"

    asyncio.run(run_all())


def test_phase4b_rate_limiting_enforcement_recovery_and_proxy_isolation(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from fastapi.testclient import TestClient
    import database
    import llm_analyzer
    import security
    from main import app

    security._MEMORY_BUCKETS.clear()

    chat_calls = []

    async def fake_chat(message, history, language="en"):
        chat_calls.append(message)
        return {
            "reply": "Hang up immediately.",
            "language": language,
            "model": "mock-groq",
            "usedGroq": True,
        }

    monkeypatch.setattr(llm_analyzer, "chat_with_assistant", fake_chat)
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "60")
    monkeypatch.setenv("RATE_LIMIT_CHAT_MAX", "2")
    monkeypatch.setenv("TRUSTED_PROXIES", "")

    client = TestClient(app)

    # Without trusted proxies, spoofed X-Forwarded-For headers must share the same client bucket
    r1 = client.post(
        "/api/chat",
        json={"message": "Hello 1", "language": "en", "history": []},
        headers={"X-Forwarded-For": "203.0.113.10"},
    )
    assert r1.status_code == 200
    assert r1.headers.get("X-RateLimit-Limit") == "2"
    assert r1.headers.get("X-RateLimit-Remaining") == "1"

    r2 = client.post(
        "/api/chat",
        json={"message": "Hello 2", "language": "en", "history": []},
        headers={"X-Forwarded-For": "203.0.113.99"},
    )
    assert r2.status_code == 200
    assert r2.headers.get("X-RateLimit-Remaining") == "0"

    r3 = client.post(
        "/api/chat",
        json={"message": "Hello 3", "language": "en", "history": []},
        headers={"X-Forwarded-For": "198.51.100.77"},
    )
    assert r3.status_code == 429
    assert int(r3.headers.get("Retry-After", "0")) >= 1
    assert len(chat_calls) == 2

    # Expire window in DB and verify recovery succeeds
    with database.get_engine().begin() as conn:
        expired = datetime.now(timezone.utc) - timedelta(seconds=120)
        conn.execute(
            database.RateLimitBucket.__table__.update().values(window_start=expired)
        )

    r4 = client.post(
        "/api/chat",
        json={"message": "Recovered", "language": "en", "history": []},
    )
    assert r4.status_code == 200
    assert r4.headers.get("X-RateLimit-Remaining") == "1"

    # With a trusted proxy configured, distinct forwarded client IPs get isolated buckets
    monkeypatch.setenv("TRUSTED_PROXIES", "127.0.0.1/32,10.0.0.0/8,testclient")
    # Direct unit test of extract_client_ip right-to-left peeling (ignores spoofed leftmost hop)
    fake_req_from_proxy = SimpleNamespace(
        client=SimpleNamespace(host="10.0.0.5"),
        headers={"x-forwarded-for": "1.2.3.4, 198.51.100.25, 10.0.0.2"},
    )
    assert security.extract_client_ip(fake_req_from_proxy) == "198.51.100.25"

    # Untrusted peer cannot spoof X-Forwarded-For
    monkeypatch.setenv("TRUSTED_PROXIES", "10.0.0.0/8")
    fake_req_untrusted = SimpleNamespace(
        client=SimpleNamespace(host="198.51.100.88"),
        headers={"x-forwarded-for": "198.51.100.1"},
    )
    assert security.extract_client_ip(fake_req_untrusted) == "198.51.100.88"

    # Trusted direct peer isolates client buckets end-to-end
    monkeypatch.setenv("TRUSTED_PROXIES", "10.0.0.0/8")
    monkeypatch.setenv("RATE_LIMIT_SCAN_MAX", "1")
    monkeypatch.setattr(
        security,
        "extract_client_ip",
        lambda req: req.headers.get("x-test-real-ip", "192.0.2.1"),
    )
    scan_a1 = client.post(
        "/api/scan-text",
        json={"text": "Normal meeting tomorrow at 10am.", "language": "en"},
        headers={"x-test-real-ip": "198.51.100.51"},
    )
    assert scan_a1.status_code == 200
    scan_a2 = client.post(
        "/api/scan-text",
        json={"text": "Second request from client A.", "language": "en"},
        headers={"x-test-real-ip": "198.51.100.51"},
    )
    assert scan_a2.status_code == 429

    # Client B remains unthrottled in its separate bucket
    scan_b1 = client.post(
        "/api/scan-text",
        json={"text": "Independent request from client B.", "language": "en"},
        headers={"x-test-real-ip": "198.51.100.52"},
    )
    assert scan_b1.status_code == 200


def test_phase4b_all_limited_endpoints_enforce_429(monkeypatch):
    from fastapi.testclient import TestClient
    import darkweb_checker
    import main
    import security
    import whatsapp_alert

    security._MEMORY_BUCKETS.clear()
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_TTS_MAX", "1")
    monkeypatch.setenv("RATE_LIMIT_DARKWEB_MAX", "1")
    monkeypatch.setenv("RATE_LIMIT_SOS_MAX", "1")

    async def fake_edge_tts(text, lang_code):
        import io
        return io.BytesIO(b"ID3mockmp3bytes")

    async def fake_darkweb(email=None, password=None, language="en"):
        return {
            "email": email or "",
            "checkType": "password",
            "pwnedCount": 0,
            "sha1Prefix": "ABCDE",
            "riskLevel": "Low",
            "breachCount": 0,
            "breaches": [],
            "breachDetails": [],
            "exposedDataTypes": [],
            "pastesCount": 0,
            "summary": "No breaches.",
            "recoverySteps": ["Use MFA."],
            "language": language,
            "usedGroq": False,
            "aiModel": "mock-darkweb",
        }

    def fake_sos(family_phone, user_name, scam_type, language="en"):
        return {
            "sent": False,
            "status": "fallback",
            "sid": None,
            "to": "whatsapp:+919876543210",
            "from": "whatsapp:+17372508034",
            "language": language,
            "message": "SOS",
            "fallbackUrl": "https://wa.me/919876543210?text=SOS",
            "error": None,
        }

    monkeypatch.setattr(main, "_synthesize_edge_tts_mp3", fake_edge_tts)
    monkeypatch.setattr(darkweb_checker, "analyze_darkweb_exposure", fake_darkweb)
    monkeypatch.setattr(whatsapp_alert, "send_twilio_whatsapp_sos", fake_sos)

    client = TestClient(main.app)

    assert client.post("/api/tts", json={"text": "Stay calm", "language": "en"}).status_code == 200
    assert client.post("/api/tts", json={"text": "Stay calm", "language": "en"}).status_code == 429

    assert (
        client.post(
            "/api/darkweb-check",
            json={"password": "CorrectHorseBatteryStaple", "check_type": "password", "language": "en"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/darkweb-check",
            json={"password": "CorrectHorseBatteryStaple", "check_type": "password", "language": "en"},
        ).status_code
        == 429
    )

    assert (
        client.post(
            "/api/sos-alert",
            json={"family_phone": "9876543210", "user_name": "Meera", "scam_type": "Digital Arrest"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/sos-alert",
            json={"family_phone": "9876543210", "user_name": "Meera", "scam_type": "Digital Arrest"},
        ).status_code
        == 429
    )


def test_phase4b_input_validation_rejects_oversized_and_malformed_before_external_calls(monkeypatch):
    from fastapi.testclient import TestClient
    import audio_scanner
    import darkweb_checker
    import image_scanner
    import llm_analyzer
    import main
    import text_scanner
    import whatsapp_alert

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    external_calls = []

    async def fail_if_called(*args, **kwargs):
        external_calls.append("called")
        raise AssertionError("External service must NOT be invoked for invalid/oversized input")

    def sync_fail_if_called(*args, **kwargs):
        external_calls.append("called")
        raise AssertionError("External service must NOT be invoked for invalid/oversized input")

    monkeypatch.setattr(llm_analyzer, "chat_with_assistant", fail_if_called)
    monkeypatch.setattr(llm_analyzer, "translate_text_with_groq", fail_if_called)
    monkeypatch.setattr(main, "_synthesize_edge_tts_mp3", fail_if_called)
    monkeypatch.setattr(main, "_synthesize_tts_mp3", sync_fail_if_called)
    monkeypatch.setattr(darkweb_checker, "analyze_darkweb_exposure", fail_if_called)
    monkeypatch.setattr(whatsapp_alert, "send_twilio_whatsapp_sos", sync_fail_if_called)
    monkeypatch.setattr(text_scanner, "finalize_scan_text_report", fail_if_called)
    monkeypatch.setattr(image_scanner, "extract_text_and_qr_from_image", sync_fail_if_called)
    monkeypatch.setattr(audio_scanner, "transcribe_audio_with_groq", fail_if_called)

    client = TestClient(main.app)

    # 1. Text scan > 8000 chars, unsupported language, or null byte rejected before pipeline
    assert client.post("/api/scan-text", json={"text": "a" * 8001, "language": "en"}).status_code == 400
    assert client.post("/api/scan-text", json={"text": "bad\x00input", "language": "en"}).status_code == 400
    assert client.post("/api/scan-text", json={"text": "hello", "language": "zz"}).status_code == 400
    assert (
        client.post(
            "/api/scan-text",
            json={"text": "hello", "language": "en", "phone_number": "9" * 40},
        ).status_code
        == 400
    )

    # 2. /api/analyze malformed JSON & schema-invalid payload return 400/422 cleanly, oversized rejected
    assert client.post("/api/analyze", content=b"{bad-json", headers={"content-type": "application/json"}).status_code == 400
    assert client.post("/api/analyze", json={"type": "unknown", "content": "hi"}).status_code == 422
    assert client.post("/api/analyze", json={"type": "text", "content": "x" * 8001, "language": "en"}).status_code == 400

    # 3. Chat > 2000 chars and oversized history rejected before calling Groq
    assert client.post("/api/chat", json={"message": "m" * 2001, "language": "en", "history": []}).status_code == 400
    oversized_history = [{"role": "user", "content": "hi"} for _ in range(13)]
    assert client.post("/api/chat", json={"message": "help", "language": "en", "history": oversized_history}).status_code == 400

    # 4. TTS strictly enforces <= 2000 chars before edge-tts/gTTS
    assert client.post("/api/tts", json={"text": "t" * 2001, "language": "en"}).status_code == 400

    # 5. Dark web invalid email, oversized email (> 254), and oversized password (> 512)
    assert client.post("/api/darkweb-check", json={"email": "not-an-email", "check_type": "email"}).status_code == 400
    long_email = ("a" * 250) + "@example.com"
    assert client.post("/api/darkweb-check", json={"email": long_email, "check_type": "email"}).status_code == 400
    assert client.post("/api/darkweb-check", json={"password": "p" * 513, "check_type": "password"}).status_code == 400

    # 6. SOS validation (oversized phone / newline injection / oversized user_name)
    assert client.post("/api/sos-alert", json={"family_phone": "9" * 30}).status_code == 400
    assert client.post("/api/sos-alert", json={"family_phone": "9876543210", "user_name": "Bob\nEvil"}).status_code == 400
    assert client.post("/api/sos-alert", json={"family_phone": "9876543210", "scam_type": "S" * 101}).status_code == 400

    # 7. Existing image (5 MB), audio (15 MB), and APK (50 MB) upload size limits remain enforced
    assert (
        client.post(
            "/api/scan-image",
            files={"file": ("big.png", b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024 + 16), "image/png")},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/scan-audio",
            files={"file": ("big.mp3", b"ID3" + b"0" * (15 * 1024 * 1024 + 16), "audio/mpeg")},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/scan-apk",
            files={"file": ("big.apk", b"PK\x03\x04" + b"0" * (50 * 1024 * 1024 + 16), "application/vnd.android.package-archive")},
        ).status_code
        == 400
    )

    assert external_calls == []


def test_phase4b_error_sanitization_hides_secrets_and_tracebacks(monkeypatch):
    from fastapi.testclient import TestClient
    import audio_scanner
    import darkweb_checker
    import image_scanner
    import main

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    secret_marker = "SECRET_TOKEN_gsk_LEAK_12345"
    secret_path = "/Users/private/secrets/keys.json"

    def fail_ocr(*_args, **_kwargs):
        raise RuntimeError(f"EasyOCR failed reading {secret_path} with {secret_marker}")

    async def fail_whisper(file_bytes, filename):
        raise ConnectionError(f"Groq Whisper auth failed key={secret_marker} at {secret_path}")

    async def fail_darkweb(email=None, password=None, language="en"):
        raise RuntimeError(f"Upstream XposedOrNot {secret_path} token={secret_marker}")

    async def fail_edge_tts(text, lang_code):
        raise RuntimeError(f"edge failure {secret_marker}")

    def fail_gtts(text, lang_code):
        raise RuntimeError(f"gtts traceback {secret_path} {secret_marker}")

    async def fail_unhandled(*args, **kwargs):
        raise ZeroDivisionError(f"DB_PASS={secret_marker} path={secret_path}")

    monkeypatch.setattr(image_scanner, "extract_text_and_qr_from_image", fail_ocr)
    monkeypatch.setattr(audio_scanner, "transcribe_audio_with_groq", fail_whisper)
    monkeypatch.setattr(darkweb_checker, "analyze_darkweb_exposure", fail_darkweb)
    monkeypatch.setattr(main, "_synthesize_edge_tts_mp3", fail_edge_tts)
    monkeypatch.setattr(main, "_synthesize_tts_mp3", fail_gtts)

    client = TestClient(main.app, raise_server_exceptions=False)

    # 1. Image OCR 500 hides paths/tokens
    img_res = client.post(
        "/api/scan-image",
        files={"file": ("shot.png", b"\x89PNG\r\n\x1a\nfakebytes", "image/png")},
    )
    assert img_res.status_code == 500
    assert secret_marker not in img_res.text and secret_path not in img_res.text

    # 2. Audio Whisper 502 hides upstream API errors/tokens
    aud_res = client.post(
        "/api/scan-audio",
        files={"file": ("clip.mp3", b"ID3fakebytes", "audio/mpeg")},
    )
    assert aud_res.status_code == 502
    assert secret_marker not in aud_res.text and secret_path not in aud_res.text

    # 3. Dark Web 502 hides upstream error text
    dw_res = client.post(
        "/api/darkweb-check",
        json={"password": "ValidPassword123", "check_type": "password", "language": "en"},
    )
    assert dw_res.status_code == 502
    assert secret_marker not in dw_res.text and secret_path not in dw_res.text

    # 4. TTS 502 hides internal TTS stack/key details
    tts_res = client.post("/api/tts", json={"text": "Stay calm", "language": "en"})
    assert tts_res.status_code == 502
    assert secret_marker not in tts_res.text and secret_path not in tts_res.text

    # 5. Global unhandled 500 handler returns sanitized message without stack traces or secrets
    monkeypatch.setattr(main, "_run_scan_text_pipeline", fail_unhandled)
    unhandled_res = client.post(
        "/api/scan-text", json={"text": "Normal text check", "language": "en"}
    )
    assert unhandled_res.status_code == 500
    assert unhandled_res.json()["detail"] == "An unexpected internal error occurred. Please try again later."
    assert secret_marker not in unhandled_res.text and secret_path not in unhandled_res.text


def test_phase4c_kannada_telugu_and_mixed_ocr(monkeypatch):
    import json
    from types import SimpleNamespace
    from PIL import Image
    from fastapi.testclient import TestClient
    import image_scanner
    import llm_analyzer
    import main

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    # Create a tiny valid PNG sample screenshot
    sample_img = Image.new("RGB", (320, 120), color=(255, 255, 255))
    buf = io.BytesIO()
    sample_img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    class StubEnHiReader:
        def __init__(self, lines):
            self._lines = lines

        def readtext(self, tile, detail=0, paragraph=True):
            return list(self._lines)

    # 1. Mixed Kannada + English screenshot via Vision OCR fallback when local kannada.pth is missing
    monkeypatch.setenv("GROQ_API_KEY", "gsk_mock_vision_test")
    monkeypatch.setattr(image_scanner, "_has_local_easyocr_weights", lambda lang: lang == "hi")
    monkeypatch.setattr(
        image_scanner,
        "_get_easyocr_reader",
        lambda langs=("en", "hi"), download_enabled=None: StubEnHiReader(["BESCOM Alert"]),
    )

    class FakeVisionClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    payload = {
                        "extractedText": "ನಿಮ್ಮ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ರಾತ್ರಿ 9:30ಕ್ಕೆ ಕಡಿತಗೊಳ್ಳುತ್ತದೆ\nUpdate bill urgently at http://bescom-pay.top/pay",
                        "detectedLanguages": ["kn", "en"],
                    }
                    return SimpleNamespace(
                        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
                    )

    monkeypatch.setattr(image_scanner, "_create_vision_client", lambda _key: FakeVisionClient())

    client = TestClient(main.app)
    kn_res = client.post(
        "/api/scan-image",
        data={"language": "kn", "vision_consent": "true"},
        files={"file": ("bescom_kn.png", png_bytes, "image/png")},
    )
    assert kn_res.status_code == 200
    kn_body = kn_res.json()
    assert "groq_vision" in kn_body["ocrEngine"]
    assert "kn" in kn_body["ocrLanguages"]
    assert "en" in kn_body["ocrLanguages"]
    assert kn_body["ocrSucceeded"] is True
    assert kn_body["ocrWarning"] is None
    assert "ಕಡಿತಗೊಳ್ಳುತ್ತದೆ" in kn_body["extractedText"]
    assert "BESCOM Alert" in kn_body["extractedText"]

    # 2. Telugu screenshot via locally available Telugu EasyOCR weights
    class StubRegReader:
        def readtext(self, tile, detail=0, paragraph=True):
            return ["మీ SBI ఖాతా బ్లాక్ అవుతుంది\nVerify KYC immediately at http://sbi-kyc.top"]

    monkeypatch.setattr(image_scanner, "_has_local_easyocr_weights", lambda lang: lang in ("hi", "te"))
    reader_calls = []

    def stub_te_reader(langs=("en", "hi"), download_enabled=None):
        reader_calls.append(tuple(langs))
        return StubRegReader() if "te" in langs else StubEnHiReader(["Urgent Bank Notice"])

    monkeypatch.setattr(image_scanner, "_get_easyocr_reader", stub_te_reader)

    te_res = client.post(
        "/api/scan-image",
        data={"language": "te"},
        files={"file": ("sbi_te.png", png_bytes, "image/png")},
    )
    assert te_res.status_code == 200
    te_body = te_res.json()
    assert te_body["ocrEngine"] == "easyocr"
    assert "te" in te_body["ocrLanguages"]
    assert te_body["ocrSucceeded"] is True
    assert te_body["ocrWarning"] is None
    assert "ఖాతా బ్లాక్" in te_body["extractedText"]
    assert "Verify KYC immediately" in te_body["extractedText"]
    assert reader_calls == [("en", "te")]

    # 3. Honest failure reporting: when Kannada/Telugu OCR & Vision fallback are unavailable
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(image_scanner, "_has_local_easyocr_weights", lambda lang: lang == "hi")
    monkeypatch.setattr(
        image_scanner,
        "_get_easyocr_reader",
        lambda langs=("en", "hi"), download_enabled=None: StubEnHiReader([]),
    )

    fail_kn_res = client.post(
        "/api/scan-image",
        data={"language": "kn"},
        files={"file": ("unreadable_kn.png", png_bytes, "image/png")},
    )
    assert fail_kn_res.status_code == 200
    fail_kn_body = fail_kn_res.json()
    assert "kn" not in fail_kn_body["ocrLanguages"]
    assert fail_kn_body["ocrSucceeded"] is False
    assert fail_kn_body["ocrWarning"]
    assert "Kannada OCR" in fail_kn_body["ocrWarning"]

    # 4. When all OCR engines fail completely, return sanitized 500
    def broken_reader(*args, **kwargs):
        raise RuntimeError("EasyOCR engine broken")

    def broken_tess(*args, **kwargs):
        raise RuntimeError("Tesseract missing")

    monkeypatch.setattr(image_scanner, "_get_easyocr_reader", broken_reader)
    monkeypatch.setattr(image_scanner, "_extract_with_pytesseract", broken_tess)
    err_res = client.post(
        "/api/scan-image",
        data={"language": "en"},
        files={"file": ("broken_ocr.png", png_bytes, "image/png")},
    )
    assert err_res.status_code == 500
    assert "EasyOCR engine broken" not in err_res.text

    # Silence unused import lint if any
    assert llm_analyzer is not None


def test_phase4c_bank_otp_trai_dlt_and_upi_trap_regression(monkeypatch):
    from fastapi.testclient import TestClient
    import main

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    client = TestClient(main.app)

    # 1. Fake Bank Alert from 10-digit personal mobile + UPI collect trap
    scam_res = client.post(
        "/api/scan-text",
        json={
            "category_hint": "bank_otp",
            "sender_header": "+91 9845011223",
            "text": (
                "BANK ALERT: Rs 49,999 unauthorized debit initiated! Approve the UPI collect request "
                "immediately or enter your UPI PIN to receive refund and cancel debit at http://sbi-cancel.top/verify"
            ),
            "language": "en",
        },
    )
    assert scam_res.status_code == 200
    scam_body = scam_res.json()
    assert scam_body["categoryHint"] == "bank_otp"
    assert scam_body["riskLevel"] == "HIGH_RISK"
    assert scam_body["score"] >= 75
    bank_info = scam_body["bankSmsInspection"]
    assert bank_info is not None
    assert bank_info["headerType"] == "MOBILE_NUMBER"
    assert bank_info["isPersonalMobileNumber"] is True
    assert bank_info["isOfficialDltHeader"] is False
    assert bank_info["upiCollectTrapDetected"] is True
    assert len(bank_info["upiTraps"]) >= 1

    # 2. Genuine OTP SMS with official 6-char TRAI DLT header AD-HDFCBK
    genuine_res = client.post(
        "/api/scan-text",
        json={
            "category_hint": "bank_otp",
            "sender_header": "AD-HDFCBK",
            "text": (
                "OTP for online purchase of Rs 499.00 at Amazon India is 839201. "
                "Do not share this OTP with anyone for any reason. - HDFC Bank"
            ),
            "language": "en",
        },
    )
    assert genuine_res.status_code == 200
    genuine_body = genuine_res.json()
    assert genuine_body["categoryHint"] == "bank_otp"
    genuine_bank = genuine_body["bankSmsInspection"]
    assert genuine_bank is not None
    assert genuine_bank["headerType"] == "OFFICIAL_DLT_BANK"
    assert genuine_bank["isOfficialDltHeader"] is True
    assert genuine_bank["isPersonalMobileNumber"] is False
    assert genuine_bank["matchedHeader"] == "AD-HDFCBK"
    assert genuine_bank["matchedBankName"] == "HDFC Bank"
    assert genuine_bank["upiCollectTrapDetected"] is False
    assert genuine_body["riskLevel"] == "SAFE"

    # 3. Unknown DLT code matching XX-XXXXXX format but not an official major bank header
    generic_res = client.post(
        "/api/scan-text",
        json={
            "category_hint": "bank_otp",
            "sender_header": "VM-XYZNEW",
            "text": "Your transaction alert reference ID 88912.",
            "language": "en",
        },
    )
    assert generic_res.status_code == 200
    generic_bank = generic_res.json()["bankSmsInspection"]
    assert generic_bank["headerType"] == "GENERIC_DLT"
    assert generic_bank["isOfficialDltHeader"] is True
    assert generic_bank["matchedBankName"] == ""


def test_phase4c_spam_call_reported_numbers_and_repeated_scans(monkeypatch):
    from fastapi.testclient import TestClient
    import main

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    client = TestClient(main.app)

    # 1. Repeated high-risk spam call scans increment community reported count
    spam_payload = {
        "category_hint": "spam_call",
        "phone_number": "+91 98450-11223",
        "text": (
            "CBI officer Digital Arrest notice: drugs parcel found linked to your Aadhaar. "
            "Stay on video call, tell nobody, and pay verification fee now."
        ),
        "language": "en",
    }

    first = client.post("/api/scan-text", json=spam_payload)
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["categoryHint"] == "spam_call"
    assert first_body["riskLevel"] == "HIGH_RISK"
    assert first_body["callInspection"]["normalizedNumber"] == "+919845011223"
    assert first_body["callInspection"]["wasIncremented"] is True
    assert first_body["callInspection"]["communityReportCount"] == 1

    second = client.post("/api/scan-text", json=spam_payload)
    assert second.status_code == 200
    second_body = second.json()
    assert second_body["callInspection"]["wasIncremented"] is True
    assert second_body["callInspection"]["communityReportCount"] == 2
    assert any(
        "Community Reported (1x)" in flag
        for flag in second_body["callInspection"]["securityFlags"]
    )

    # 2. Spoofed foreign prefix (+92) impersonating Indian agency -> flagged & high risk
    intl_res = client.post(
        "/api/scan-text",
        json={
            "category_hint": "spam_call",
            "phone_number": "+92 3001234567",
            "text": "Calling from TRAI India and Mumbai Cyber Cell: your SIM will be blocked in 2 hours.",
            "language": "en",
        },
    )
    assert intl_res.status_code == 200
    intl_body = intl_res.json()
    assert intl_body["riskLevel"] == "HIGH_RISK"
    assert intl_body["callInspection"]["spoofedInternational"] is True

    # 3. TRAI 140 telemarketer prefix detection
    trai_res = client.post(
        "/api/scan-text",
        json={
            "category_hint": "spam_call",
            "phone_number": "1401234567",
            "text": "Promotional loan offer today.",
            "language": "en",
        },
    )
    assert trai_res.status_code == 200
    assert trai_res.json()["callInspection"]["traiPrefix"] == "140"

    # 4. Benign call does NOT increment community report count
    safe_res = client.post(
        "/api/scan-text",
        json={
            "category_hint": "spam_call",
            "phone_number": "+91 9880123456",
            "text": "Hi, I have reached Indiranagar metro station.",
            "language": "en",
        },
    )
    assert safe_res.status_code == 200
    safe_call = safe_res.json()["callInspection"]
    assert safe_call["wasIncremented"] is False
    assert safe_call["communityReportCount"] == 0


def test_phase4d_apk_zip_decompression_bomb_protection(monkeypatch):
    from fastapi.testclient import TestClient
    import apk_scanner
    import main

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    client = TestClient(main.app)

    # 1. Real suspicious compression-ratio bomb (512 KB zeros compressed > 500:1) under default limits
    ratio_buf = io.BytesIO()
    with zipfile.ZipFile(ratio_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", '<manifest package="com.safe.bomb"/>')
        zf.writestr("assets/payload.bin", b"\x00" * (512 * 1024))
    ratio_bytes = ratio_buf.getvalue()

    r_ratio = client.post(
        "/api/scan-apk",
        files={"file": ("ratio_bomb.apk", ratio_bytes, "application/vnd.android.package-archive")},
    )
    assert r_ratio.status_code == 400
    assert "compression ratio" in r_ratio.json()["detail"].lower()

    # Verify /api/analyze multipart APK also rejects the ZIP bomb cleanly before Groq
    r_analyze_bomb = client.post(
        "/api/analyze",
        data={"type": "apk", "language": "en"},
        files={"file": ("ratio_bomb.apk", ratio_bytes, "application/vnd.android.package-archive")},
    )
    assert r_analyze_bomb.status_code == 400

    # 2. Path traversal entry inside APK ZIP rejected
    trav_buf = io.BytesIO()
    with zipfile.ZipFile(trav_buf, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("../escape.so", b"bad")
    assert (
        client.post(
            "/api/scan-apk",
            files={"file": ("trav.apk", trav_buf.getvalue(), "application/vnd.android.package-archive")},
        ).status_code
        == 400
    )

    # 3. Corrupted / malformed ZIP archive rejected cleanly
    assert (
        client.post(
            "/api/scan-apk",
            files={"file": ("corrupt.apk", b"PK\x03\x04corrupted_zip_payload", "application/vnd.android.package-archive")},
        ).status_code
        == 400
    )

    # 4. File count, single-entry size, total uncompressed size & bounded read limits
    many_buf = io.BytesIO()
    with zipfile.ZipFile(many_buf, "w", compression=zipfile.ZIP_STORED) as zf:
        for i in range(6):
            zf.writestr(f"res/f{i}.txt", b"ok")
    with monkeypatch.context() as mp:
        mp.setattr(apk_scanner, "SCAN_APK_MAX_FILES", 5)
        r_count = client.post(
            "/api/scan-apk",
            files={"file": ("many.apk", many_buf.getvalue(), "application/vnd.android.package-archive")},
        )
        assert r_count.status_code == 400
        assert "too many files" in r_count.json()["detail"].lower()

    big_single_buf = io.BytesIO()
    with zipfile.ZipFile(big_single_buf, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("classes.dex", b"A" * 2048)
    with monkeypatch.context() as mp:
        mp.setattr(apk_scanner, "SCAN_APK_MAX_SINGLE_FILE_BYTES", 1024)
        r_single = client.post(
            "/api/scan-apk",
            files={"file": ("single.apk", big_single_buf.getvalue(), "application/vnd.android.package-archive")},
        )
        assert r_single.status_code == 400
        assert "too large uncompressed" in r_single.json()["detail"].lower()

    multi_total_buf = io.BytesIO()
    with zipfile.ZipFile(multi_total_buf, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("a.bin", b"A" * 1200)
        zf.writestr("b.bin", b"B" * 1200)
    with monkeypatch.context() as mp:
        mp.setattr(apk_scanner, "SCAN_APK_MAX_TOTAL_UNCOMPRESSED_BYTES", 2000)
        r_total = client.post(
            "/api/scan-apk",
            files={"file": ("total.apk", multi_total_buf.getvalue(), "application/vnd.android.package-archive")},
        )
        assert r_total.status_code == 400
        assert "total uncompressed size" in r_total.json()["detail"].lower()


def test_phase4d_dashboard_7day_trend_and_empty_states(monkeypatch):
    from datetime import datetime, timezone
    from fastapi.testclient import TestClient
    import main

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    client = TestClient(main.app)

    # 1. Fresh empty DB: dashboard and stats reflect strict zeros and empty collections
    dash_empty = client.get("/api/dashboard").json()
    assert dash_empty["isDemoData"] is False
    assert dash_empty["dataSource"] == "database"
    assert dash_empty["kpis"]["totalScans"] == "0"
    assert dash_empty["categories"] == []
    assert dash_empty["liveTicker"] == []
    assert all(slice_item["count"] == 0 for slice_item in dash_empty["riskBreakdown"])

    stats_empty = client.get("/api/stats").json()
    assert stats_empty["summary"]["totalScans"] == 0
    trend_empty = stats_empty["dailyTrendChart"]
    assert len(trend_empty["labels"]) == 7
    assert len(trend_empty["datasets"]) == 3
    for ds in trend_empty["datasets"]:
        assert ds["data"] == [0, 0, 0, 0, 0, 0, 0]

    # 2. Log 1 HIGH_RISK and 1 SAFE scan -> 7-day trend reflects today's real DB counts
    client.post(
        "/api/scan-text",
        json={
            "text": "URGENT BESCOM DISCONNECTION tonight pay at http://bescom-pay.top immediately!",
            "language": "en",
        },
    )
    client.post(
        "/api/scan-text",
        json={"text": "See you at the Bengaluru library at 5pm.", "language": "en"},
    )

    stats_after = client.get("/api/stats").json()
    today_str = datetime.now(timezone.utc).date().isoformat()
    trend_after = stats_after["dailyTrendChart"]
    assert trend_after["labels"][-1] == today_str
    ds_by_label = {d["label"]: d["data"] for d in trend_after["datasets"]}
    assert ds_by_label["High Risk"][-1] == 1
    assert ds_by_label["Safe"][-1] == 1


def test_phase5b_tts_exact_2000_chars_and_multilingual(monkeypatch):
    import io
    from fastapi.testclient import TestClient
    import main

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    seen_tts = []

    async def fake_edge_tts(text, lang_code):
        seen_tts.append((lang_code, len(text)))
        return io.BytesIO(b"ID3mocktts")

    monkeypatch.setattr(main, "_synthesize_edge_tts_mp3", fake_edge_tts)
    client = TestClient(main.app)

    for lang_code in ("en", "kn", "hi", "te"):
        payload_text = "x" * 2000
        ok_res = client.post("/api/tts", json={"text": payload_text, "language": lang_code})
        assert ok_res.status_code == 200
        assert ok_res.headers.get("content-type") == "audio/mpeg"

    assert len(seen_tts) == 4
    assert all(length == 2000 for _, length in seen_tts)

    # 2,001 characters remains rejected cleanly before synthesis
    too_long = client.post("/api/tts", json={"text": "x" * 2001, "language": "en"})
    assert too_long.status_code == 400
    assert len(seen_tts) == 4


def test_phase5c1_ocr_empty_outputs_mixed_scripts_and_tesseract(monkeypatch):
    import io
    import json
    from types import SimpleNamespace
    from PIL import Image
    import pytesseract
    from fastapi.testclient import TestClient
    import image_scanner
    import main

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    img = Image.new("RGB", (180, 60), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    class StubReader:
        def __init__(self, lines):
            self._lines = lines

        def readtext(self, tile, detail=0, paragraph=True):
            return list(self._lines)

    client = TestClient(main.app)
    orig_extract_with_pytesseract = image_scanner._extract_with_pytesseract

    # 1. Empty EasyOCR output must NOT report ocrSucceeded=True
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(image_scanner, "_has_local_easyocr_weights", lambda lang: lang == "hi")
    monkeypatch.setattr(image_scanner, "_get_available_tesseract_langs", lambda: {"eng"})
    monkeypatch.setattr(image_scanner, "_extract_with_pytesseract", lambda *a, **kw: ("", "pytesseract", []))
    monkeypatch.setattr(
        image_scanner,
        "_get_easyocr_reader",
        lambda langs=("en", "hi"), download_enabled=None: StubReader([]),
    )

    empty_local_res = client.post(
        "/api/scan-image",
        data={"language": "en"},
        files={"file": ("blank.png", png_bytes, "image/png")},
    )
    assert empty_local_res.status_code == 200
    empty_local = empty_local_res.json()
    assert empty_local["ocrSucceeded"] is False
    assert empty_local["ocrWarning"]
    assert empty_local["extractedText"] == ""

    # 2. Empty Groq Vision extractedText must also report ocrSucceeded=False with warning
    monkeypatch.setenv("GROQ_API_KEY", "gsk_mock_empty_vision")

    class EmptyVisionClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    payload = {"extractedText": "", "detectedLanguages": ["kn"]}
                    return SimpleNamespace(
                        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
                    )

    monkeypatch.setattr(image_scanner, "_create_vision_client", lambda _key: EmptyVisionClient())
    empty_vis_res = client.post(
        "/api/scan-image",
        data={"language": "kn", "vision_consent": "true"},
        files={"file": ("empty_kn.png", png_bytes, "image/png")},
    )
    assert empty_vis_res.status_code == 200
    empty_vis = empty_vis_res.json()
    assert empty_vis["ocrSucceeded"] is False
    assert empty_vis["ocrWarning"]

    # 3. Mixed Kannada+English & Telugu+English submitted under language='en' trigger regional fallback
    monkeypatch.setattr(image_scanner, "_looks_incomplete_or_mixed_ocr", lambda text, tiles: True)

    class MixedKnVisionClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    payload = {
                        "extractedText": "ನಿಮ್ಮ ಖಾತೆ ಸ್ಥಗಿತವಾಗಿದೆ https://fake-bank.top/kn",
                        "detectedLanguages": ["kn", "en"],
                    }
                    return SimpleNamespace(
                        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
                    )

    monkeypatch.setattr(image_scanner, "_create_vision_client", lambda _key: MixedKnVisionClient())
    monkeypatch.setattr(
        image_scanner,
        "_get_easyocr_reader",
        lambda langs=("en", "hi"), download_enabled=None: StubReader(["Verify KYC"]),
    )

    mixed_kn_res = client.post(
        "/api/scan-image",
        data={"language": "en", "vision_consent": "true"},
        files={"file": ("mixed_kn.png", png_bytes, "image/png")},
    )
    assert mixed_kn_res.status_code == 200
    mixed_kn = mixed_kn_res.json()
    assert mixed_kn["ocrSucceeded"] is True
    assert "ನಿಮ್ಮ ಖಾತೆ" in mixed_kn["extractedText"]
    assert "kn" in mixed_kn["ocrLanguages"]
    assert "en" in mixed_kn["ocrLanguages"]

    class MixedTeVisionClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    payload = {
                        "extractedText": "మీ విద్యుత్ కనెక్షన్ కట్ అవుతుంది https://fake-bill.top/te",
                        "detectedLanguages": ["te", "en"],
                    }
                    return SimpleNamespace(
                        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
                    )

    monkeypatch.setattr(image_scanner, "_create_vision_client", lambda _key: MixedTeVisionClient())
    mixed_te_res = client.post(
        "/api/scan-image",
        data={"language": "en", "vision_consent": "true"},
        files={"file": ("mixed_te.png", png_bytes, "image/png")},
    )
    assert mixed_te_res.status_code == 200
    mixed_te = mixed_te_res.json()
    assert mixed_te["ocrSucceeded"] is True
    assert "మీ విద్యుత్" in mixed_te["extractedText"]
    assert "te" in mixed_te["ocrLanguages"]
    assert "en" in mixed_te["ocrLanguages"]

    # 4. Regional PyTesseract (eng+kan / eng+tel) supplements EasyOCR en+hi without redundant calls
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(image_scanner, "_has_local_easyocr_weights", lambda lang: lang == "hi")
    monkeypatch.setattr(image_scanner, "_get_available_tesseract_langs", lambda: {"eng", "kan", "tel"})
    monkeypatch.setattr(image_scanner, "_looks_incomplete_or_mixed_ocr", lambda text, tiles: False)
    monkeypatch.setattr(
        image_scanner,
        "_extract_with_pytesseract",
        orig_extract_with_pytesseract,
    )
    tess_calls = []

    def fake_image_to_string(tile, lang="eng", config=""):
        tess_calls.append(lang)
        if lang == "eng+kan":
            return "ತುರ್ತು ಕೆವೈಸಿ ಅಪ್ಡೇಟ್ ಮಾಡಿ"
        if lang == "eng+tel":
            return "వెంటనే కేవైసీ అప్డేట్ చేయండి"
        return ""

    monkeypatch.setattr(pytesseract, "image_to_string", fake_image_to_string)
    monkeypatch.setattr(
        image_scanner,
        "_get_easyocr_reader",
        lambda langs=("en", "hi"), download_enabled=None: StubReader(["BESCOM Pay Now"]),
    )

    kn_tess_res = client.post(
        "/api/scan-image",
        data={"language": "kn"},
        files={"file": ("tess_kn.png", png_bytes, "image/png")},
    )
    assert kn_tess_res.status_code == 200
    kn_tess = kn_tess_res.json()
    assert kn_tess["ocrSucceeded"] is True
    assert kn_tess["ocrEngine"] == "easyocr+pytesseract"
    assert "kn" in kn_tess["ocrLanguages"]
    assert "ತುರ್ತು ಕೆವೈಸಿ" in kn_tess["extractedText"]
    assert "BESCOM Pay Now" in kn_tess["extractedText"]
    assert "eng+kan" in tess_calls

    tess_calls.clear()
    te_tess_res = client.post(
        "/api/scan-image",
        data={"language": "te"},
        files={"file": ("tess_te.png", png_bytes, "image/png")},
    )
    assert te_tess_res.status_code == 200
    te_tess = te_tess_res.json()
    assert te_tess["ocrSucceeded"] is True
    assert te_tess["ocrEngine"] == "easyocr+pytesseract"
    assert "te" in te_tess["ocrLanguages"]
    assert "వెంటనే కేవైసీ" in te_tess["extractedText"]
    assert "eng+tel" in tess_calls


def test_phase5c1_vision_privacy_and_lru_cache_concurrency(monkeypatch, caplog):
    import concurrent.futures
    import gc
    import io
    import logging
    import weakref
    from PIL import Image
    import easyocr
    from fastapi.testclient import TestClient
    import image_scanner
    import llm_analyzer
    import main

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    img = Image.new("RGB", (180, 60), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    class StubReader:
        def __init__(self, lines):
            self._lines = lines

        def readtext(self, tile, detail=0, paragraph=True):
            return list(self._lines)

    client = TestClient(main.app)
    orig_get_easyocr_reader = image_scanner._get_easyocr_reader

    # 1. Privacy gate: without vision_consent=true, Groq Vision is NEVER called even with GROQ_API_KEY
    monkeypatch.setenv("GROQ_API_KEY", "gsk_super_secret_should_not_leak")
    monkeypatch.setattr(image_scanner, "_has_local_easyocr_weights", lambda lang: lang == "hi")
    monkeypatch.setattr(image_scanner, "_get_available_tesseract_langs", lambda: {"eng"})
    monkeypatch.setattr(
        image_scanner,
        "_get_easyocr_reader",
        lambda langs=("en", "hi"), download_enabled=None: StubReader(["SENSITIVE_LOCAL_OTP_998877"]),
    )

    import groq
    import text_scanner

    class MockAsyncGroqClient:
        def __init__(self, *args, **kwargs):
            self.chat = self
            self.completions = self

        async def create(self, *args, **kwargs):
            raise RuntimeError("mock_text_llm_skipped")

    monkeypatch.setattr(groq, "AsyncGroq", MockAsyncGroqClient)
    monkeypatch.setattr(llm_analyzer, "AsyncGroq", MockAsyncGroqClient)
    monkeypatch.setattr(text_scanner, "AsyncGroq", MockAsyncGroqClient)
    vision_calls = []

    def forbidden_vision_client(_key):
        vision_calls.append(True)
        raise AssertionError("Groq Vision must not be called without explicit vision_consent=True")

    monkeypatch.setattr(image_scanner, "_create_vision_client", forbidden_vision_client)

    client = TestClient(main.app)
    with caplog.at_level(logging.DEBUG):
        no_consent_res = client.post(
            "/api/scan-image",
            data={"language": "kn"},
            files={"file": ("private_kn.png", png_bytes, "image/png")},
        )
    assert no_consent_res.status_code == 200
    no_consent = no_consent_res.json()
    assert len(vision_calls) == 0
    assert no_consent["ocrSucceeded"] is False
    assert "consent" in (no_consent["ocrWarning"] or "").lower()
    assert "SENSITIVE_LOCAL_OTP_998877" not in caplog.text
    assert "gsk_super_secret_should_not_leak" not in caplog.text

    # 1b. Sanitized Vision error logging: exception details / secrets must not appear in logs
    def failing_vision_client(_key):
        class BrokenClient:
            class chat:
                class completions:
                    @staticmethod
                    def create(**kwargs):
                        raise RuntimeError("UPSTREAM_SECRET_TOKEN_OR_TEXT_DO_NOT_LOG")

        return BrokenClient()

    logged_warnings = []
    orig_warn = image_scanner.logger.warning

    def spy_warn(msg, *args, **kwargs):
        formatted = msg % args if args else str(msg)
        logged_warnings.append(formatted)
        return orig_warn(msg, *args, **kwargs)

    monkeypatch.setattr(image_scanner.logger, "warning", spy_warn)
    monkeypatch.setattr(image_scanner, "_create_vision_client", failing_vision_client)
    caplog.clear()
    with caplog.at_level(logging.DEBUG):
        err_vis_res = client.post(
            "/api/scan-image",
            data={"language": "kn", "vision_consent": "true"},
            files={"file": ("err_kn.png", png_bytes, "image/png")},
        )
    assert err_vis_res.status_code == 200
    assert "UPSTREAM_SECRET_TOKEN_OR_TEXT_DO_NOT_LOG" not in caplog.text
    assert any("RuntimeError" in w for w in logged_warnings)
    assert all("UPSTREAM_SECRET_TOKEN_OR_TEXT_DO_NOT_LOG" not in w for w in logged_warnings)

    # 2. Bounded EasyOCR LRU Cache reuse, eviction, weakref release, and concurrent thread safety
    monkeypatch.setattr(image_scanner, "_get_easyocr_reader", orig_get_easyocr_reader)
    image_scanner._clear_easyocr_cache()
    created_instances = []

    class MockEasyOCRReader:
        def __init__(self, lang_list, **kwargs):
            self.lang_list = tuple(lang_list)
            created_instances.append(self.lang_list)

    monkeypatch.setattr(easyocr, "Reader", MockEasyOCRReader)
    monkeypatch.setenv("EASYOCR_MAX_CACHED_READERS", "1")
    assert image_scanner.get_max_cached_readers() == 1

    r1 = image_scanner._get_easyocr_reader(("en", "hi"), download_enabled=False)
    r1_again = image_scanner._get_easyocr_reader(("en", "hi"), download_enabled=False)
    assert r1 is r1_again
    assert created_instances == [("en", "hi")]

    r1_ref = weakref.ref(r1)
    del r1, r1_again
    gc.collect()

    # Loading a second language reader must evict the first reader when limit=1
    r2 = image_scanner._get_easyocr_reader(("kn", "en"), download_enabled=False)
    gc.collect()
    assert len(image_scanner._EASYOCR_READERS) == 1
    assert r2 is image_scanner._get_easyocr_reader(("kn", "en"), download_enabled=False)
    assert r1_ref() is None

    # Test capacity=2 and concurrent reader initialization across threads
    image_scanner._clear_easyocr_cache()
    created_instances.clear()
    monkeypatch.setenv("EASYOCR_MAX_CACHED_READERS", "2")
    assert image_scanner.get_max_cached_readers() == 2

    keys = [("en", "hi"), ("kn", "en"), ("te", "en"), ("en", "hi"), ("kn", "en")]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = [
            pool.submit(image_scanner._get_easyocr_reader, k, False)
            for k in (keys * 3)
        ]
        results = [f.result() for f in futures]

    assert all(res is not None for res in results)
    assert len(image_scanner._EASYOCR_READERS) <= 2
    image_scanner._clear_easyocr_cache()


def test_groq_text_model_priority_and_qr_only_ocr_fallback(monkeypatch):
    import asyncio
    import io
    import json
    from types import SimpleNamespace
    import cv2
    from PIL import Image
    import image_scanner
    import llm_analyzer

    # 1. GROQ_TEXT_MODEL must take priority ahead of PRIMARY_GROQ_MODEL across all llm_analyzer flows
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_model_priority")
    monkeypatch.setenv("GROQ_TEXT_MODEL", "custom-groq-priority-model")

    seen_models = []

    class FakeClient:
        def __init__(self, mode):
            self.mode = mode
            self.chat = self
            self.completions = self

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def create(self, **kwargs):
            seen_models.append(kwargs["model"])
            if self.mode == "analyze":
                content = json.dumps(
                    {
                        "scam_type": "Safe Communication",
                        "llm_risk_score": 5,
                        "explanation": "This looks like a normal reminder. No scam indicators were found.",
                        "red_flags": [],
                        "recommended_action": "No action needed.",
                    }
                )
            elif self.mode == "chat":
                content = "Stay safe and call 1930 if you suspect fraud."
            else:
                content = "ಸುರಕ್ಷಿತವಾಗಿರಿ"
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
            )

    monkeypatch.setattr(llm_analyzer, "_create_async_groq_client", lambda _k: FakeClient("analyze"))
    _, used_groq, model_used = asyncio.run(
        llm_analyzer.analyze_with_llm_detailed("Hello friend", [], {}, language="en")
    )
    assert used_groq is True
    assert model_used == "custom-groq-priority-model"

    monkeypatch.setattr(llm_analyzer, "_create_async_groq_client", lambda _k: FakeClient("chat"))
    chat_res = asyncio.run(llm_analyzer.chat_with_assistant("Is this safe?", language="en"))
    assert chat_res["usedGroq"] is True
    assert chat_res["aiModel"] == "custom-groq-priority-model"

    monkeypatch.setattr(llm_analyzer, "_create_async_groq_client", lambda _k: FakeClient("translate"))
    tr_res = asyncio.run(llm_analyzer.translate_text_with_groq("Stay safe", target_language="kn"))
    assert tr_res["usedGroq"] is True
    assert tr_res["aiModel"] == "custom-groq-priority-model"

    assert seen_models == [
        "custom-groq-priority-model",
        "custom-groq-priority-model",
        "custom-groq-priority-model",
    ]
    assert llm_analyzer._get_candidate_groq_models()[:2] == [
        "custom-groq-priority-model",
        llm_analyzer.PRIMARY_GROQ_MODEL,
    ]

    # 2. If all local text OCR engines fail on a QR-bearing image, preserve decoded QR payload gracefully
    qr_encoder = cv2.QRCodeEncoder.create()
    qr_mat = qr_encoder.encode("http://bescom-verify.top/pay.apk")
    qr_pil = Image.fromarray(cv2.resize(qr_mat, (220, 220), interpolation=cv2.INTER_NEAREST)).convert("RGB")
    qr_buf = io.BytesIO()
    qr_pil.save(qr_buf, format="PNG")

    def broken_ocr(*args, **kwargs):
        raise RuntimeError("local OCR unavailable")

    monkeypatch.setattr(image_scanner, "_get_easyocr_reader", broken_ocr)
    monkeypatch.setattr(image_scanner, "_extract_with_pytesseract", broken_ocr)
    qr_only = image_scanner.extract_text_and_qr_from_image(qr_buf.getvalue(), "en")
    assert qr_only["ocrEngine"] == "qr_only"
    assert qr_only["ocrSucceeded"] is False
    assert qr_only["ocrWarning"]
    assert "http://bescom-verify.top/pay.apk" in qr_only["qrUrls"]


def test_voice_threat_detection_accuracy(monkeypatch):
    import audio_scanner
    import text_scanner

    # 1. Direct spoken physical/extortion threats must score HIGH_RISK deterministically (even without Groq)
    monkeypatch.setenv("GROQ_API_KEY", "")

    async def fake_direct_threat(file_bytes: bytes, filename: str):
        return (
            "Listen carefully, I know where you live and I will kill you if you don't send the money.",
            "en",
            "whisper-large-v3",
            True,
        )

    monkeypatch.setattr(audio_scanner, "transcribe_audio_with_groq", fake_direct_threat)
    res_direct = client.post(
        "/api/scan-audio",
        data={"language": "en"},
        files={"file": ("threat.wav", b"RIFF....WAVEfmt ", "audio/wav")},
    )
    assert res_direct.status_code == 200
    body_direct = res_direct.json()
    assert body_direct["riskLevel"] == "HIGH_RISK"
    assert body_direct["score"] >= 80
    assert body_direct["layers"]["rules"]["ruleHighRisk"] is True

    # 2. Subtle / non-English spoken threat where SMS ML under-scores (~22%) must be elevated by Groq aiRiskScore
    async def fake_subtle_threat(file_bytes: bytes, filename: str):
        return (
            "Bhai agar tune aaj shaam tak paise nahi bheje toh tera bura haal kar dunga.",
            "hi",
            "whisper-large-v3",
            True,
        )

    async def fake_explain_elevated(*args, **kwargs):
        assert kwargs.get("source_kind") == "audio"
        return (
            {
                "aiRiskScore": 92,
                "category": "Verbal Extortion Threat",
                "explanation": "The speaker threatens physical harm unless money is paid by evening. This is an extortion threat and must be reported immediately.",
                "recommendedActions": ["End the call immediately.", "Report to police or call 112 / 1930."],
                "redFlags": ["Direct extortion threat demanding money under fear of harm"],
                "riskyWords": ["paise nahi bheje", "bura haal"],
            },
            True,
            "openai/gpt-oss-120b",
        )

    monkeypatch.setattr(audio_scanner, "transcribe_audio_with_groq", fake_subtle_threat)
    monkeypatch.setattr(text_scanner, "explain_with_groq", fake_explain_elevated)
    res_subtle = client.post(
        "/api/scan-audio",
        data={"language": "en"},
        files={"file": ("hinglish_threat.wav", b"RIFF....WAVEfmt ", "audio/wav")},
    )
    assert res_subtle.status_code == 200
    body_subtle = res_subtle.json()
    assert body_subtle["riskLevel"] == "HIGH_RISK"
    assert body_subtle["score"] >= 90
    assert body_subtle["layers"]["ai"]["usedGroq"] is True

    # 3. Benign spoken voice message stays SAFE
    async def fake_benign(file_bytes: bytes, filename: str):
        return (
            "Hey mom, I reached college safely. Let's have dinner together at 8.",
            "en",
            "whisper-large-v3",
            True,
        )

    async def fake_explain_safe(*args, **kwargs):
        return (
            {
                "aiRiskScore": 8,
                "category": "Safe Everyday Conversation",
                "explanation": "This is a normal family check-in message with no signs of threat or scam. No action is needed.",
                "recommendedActions": ["No action needed."],
                "redFlags": [],
                "riskyWords": [],
            },
            True,
            "openai/gpt-oss-120b",
        )

    monkeypatch.setattr(audio_scanner, "transcribe_audio_with_groq", fake_benign)
    monkeypatch.setattr(text_scanner, "explain_with_groq", fake_explain_safe)
    res_safe = client.post(
        "/api/scan-audio",
        data={"language": "en"},
        files={"file": ("benign.wav", b"RIFF....WAVEfmt ", "audio/wav")},
    )
    assert res_safe.status_code == 200
    body_safe = res_safe.json()
    assert body_safe["riskLevel"] == "SAFE"
    assert body_safe["score"] < 38


if __name__ == "__main__":
    print("Run the isolated backend test suite using: .venv/bin/pytest -v test_main.py")
