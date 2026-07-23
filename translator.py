import polib
from deep_translator import GoogleTranslator
import time

LANGUAGE_MAP = {
    # "en": "english",
    "es": "spanish",
    "fr": "french",
    "de": "german",
    # "pt": "portuguese",
    "it": "italian",
    # "nl": "dutch",
    # "ru": "russian",
    "ar": "arabic",
    # "tr": "turkish",
    # "hi": "hindi",
    # "bn": "bengali",
    # "ur": "urdu",
    # "ta": "tamil",
    # "te": "telugu",
    # "zh": "chinese (simplified)",
    # "ja": "japanese",
    # "ko": "korean",
    # "id": "indonesian",
    # "vi": "vietnamese",
    # "th": "thai",
    # "ms": "malay",
    # "pl": "polish",
    # "uk": "ukrainian",
    # "fil": "filipino",
}

BASE_PATH = "/Users/Apple/VSCode_Projects/Personal/coglex/translations"

PO_FILES = [
    f"{BASE_PATH}/{lang}/LC_MESSAGES/messages.po"
    for lang in LANGUAGE_MAP.keys()
]

print("Files to Translate: ", PO_FILES)

try:
    for po_path, lang_code in zip(PO_FILES, LANGUAGE_MAP.keys()):
        print(f"Translating: {lang_code}")
        po = polib.pofile(po_path)
        translator = GoogleTranslator(source='en', target=lang_code)

        for entry in po.untranslated_entries():
            if not entry.msgid.strip():
                continue
            try:
                print(f"Translating: {entry.msgid}")
                entry.msgstr = translator.translate(entry.msgid)
                print(f"Translated: {entry.msgstr}")
                # time.sleep(0.3)
            except Exception as ex:
                print(f"Failed on '{entry.msgid}': {ex}")
                continue

        po.save(po_path)
        print(f"Done: {po_path}")

except KeyboardInterrupt:
    print("Interrupted by user. Exiting...")

po.save(po_path)
print(f"Saved: {po_path}")
print("All Translated.")
