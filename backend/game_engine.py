import os
import re
import json
import random
from datetime import datetime, timezone
import httpx

# Curated Everyday India Deck — High-relevance daily scenarios (UPI, Telecom, Gov, Health, AI, Civic)
# Mix of FALSE (scams/hoaxes/forwards) and TRUE (verified civic/consumer facts) so players must think!
EVERYDAY_INDIA_CARDS = [
    {
        "id": "ed_upi_pin_receive",
        "claim": "A buyer on OLX sends a QR code and tells you to enter your UPI PIN to receive ₹4,500 into your bank account.",
        "isReal": False,
        "category": "UPI & Banking",
        "format": "whatsapp",
        "origin": "NPCI / Cyber Crime Alert",
        "redFlag": "UPI PIN is ONLY required to send money, never to receive funds.",
        "explanation": "NPCI and RBI repeatedly warn that scanning a QR code or entering your UPI PIN authorizes a debit, never a credit. This is the #1 everyday UPI scam in India.",
        "source": "NPCI Safety",
        "sourceUrl": "https://www.npci.org.in/",
    },
    {
        "id": "ed_trai_sim_block",
        "claim": "SMS Alert: 'Dear Customer, your SIM card will be blocked in 2 hours due to illegal activity. Call +91-98XXXX immediately.'",
        "isReal": False,
        "category": "Telecom & SMS",
        "format": "sms",
        "origin": "TRAI / DoT Advisory",
        "redFlag": "TRAI never sends disconnection threats or asks citizens to call personal mobile numbers.",
        "explanation": "The Department of Telecommunications (DoT) and TRAI clarified that they do not call or SMS individuals to disconnect mobile numbers. Report such numbers on Chakshu (Sanchar Saathi).",
        "source": "PIB Fact Check",
        "sourceUrl": "https://sancharsaathi.gov.in/",
    },
    {
        "id": "ed_maadhaar_biometric",
        "claim": "Locking your Aadhaar biometrics using the official mAadhaar app or myAadhaar portal prevents unauthorized AePS cash withdrawals.",
        "isReal": True,
        "category": "Gov & Aadhaar",
        "format": "news",
        "origin": "UIDAI Official Guideline",
        "redFlag": "Verified UIDAI security feature — you can unlock biometrics temporarily whenever needed.",
        "explanation": "UIDAI recommends locking Aadhaar biometrics via the mAadhaar app or uidai.gov.in to block fingerprint-based AePS fraud while keeping OTP/face auth working.",
        "source": "UIDAI / Factly",
        "sourceUrl": "https://uidai.gov.in/",
    },
    {
        "id": "ed_echallan_apk",
        "claim": "WhatsApp Message: 'Pending Traffic Violation ₹500. Download Parivahan_eChallan_2026.apk to view photo and pay before court notice.'",
        "isReal": False,
        "category": "Daily Life & Cyber",
        "format": "whatsapp",
        "origin": "Indian Cyber Crime (I4C)",
        "redFlag": "Never install .apk files from WhatsApp — real challans live only on echallan.parivahan.gov.in.",
        "explanation": "Cybercriminals send malicious .apk files disguised as e-Challan or PM Kisan apps to steal OTPs and banking credentials. Official portals end in .gov.in.",
        "source": "I4C / Vishvas News",
        "sourceUrl": "https://echallan.parivahan.gov.in/",
    },
    {
        "id": "ed_electricity_disconnect",
        "claim": "SMS: 'Your electricity power will be disconnected tonight at 9:30 PM because your previous month bill was not updated. Contact officer.'",
        "isReal": False,
        "category": "Daily Life & Cyber",
        "format": "sms",
        "origin": "State Discom Warning",
        "redFlag": "Urgent 9:30 PM cutoff threat + personal 10-digit mobile number.",
        "explanation": "BESCOM, MSEDCL, TSSPDCL, and other power utilities never send disconnection warnings from personal 10-digit numbers or ask you to install AnyDesk/TeamViewer.",
        "source": "BOOM Live",
        "sourceUrl": "https://www.boomlive.in/fast-check",
    },
    {
        "id": "ed_irctc_transfer",
        "claim": "Indian Railways allows you to transfer a confirmed IRCTC train ticket to a blood relative (parents, siblings, spouse) 24 hours before departure.",
        "isReal": True,
        "category": "Civic & Travel",
        "format": "news",
        "origin": "Indian Railways Rule",
        "redFlag": "Genuine passenger rule — requires a written request at the station reservation counter with ID proof.",
        "explanation": "As per Indian Railways rules, a confirmed ticket can be transferred once to a family member (father, mother, brother, sister, son, daughter, husband, or wife) at least 24 hours prior.",
        "source": "IRCTC / PIB",
        "sourceUrl": "https://www.irctc.co.in/",
    },
    {
        "id": "ed_rbi_note_tape",
        "claim": "RBI has ordered all banks and shops to reject ₹500 notes that have any pen writing or ink marks on them.",
        "isReal": False,
        "category": "UPI & Banking",
        "format": "whatsapp",
        "origin": "RBI Clean Note Policy",
        "redFlag": "Recurring WhatsApp hoax — written notes remain valid legal tender unless intentionally defaced with slogans.",
        "explanation": "The Reserve Bank of India (PIB Fact Check) has clarified multiple times that banknotes with normal writing or ink stains remain legal tender and can be exchanged at banks.",
        "source": "PIB Fact Check",
        "sourceUrl": "https://pib.gov.in/",
    },
    {
        "id": "ed_lemon_baking_soda",
        "claim": "Forwarded 5 times: 'Hot lemon water with baking soda kills cancer cells 10,000x faster than chemotherapy. Share to save lives!'",
        "isReal": False,
        "category": "Health & Daily Life",
        "format": "whatsapp",
        "origin": "WHO / ICMR Debunk",
        "redFlag": "'10,000x faster than chemo' + emotional 'share to save lives' chain-forward language.",
        "explanation": "Oncologists and WHO have repeatedly debunked this viral forward. While lemon is healthy, neither lemon nor baking soda cures cancer, and delaying clinical care is dangerous.",
        "source": "Vishvas News",
        "sourceUrl": "https://www.vishvasnews.com/english/",
    },
    {
        "id": "ed_pm_free_recharge",
        "claim": "Viral WhatsApp Link: 'PM Free Recharge Yojana 2026: Get 3 months free 5G recharge for Jio/Airtel/Vi. Click bit.ly/free-5g-india now!'",
        "isReal": False,
        "category": "Gov & Aadhaar",
        "format": "whatsapp",
        "origin": "PIB Fact Check",
        "redFlag": "Shortened bit.ly / .xyz URL + 'share with 10 groups' condition.",
        "explanation": "No such government free recharge scheme exists. These phishing links harvest mobile numbers and ad clicks, or trick users into forwarding spam.",
        "source": "PIB Fact Check",
        "sourceUrl": "https://pib.gov.in/",
    },
    {
        "id": "ed_ceir_lost_phone",
        "claim": "You can block and trace a lost or stolen mobile phone across all Indian telecom networks using the government's Sanchar Saathi (CEIR) portal.",
        "isReal": True,
        "category": "Telecom & SMS",
        "format": "news",
        "origin": "DoT Sanchar Saathi",
        "redFlag": "Official Department of Telecommunications portal (sancharsaathi.gov.in).",
        "explanation": "The Government of India's CEIR system on sancharsaathi.gov.in lets citizens block stolen phones by IMEI number across Jio, Airtel, Vi, and BSNL after filing a police report.",
        "source": "DoT India",
        "sourceUrl": "https://sancharsaathi.gov.in/",
    },
    {
        "id": "ed_deepfake_celebrity_app",
        "claim": "Instagram Reel Ad: Mukesh Ambani & Virat Kohli endorse an 'AI Quantum Trading App' promising ₹45,000 daily profit on a ₹21,000 deposit.",
        "isReal": False,
        "category": "AI & Deepfake",
        "format": "social",
        "origin": "BOOM Live / Alt News",
        "redFlag": "Guaranteed daily returns + lip-sync mismatch / synthetic voice clone.",
        "explanation": "Scammers use AI voice cloning and lip-sync deepfakes of Indian business leaders and cricketers in paid social ads to lure victims into fake trading apps.",
        "source": "BOOM Live",
        "sourceUrl": "https://www.boomlive.in/fast-check",
    },
    {
        "id": "ed_onion_socks_fever",
        "claim": "Viral Home Remedy: 'Putting raw sliced onions in your socks overnight draws out dengue virus and high fever through your feet.'",
        "isReal": False,
        "category": "Health & Daily Life",
        "format": "whatsapp",
        "origin": "Medical Fact-Check",
        "redFlag": "No biological mechanism allows onions on skin to extract viruses from the bloodstream.",
        "explanation": "Doctors confirm onions cannot absorb viruses or toxins through the soles of your feet. Dengue requires hydration, platelet monitoring, and medical supervision.",
        "source": "Alt News",
        "sourceUrl": "https://www.altnews.in/",
    },
    {
        "id": "ed_rbi_1930_helpline",
        "claim": "Calling 1930 immediately after a UPI or online banking fraud helps cyber police freeze the scammer's receiving bank account.",
        "isReal": True,
        "category": "UPI & Banking",
        "format": "news",
        "origin": "MHA Cyber Helpline",
        "redFlag": "1930 is India's official national cybercrime financial fraud helpline.",
        "explanation": "The Ministry of Home Affairs operates 1930 and cybercrime.gov.in. Reporting within the 'golden hour' lets banks put a lien/hold on stolen funds before withdrawal.",
        "source": "MHA / CyberCrime",
        "sourceUrl": "https://cybercrime.gov.in/",
    },
    {
        "id": "ed_paracetamol_machupo",
        "claim": "WhatsApp Warning: 'Do NOT take Paracetamol P-500 tablets! They contain the deadly Machupo virus and are white & shiny.'",
        "isReal": False,
        "category": "Health & Daily Life",
        "format": "whatsapp",
        "origin": "CDSCO / Health Hoax",
        "redFlag": "Zombie hoax circulating since 2017; Machupo virus cannot survive inside dry medicine tablets.",
        "explanation": "Medical authorities worldwide have debunked this recurring WhatsApp forward. The Machupo virus cannot survive in dry pharmaceutical tablets.",
        "source": "Vishvas News",
        "sourceUrl": "https://www.vishvasnews.com/english/",
    },
    {
        "id": "ed_upi_lite_pin",
        "claim": "UPI Lite lets you make small everyday payments (up to ₹500/₹1,000 per transaction) without entering your UPI PIN every time.",
        "isReal": True,
        "category": "UPI & Banking",
        "format": "news",
        "origin": "NPCI Feature",
        "redFlag": "Official NPCI on-device wallet feature supported by BHIM, GPay, PhonePe, and Paytm.",
        "explanation": "NPCI launched UPI Lite as an on-device wallet for fast, PIN-less low-value payments (tea, metro, groceries) while keeping your main bank statement uncluttered.",
        "source": "NPCI",
        "sourceUrl": "https://www.npci.org.in/",
    },
    {
        "id": "ed_digital_arrest_cbi",
        "claim": "Video Call: A 'CBI / Mumbai Police' officer in uniform shows an arrest warrant on WhatsApp and says you are under 'Digital Arrest' until you transfer money to an RBI safe account.",
        "isReal": False,
        "category": "Daily Life & Cyber",
        "format": "social",
        "origin": "PM Modi / I4C Warning",
        "redFlag": "Indian law has NO concept of 'Digital Arrest' — police never interrogate or collect bail via Skype/WhatsApp.",
        "explanation": "The Government of India and I4C explicitly warn that 'Digital Arrest' is 100% a cyber scam. Law enforcement never conducts arrests over video calls or demands 'verification' transfers.",
        "source": "I4C / PIB",
        "sourceUrl": "https://cybercrime.gov.in/",
    },
    {
        "id": "ed_fssai_milk_detergent",
        "claim": "Viral Video: 'Every packet of branded dairy milk turns foamy when shaken with water because companies mix liquid detergent in all milk.'",
        "isReal": False,
        "category": "Health & Daily Life",
        "format": "social",
        "origin": "FSSAI / Fact Check",
        "redFlag": "Natural milk proteins (casein/whey) create foam when shaken — foam alone does not prove detergent.",
        "explanation": "Food scientists note that pure milk naturally froths when shaken due to proteins. FSSAI's DART kit uses specific chemical tests, not simple shaking, to detect adulteration.",
        "source": "Newschecker",
        "sourceUrl": "https://newschecker.in/",
    },
    {
        "id": "ed_digilocker_valid",
        "claim": "Digital Driving Licence and Vehicle RC shown inside the official DigiLocker or mParivahan app are legally valid across India during traffic checks.",
        "isReal": True,
        "category": "Civic & Travel",
        "format": "news",
        "origin": "MoRTH Notification",
        "redFlag": "Backed by the Motor Vehicles Act & IT Act — traffic police must accept DigiLocker/mParivahan.",
        "explanation": "The Ministry of Road Transport and Highways (MoRTH) mandates that electronic records in DigiLocker and mParivahan are legally equivalent to original physical documents.",
        "source": "MoRTH / PIB",
        "sourceUrl": "https://www.digilocker.gov.in/",
    },
    {
        "id": "ed_plastic_rice_viral",
        "claim": "WhatsApp Video: 'Bouncing a cooked rice ball on the floor proves it is 100% plastic rice imported from China!'",
        "isReal": False,
        "category": "Health & Daily Life",
        "format": "whatsapp",
        "origin": "FSSAI Debunk",
        "redFlag": "Cooked starch/amylopectin naturally makes mashed rice balls slightly elastic and bouncy.",
        "explanation": "FSSAI has repeatedly clarified that 'plastic rice' is a myth — plastic costs far more per kg than rice, and cooked starchy rice naturally bounces when rolled into a dense ball.",
        "source": "BOOM Live",
        "sourceUrl": "https://www.boomlive.in/fast-check",
    },
    {
        "id": "ed_rbi_15_days_bank",
        "claim": "Forwarded Graphic: 'All banks in India will remain closed for 15 continuous days next month. Withdraw all your cash today!'",
        "isReal": False,
        "category": "UPI & Banking",
        "format": "whatsapp",
        "origin": "RBI Holiday Calendar",
        "redFlag": "Clickbait panic graphic — state-wise holidays never close all banks nationwide for 15 days.",
        "explanation": "Fact-checkers debunk this monthly panic forward. Bank holidays vary by state, and ATMs, UPI, and NEFT/IMPS operate 24/7 even on bank holidays.",
        "source": "Vishvas News",
        "sourceUrl": "https://www.vishvasnews.com/english/",
    },
]


def _clean_html(raw: str) -> str:
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:450]


def _deterministic_card_from_article(article: dict) -> dict:
    """
    Converts a live fact-check RSS article into a playable swipe card without spoiling
    the answer in the claim text when Gemini is unavailable or rate-limited.
    """
    title = (article.get("title") or "").strip()
    summary = _clean_html(article.get("summary") or "")
    source = article.get("source") or "Fact-Check Bureau"
    link = article.get("link") or ""
    pub_date = article.get("pubDate")

    # Strip common fact-check prefixes so the headline reads like a claim to evaluate
    cleaned = re.sub(
        r"^(?:Fact\s*Check|Fake\s*News\s*Alert|Viral\s*Claim|Check|Debunked|BOOM\s*Fact\s*Check)\s*[:\-–|]\s*",
        "",
        title,
        flags=re.IGNORECASE,
    ).strip()

    # Determine likely verdict from headline/summary cues
    lower = (title + " " + summary).lower()
    is_real = False
    if any(k in lower for k in ["true:", "yes,", "real:", "did actually", "records back", "confirmed true", "genuinely"]):
        is_real = True

    # Categorize for Indian context
    category = "Viral News"
    fmt = "social"
    if any(k in lower for k in ["upi", "bank", "rbi", "rupee", "₹", "loan", "tax", "gst", "scam", "atm", "kyc"]):
        category = "UPI & Banking"
        fmt = "whatsapp"
    elif any(k in lower for k in ["ai ", "ai-", "deepfake", "generated", "midjourney", "voice clone", "synthetic"]):
        category = "AI & Deepfake"
        fmt = "social"
    elif any(k in lower for k in ["vaccine", "cancer", "doctor", "hospital", "cure", "ayurveda", "medicine", "health", "virus"]):
        category = "Health & Daily Life"
        fmt = "whatsapp"
    elif any(k in lower for k in ["modi", "parliament", "election", "aadhaar", "pan ", "scheme", "yojana", "government", "minister", "police", "army"]):
        category = "Gov & Civic"
        fmt = "news"
    elif any(k in lower for k in ["video", "viral", "old video", "clip", "footage", "protest", "station"]):
        category = "Viral Video"
        fmt = "social"

    # Build a clean claim prompt
    if len(cleaned) > 15:
        claim_text = f"Viral Claim ({source} Wire): \"{cleaned}\""
    else:
        claim_text = f"Viral Claim: \"{title}\""

    red_flag = "Cross-check the original date, location, and official bureau verification."
    if "old video" in lower or "old photo" in lower:
        red_flag = "Out-of-context archival footage recycled as a recent event."
    elif "ai" in lower or "deepfake" in lower or "generated" in lower:
        red_flag = "Synthetic AI media — inspect lip-sync, hands, and lighting artifacts."
    elif "fake" in lower or "false" in lower or "misleading" in lower or "did not" in lower:
        red_flag = f"Investigated and flagged by {source} fact-checkers."

    explanation = summary if len(summary) > 35 else f"Investigated by {source}: {title}"

    return {
        "article_link": link,
        "claim": claim_text[:280],
        "isReal": is_real,
        "category": category,
        "format": fmt,
        "origin": f"Live · {source}",
        "redFlag": red_flag,
        "explanation": explanation[:260],
        "source": source,
        "sourceUrl": link,
        "mediaUrl": article.get("mediaUrl"),
        "pubDate": pub_date,
        "isLive": True,
    }


async def extract_live_cards_with_gemini(articles: list, gemini_api_key: str) -> list:
    """
    Uses Gemini Flash in a single batch call to turn raw fact-check RSS headlines
    into engaging, non-spoilery Swipe Game cards.
    """
    if not articles or not gemini_api_key:
        return [_deterministic_card_from_article(a) for a in articles]

    items_payload = [
        {
            "idx": i,
            "source": a.get("source", ""),
            "title": a.get("title", ""),
            "summary": _clean_html(a.get("summary", ""))[:220],
        }
        for i, a in enumerate(articles[:10])
    ]

    prompt = (
        "You are curating cards for an Indian fact-checking swipe game ('Swipe Left for Fake, Right for Real').\n"
        "Convert each fact-check article below into a playable card JSON object.\n"
        "CRITICAL: Rewrite 'claim' as the VIRAL CLAIM/FORWARD that a citizen would see on WhatsApp/X/Instagram "
        "(DO NOT say 'Fact Check:' or 'Fake:' or spoil the answer inside 'claim'!).\n"
        "Return a JSON array of objects with keys:\n"
        "- idx (int matching input)\n"
        "- claim (string, max 190 chars, neutral presentation of the viral claim)\n"
        "- isReal (boolean: false if the article debunks/flags it as false or misleading, true if the article confirms it is true)\n"
        "- category (one of: 'UPI & Banking', 'AI & Deepfake', 'Health & Daily Life', 'Gov & Civic', 'Viral Video', 'Telecom & SMS')\n"
        "- format (one of: 'whatsapp', 'social', 'news', 'sms')\n"
        "- redFlag (string, max 95 chars, the specific clue that reveals the truth)\n"
        "- explanation (string, max 190 chars, clear 1-sentence explanation)\n\n"
        f"Articles:\n{json.dumps(items_payload, ensure_ascii=False)}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_api_key}"
    try:
        async with httpx.AsyncClient(timeout=18.0) as client:
            resp = await client.post(
                url,
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.2,
                        "responseMimeType": "application/json",
                    },
                },
            )
            if resp.status_code != 200:
                return [_deterministic_card_from_article(a) for a in articles]

            data = resp.json()
            raw_text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
            )
            parsed = json.loads(raw_text)
            if not isinstance(parsed, list):
                return [_deterministic_card_from_article(a) for a in articles]

            by_idx = {item.get("idx"): item for item in parsed if isinstance(item, dict)}
            cards = []
            for i, art in enumerate(articles[:10]):
                ai_item = by_idx.get(i)
                if ai_item and ai_item.get("claim"):
                    cards.append({
                        "article_link": art.get("link", ""),
                        "claim": str(ai_item["claim"])[:280],
                        "isReal": bool(ai_item.get("isReal", False)),
                        "category": str(ai_item.get("category") or "Viral News"),
                        "format": str(ai_item.get("format") or "social"),
                        "origin": f"Live · {art.get('source', 'Bureau')}",
                        "redFlag": str(ai_item.get("redFlag") or "Check primary bureau source.")[:140],
                        "explanation": str(ai_item.get("explanation") or art.get("title", ""))[:260],
                        "source": art.get("source", "Fact-Check Bureau"),
                        "sourceUrl": art.get("link", ""),
                        "mediaUrl": art.get("mediaUrl"),
                        "pubDate": art.get("pubDate"),
                        "isLive": True,
                    })
                else:
                    cards.append(_deterministic_card_from_article(art))
            return cards
    except Exception as e:
        print(f"[GameEngine Gemini Error] {e}")
        return [_deterministic_card_from_article(a) for a in articles]
