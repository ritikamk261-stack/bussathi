from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import Fare, Route, RouteStop, Stop

# Clearly illustrative locations/schedules for local development; not official transit data.
ROUTE_SPECS = [
    ("1", "KSRTC Stand – Vidyanagar", "#0FB5A6", ["KSRTC Bus Stand", "City Bus Stand", "Railway Station", "PJ Extension", "Bapuji Institute", "Vidyanagar", "BIET Gate", "Shamanur Road", "District Hospital", "KSRTC Bus Stand"]),
    ("2", "City Bus Stand – Shamanur", "#FF7A3D", ["City Bus Stand", "Clock Tower", "Market Circle", "Shamanur Road", "Shamanur Village", "Avaragere Road", "Hadadi Road", "District Hospital", "Railway Station", "City Bus Stand"]),
    ("3", "Railway Station – Hadadi Road", "#7C6CF2", ["Railway Station", "PJ Extension", "Ashoka Road", "Bapuji Institute", "Vidyanagar", "Hadadi Road", "Housing Board", "S.S. Layout", "Market Circle", "Railway Station"]),
    ("4", "KSRTC Stand – Bapuji Campus", "#4DA8FF", ["KSRTC Bus Stand", "City Bus Stand", "Anekonda", "Old P.B. Road", "Bapuji Institute", "Engineering College Gate", "Vidyanagar", "Laxmi Flour Mill", "Shamanur Road", "KSRTC Bus Stand"]),
    ("5", "PJ Extension – Avaragere", "#E85D9E", ["PJ Extension", "Railway Station", "Court Circle", "District Hospital", "Market Circle", "Shamanur Road", "Hadadi Road", "Avaragere Road", "Avaragere", "PJ Extension"]),
    ("6", "City Bus Stand – BIET", "#77A63B", ["City Bus Stand", "Clock Tower", "District Hospital", "PJ Extension", "Bapuji Institute", "BIET Gate", "Vidyanagar", "Housing Board", "Ashoka Road", "City Bus Stand"]),
    ("7", "Railway Station – Anekonda", "#D39414", ["Railway Station", "PJ Extension", "Market Circle", "Old P.B. Road", "Anekonda", "Shamanur Road", "District Hospital", "Clock Tower", "City Bus Stand", "Railway Station"]),
    ("8", "KSRTC Stand – S.S. Layout", "#198A91", ["KSRTC Bus Stand", "City Bus Stand", "Court Circle", "S.S. Layout", "Hadadi Road", "Vidyanagar", "Bapuji Institute", "Avaragere Road", "Railway Station", "KSRTC Bus Stand"]),
]
ROUTE_EXTENSIONS = [
    ["MCC A Block", "MCC B Block", "Nittuvalli Main Road", "Bapuji Nagar", "Telecom Colony", "Saptagiri Layout"],
    ["Shamanur Main Gate", "Vinoba Nagar", "Gandhi Circle", "Market Yard", "Bethur Road Junction", "Nirmala School"],
    ["Kunduwada Lake Road", "J.H. Patel Circle", "S.S. Layout Cross", "DCM Township", "K.B. Extension", "Davanagere University"],
    ["Laxmi Flour Mill Cross", "Anjaneya Badavane", "P.J. Extension Cross", "Ashoka Road Circle", "Dental College Road", "Bapuji Campus"],
    ["Avaragere Colony", "Old Police Quarters", "Court Road", "J.J.M. Medical College", "MCC B Block Cross", "Shamanur Gate"],
    ["Vidyanagar Main Road", "BIET Hostel Gate", "Honnali Road Junction", "Government Hospital Gate", "Mahatma Gandhi Circle", "Bapuji Nagar Park"],
    ["Anekonda Road Cross", "Lokikere Road Junction", "Nittuvalli Extension", "RMC Yard Gate", "New Bus Stand Road", "Vinoba Nagar Park"],
    ["S.S. Layout B Block", "Kumbara Oni", "Bethur Road", "MCC A Block Cross", "Harihar Road Junction", "Old P.B. Road Extension"],
]
BASE = (14.4644, 75.9218)
STOP_TRANSLATIONS = {
    "KSRTC Bus Stand": ("ಕೆಎಸ್‌ಆರ್‌ಟಿಸಿ ಬಸ್ ನಿಲ್ದಾಣ", "केएसआरटीसी बस स्टैंड"),
    "City Bus Stand": ("ನಗರ ಬಸ್ ನಿಲ್ದಾಣ", "सिटी बस स्टैंड"),
    "Railway Station": ("ರೈಲು ನಿಲ್ದಾಣ", "रेलवे स्टेशन"),
    "PJ Extension": ("ಪಿ.ಜೆ. ಎಕ್ಸ್ಟೆನ್ಷನ್", "पी.जे. एक्सटेंशन"),
    "Bapuji Institute": ("ಬಾಪೂಜಿ ಇನ್ಸ್ಟಿಟ್ಯೂಟ್", "बापूजी इंस्टीट्यूट"),
    "Vidyanagar": ("ವಿದ್ಯಾನಗರ", "विद्यानगर"),
    "BIET Gate": ("ಬಿಐಇಟಿ ಗೇಟ್", "बीआईईटी गेट"),
    "Shamanur Road": ("ಶಾಮನೂರು ರಸ್ತೆ", "शामनूर रोड"),
    "District Hospital": ("ಜಿಲ್ಲಾ ಆಸ್ಪತ್ರೆ", "जिला अस्पताल"),
    "Market Circle": ("ಮಾರ್ಕೆಟ್ ಸರ್ಕಲ್", "मार्केट सर्कल"),
    "Clock Tower": ("ಗಡಿಯಾರ ಗೋಪುರ", "घंटाघर"),
    "Hadadi Road": ("ಹದಡಿ ರಸ್ತೆ", "हदड़ी रोड"),
    "Avaragere Road": ("ಅವರಗೆರೆ ರಸ್ತೆ", "अवरगेरे रोड"),
    "Avaragere": ("ಅವರಗೆರೆ", "अवरगेरे"),
    "S.S. Layout": ("ಎಸ್.ಎಸ್. ಲೇಔಟ್", "एस.एस. लेआउट"),
    "Anekonda": ("ಅನೇಕೊಂಡ", "अनेकोंडा"),
    "Court Circle": ("ಕೋರ್ಟ್ ಸರ್ಕಲ್", "कोर्ट सर्कल"),
    "Ashoka Road": ("ಅಶೋಕ ರಸ್ತೆ", "अशोक रोड"),
}
ROUTE_TRANSLATIONS = {
    "1": ("ಕೆಎಸ್‌ಆರ್‌ಟಿಸಿ ನಿಲ್ದಾಣ – ವಿದ್ಯಾನಗರ", "केएसआरटीसी स्टैंड – विद्यानगर"),
    "2": ("ನಗರ ಬಸ್ ನಿಲ್ದಾಣ – ಶಾಮನೂರು", "सिटी बस स्टैंड – शामनूर"),
    "3": ("ರೈಲು ನಿಲ್ದಾಣ – ಹದಡಿ ರಸ್ತೆ", "रेलवे स्टेशन – हदड़ी रोड"),
    "4": ("ಕೆಎಸ್‌ಆರ್‌ಟಿಸಿ ನಿಲ್ದಾಣ – ಬಾಪೂಜಿ ಕ್ಯಾಂಪಸ್", "केएसआरटीसी स्टैंड – बापूजी कैंपस"),
    "5": ("ಪಿ.ಜೆ. ಎಕ್ಸ್ಟೆನ್ಷನ್ – ಅವರಗೆರೆ", "पी.जे. एक्सटेंशन – अवरगेरे"),
    "6": ("ನಗರ ಬಸ್ ನಿಲ್ದಾಣ – ಬಿಐಇಟಿ", "सिटी बस स्टैंड – बीआईईटी"),
    "7": ("ರೈಲು ನಿಲ್ದಾಣ – ಅನೇಕೊಂಡ", "रेलवे स्टेशन – अनेकोंडा"),
    "8": ("ಕೆಎಸ್‌ಆರ್‌ಟಿಸಿ ನಿಲ್ದಾಣ – ಎಸ್.ಎಸ್. ಲೇಔಟ್", "केएसआरटीसी स्टैंड – एस.एस. लेआउट"),
}

def seed_database(db: Session) -> None:
    if db.scalar(select(Route.id).limit(1)):
        return
    stop_by_name = {}
    for route_index, (number, name, colour, stop_names) in enumerate(ROUTE_SPECS):
        localized_route = ROUTE_TRANSLATIONS.get(number, (name, name))
        route = Route(short_name=number, long_name=name, long_name_en=name, long_name_kn=localized_route[0], long_name_hi=localized_route[1], colour=colour, frequency_minutes=15 + (route_index % 3) * 5)
        db.add(route)
        db.flush()
        for seq, stop_name in enumerate(stop_names):
            if stop_name not in stop_by_name:
                # Small deterministic offsets make the seed useful for proximity demos.
                offset = len(stop_by_name)
                kn, hi = STOP_TRANSLATIONS.get(stop_name, (stop_name, stop_name))
                stop = Stop(name=stop_name, name_en=stop_name, name_kn=kn, name_hi=hi, lat=BASE[0] + ((offset % 7) - 3) * 0.006, lon=BASE[1] + ((offset % 9) - 4) * 0.007, wheelchair_accessible=offset % 4 == 0)
                db.add(stop)
                db.flush()
                stop_by_name[stop_name] = stop.id
            db.add(RouteStop(route_id=route.id, stop_id=stop_by_name[stop_name], sequence=seq, scheduled_offset=seq * 8))
        for extension_index, stop_name in enumerate(ROUTE_EXTENSIONS[route_index], start=len(stop_names)):
            if stop_name not in stop_by_name:
                offset = len(stop_by_name)
                kn, hi = STOP_TRANSLATIONS.get(stop_name, (stop_name, stop_name))
                stop = Stop(name=stop_name, name_en=stop_name, name_kn=kn, name_hi=hi, lat=BASE[0] + ((offset % 7) - 3) * 0.006, lon=BASE[1] + ((offset % 9) - 4) * 0.007, wheelchair_accessible=offset % 4 == 0)
                db.add(stop)
                db.flush()
                stop_by_name[stop_name] = stop.id
            db.add(RouteStop(route_id=route.id, stop_id=stop_by_name[stop_name], sequence=extension_index, scheduled_offset=extension_index * 8))
        db.add(Fare(route_id=route.id, amount=10 + route_index, category="ordinary"))
        db.add(Fare(route_id=route.id, amount=5 + route_index * 0.5, category="student"))
    db.commit()
