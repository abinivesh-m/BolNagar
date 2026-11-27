"""Localisation strings for BolNagar.

Every phrase the product speaks or shows lives here so the UI and the
voice layer never drift apart. Four languages ship in the prototype:
English, Tamil, Hindi and Marathi.
"""

LANGS = {
    "en": {"label": "English", "native": "English", "tts": ["en-IN", "en-US", "en"], "asr": "en-IN"},
    "ta": {"label": "Tamil", "native": "தமிழ்", "tts": ["ta-IN", "ta", "ta-LK"], "asr": "ta-IN"},
    "hi": {"label": "Hindi", "native": "हिन्दी", "tts": ["hi-IN", "hi"], "asr": "hi-IN"},
    "mr": {"label": "Marathi", "native": "मराठी", "tts": ["mr-IN", "mr"], "asr": "mr-IN"},
}

CATEGORIES = ["water", "electricity", "streetlight", "road", "garbage", "drainage"]

CATEGORY_LABELS = {
    "en": {
        "water": "Water supply", "electricity": "Electricity", "streetlight": "Streetlight",
        "road": "Road damage", "garbage": "Garbage", "drainage": "Drainage",
    },
    "ta": {
        "water": "குடிநீர்", "electricity": "மின்சாரம்", "streetlight": "தெரு விளக்கு",
        "road": "சாலை சேதம்", "garbage": "குப்பை", "drainage": "சாக்கடை",
    },
    "hi": {
        "water": "पानी की आपूर्ति", "electricity": "बिजली", "streetlight": "स्ट्रीट लाइट",
        "road": "सड़क क्षति", "garbage": "कचरा", "drainage": "नाली",
    },
    "mr": {
        "water": "पाणीपुरवठा", "electricity": "वीज", "streetlight": "पथदिवे",
        "road": "रस्ता खराब", "garbage": "कचरा", "drainage": "गटार",
    },
}

STATUS_LABELS = {
    "en": {"filed": "Filed", "assigned": "Assigned", "in_progress": "Work in progress", "resolved": "Resolved"},
    "ta": {"filed": "பதிவு செய்யப்பட்டது", "assigned": "ஒதுக்கப்பட்டது", "in_progress": "பணி நடைபெறுகிறது", "resolved": "தீர்க்கப்பட்டது"},
    "hi": {"filed": "दर्ज", "assigned": "सौंपा गया", "in_progress": "काम चल रहा है", "resolved": "हल हो गया"},
    "mr": {"filed": "नोंदवले", "assigned": "नियुक्त", "in_progress": "काम सुरू", "resolved": "निकाली"},
}

# Short lines the browser speaks during hands-free navigation.
SPOKEN_UI = {
    "en": {
        "ask_ref": "Say your reference number. For example: B N, four K, seven P.",
        "yes_no": "Say yes to file it, or no to speak again.",
        "filed_followup": "Say status to hear updates, or admin to open the dashboard.",
        "no_match": "I could not match that. Please say the six characters of your reference.",
        "greeting": "BolNagar. Tell me your complaint, or say status to track one.",
        "switch": "Language set to English.",
        "cancelled": "Cancelled. Tell me your complaint.",
        "offline": "Saved on this device. It will be sent when the network returns.",
        "voice_sample": "Voice check. This is the BolNagar assistant. Tap the microphone and tell me your complaint.",
    },
    "ta": {
        "ask_ref": "உங்கள் குறிப்பு எண்ணை சொல்லுங்கள். உதாரணம்: பி என், நான்கு கே, ஏழு பி.",
        "yes_no": "பதிவு செய்ய 'ஆம்' என்று சொல்லுங்கள், மீண்டும் பேச 'இல்லை'.",
        "filed_followup": "நிலை அறிய 'நிலை' என்று சொல்லுங்கள்.",
        "no_match": "பொருந்தவில்லை. குறிப்பு எண்ணின் ஆறு எழுத்துகளை சொல்லுங்கள்.",
        "greeting": "போல்நகர். உங்கள் புகாரை சொல்லுங்கள், அல்லது 'நிலை' என்று சொல்லுங்கள்.",
        "switch": "மொழி தமிழ் ஆக அமைக்கப்பட்டது.",
        "cancelled": "ரத்து செய்யப்பட்டது. புகாரை சொல்லுங்கள்.",
        "offline": "இந்த சாதனத்தில் சேமிக்கப்பட்டது. இணையம் வந்ததும் அனுப்பப்படும்.",
        "voice_sample": "குரல் சோதனை. இது போல்நகர் உதவியாளர். ஒலிவாங்கியை தட்டி உங்கள் புகாரை சொல்லுங்கள்.",
    },
    "hi": {
        "ask_ref": "अपनी संदर्भ संख्या बोलिए। उदाहरण: बी एन, चार के, सात पी।",
        "yes_no": "दर्ज करने के लिए 'हाँ' बोलिए, फिर से बोलने के लिए 'नहीं'।",
        "filed_followup": "स्थिति सुनने के लिए 'स्थिति' बोलिए।",
        "no_match": "मेल नहीं खाया। संदर्भ के छह अक्षर बोलिए।",
        "greeting": "बोलनगर। अपनी शिकायत बोलिए, या 'स्थिति' बोलिए।",
        "switch": "भाषा हिन्दी कर दी गई।",
        "cancelled": "रद्द। अपनी शिकायत बोलिए।",
        "offline": "इस डिवाइस पर सहेजा गया। नेटवर्क आने पर भेजा जाएगा।",
        "voice_sample": "आवाज़ जाँच। यह बोलनगर सहायक है। माइक दबाकर अपनी शिकायत बोलिए।",
    },
    "mr": {
        "ask_ref": "तुमचा संदर्भ क्रमांक सांगा. उदाहरण: बी एन, चार के, सात पी.",
        "yes_no": "नोंदवण्यासाठी 'हो' म्हणा, पुन्हा बोलण्यासाठी 'नाही'.",
        "filed_followup": "स्थिती ऐकण्यासाठी 'स्थिती' म्हणा.",
        "no_match": "जुळले नाही. संदर्भाचे सहा अक्षर सांगा.",
        "greeting": "बोलनगर. तुमची तक्रार सांगा, किंवा 'स्थिती' म्हणा.",
        "switch": "भाषा मराठी केली.",
        "cancelled": "रद्द. तुमची तक्रार सांगा.",
        "offline": "या डिव्हाइसवर साठवले. नेटवर्क आल्यावर पाठवले जाईल.",
        "voice_sample": "आवाज तपासणी. हा बोलनगर सहायक आहे. माइक दाबून तुमची तक्रार सांगा.",
    },
}

# Spoken / on-screen copy. {placeholders} are filled with .format().
TEXT = {
    "en": {
        "greeting": "Welcome to BolNagar. Tell me your complaint in your own words.",
        "listening": "Listening… speak naturally.",
        "ask_category": "I could not tell the issue. Is it water, electricity, streetlight, road, garbage or drainage?",
        "ask_area": "Which area or landmark is this near?",
        "confirm": "You said: {category} problem in {area}, for {duration}. Is that correct?",
        "filed": "Your complaint is registered. Reference number {ref}. It should be resolved by {due}. An SMS has been sent.",
        "cluster_note": "This is report {n} of the same issue in {area}, so it is grouped with the others.",
        "not_found": "I could not find complaint {ref}. Please check the number and try again.",
        "status": "Complaint {ref} is {status}. Expected resolution: {due}.",
        "resolved_note": "This complaint was resolved on {date}.",
        "urgent_note": "I have marked this as urgent.",
        "empty": "I did not catch that. Please say it again.",
        "multiple": "I found more than one complaint for that number. Please say the reference number.",
        "saved_offline": "The network is down, so I saved your complaint on this device. It will be sent automatically.",
    },
    "ta": {
        "greeting": "போல்நகர்-க்கு வருக. உங்கள் புகாரை உங்கள் வார்த்தைகளில் சொல்லுங்கள்.",
        "listening": "கேட்கிறேன்… இயல்பாக பேசுங்கள்.",
        "ask_category": "பிரச்சினை புரியவில்லை. தண்ணீரா, மின்சாரமா, தெரு விளக்கா, சாலையா, குப்பையா, சாக்கடையா?",
        "ask_area": "எந்த பகுதி அல்லது அடையாளம் அருகில்?",
        "confirm": "நீங்கள் சொன்னது: {area}-ல் {category} பிரச்சினை, {duration} ஆக. சரியா?",
        "filed": "உங்கள் புகார் பதிவாகிவிட்டது. குறிப்பு எண் {ref}. {due}-க்குள் தீர்க்கப்படும். குறுஞ்செய்தி அனுப்பப்பட்டது.",
        "cluster_note": "இதே பிரச்சினை {area}-ல் {n} பேர் சொல்லியுள்ளனர், எனவே இது அவர்களுடன் இணைக்கப்பட்டது.",
        "not_found": "{ref} என்ற புகார் கிடைக்கவில்லை. எண்ணை சரிபார்க்கவும்.",
        "status": "புகார் {ref} நிலை: {status}. எதிர்பார்க்கப்படும் தீர்வு: {due}.",
        "resolved_note": "இந்த புகார் {date}-ல் தீர்க்கப்பட்டது.",
        "urgent_note": "இதை அவசரமாக குறித்துள்ளேன்.",
        "empty": "புரியவில்லை. மீண்டும் சொல்லுங்கள்.",
        "multiple": "அந்த எண்ணுக்கு ஒன்றுக்கு மேற்பட்ட புகார்கள் உள்ளன. குறிப்பு எண்ணை சொல்லுங்கள்.",
        "saved_offline": "இணையம் இல்லை, எனவே புகார் இந்த சாதனத்தில் சேமிக்கப்பட்டது. தானாக அனுப்பப்படும்.",
    },
    "hi": {
        "greeting": "बोलनगर में आपका स्वागत है। अपनी शिकायत अपने शब्दों में बोलिए।",
        "listening": "सुन रही हूँ… सहज बोलिए।",
        "ask_category": "समस्या समझ नहीं आई। पानी, बिजली, स्ट्रीट लाइट, सड़क, कचरा या नाली?",
        "ask_area": "कौन सा इलाका या पहचान-चिह्न पास है?",
        "confirm": "आपने कहा: {area} में {category} की समस्या, {duration} से। सही है?",
        "filed": "आपकी शिकायत दर्ज हो गई। संदर्भ संख्या {ref}. {due} तक हल होनी चाहिए। एसएमएस भेजा गया।",
        "cluster_note": "{area} में यही समस्या {n} लोगों ने बताई है, इसलिए इसे उनके साथ जोड़ दिया गया है।",
        "not_found": "शिकायत {ref} नहीं मिली। कृपया संख्या जाँचें।",
        "status": "शिकायत {ref} की स्थिति: {status}. अपेक्षित समाधान: {due}.",
        "resolved_note": "यह शिकायत {date} को हल हुई।",
        "urgent_note": "इसे अत्यावश्यक चिह्नित किया है।",
        "empty": "समझ नहीं आया। फिर से बोलिए।",
        "multiple": "उस नंबर पर एक से अधिक शिकायतें हैं। कृपया संदर्भ संख्या बोलिए।",
        "saved_offline": "नेटवर्क नहीं है, इसलिए शिकायत इस डिवाइस पर सहेजी गई। अपने आप भेज दी जाएगी।",
    },
    "mr": {
        "greeting": "बोलनगर मध्ये आपले स्वागत आहे. तुमची तक्रार तुमच्या शब्दांत सांगा.",
        "listening": "ऐकत आहे… सहज बोला.",
        "ask_category": "समस्या समजली नाही. पाणी, वीज, पथदिवा, रस्ता, कचरा की गटार?",
        "ask_area": "कोणता परिसर किंवा खूण जवळ आहे?",
        "confirm": "तुम्ही म्हणालात: {area} मध्ये {category} ची समस्या, {duration} पासून. बरोबर आहे?",
        "filed": "तुमची तक्रार नोंदवली. संदर्भ क्रमांक {ref}. {due} पर्यंत निकाली निघावी. एसएमएस पाठवला.",
        "cluster_note": "हीच समस्या {area} मध्ये {n} जणांनी सांगितली आहे, म्हणून ती त्यांच्यासोबत जोडली आहे.",
        "not_found": "तक्रार {ref} सापडली नाही. क्रमांक तपासा.",
        "status": "तक्रार {ref} ची स्थिती: {status}. अपेक्षित निराकरण: {due}.",
        "resolved_note": "ही तक्रार {date} रोजी निकाली.",
        "urgent_note": "हे तातडीचे म्हणून नोंदवले.",
        "empty": "समजले नाही. पुन्हा सांगा.",
        "multiple": "त्या क्रमांकावर एकापेक्षा जास्त तक्रारी आहेत. कृपया संदर्भ क्रमांक सांगा.",
        "saved_offline": "नेटवर्क नाही, म्हणून तक्रार या डिव्हाइसवर साठवली. आपोआप पाठवली जाईल.",
    },
}


def t(lang: str, key: str, **kw) -> str:
    """Look up a phrase, falling back to English, then to the key itself."""
    lang = lang if lang in TEXT else "en"
    phrase = TEXT[lang].get(key) or TEXT["en"].get(key) or key
    try:
        return phrase.format(**kw)
    except (KeyError, IndexError):
        return phrase


def category_label(lang: str, category: str) -> str:
    return CATEGORY_LABELS.get(lang, CATEGORY_LABELS["en"]).get(category, category)


def status_label(lang: str, status: str) -> str:
    return STATUS_LABELS.get(lang, STATUS_LABELS["en"]).get(status, status)
