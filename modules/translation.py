
from functools import lru_cache

import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM


MODEL_NAME = "facebook/nllb-200-distilled-600M"

LANGUAGE_CODES = {
    "Telugu": "tel_Telu",
    "Hindi": "hin_Deva"
}


@lru_cache(maxsize=1)
def load_translation_model():

    print("Loading DriveGuard translation model...")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    tokenizer.src_lang = "eng_Latn"

    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)

    model.eval()

    device = torch.device("cpu")
    model.to(device)

    print("Translation model loaded successfully!")

    return tokenizer, model


def translate_announcement(text, target_language):

    if not text or not text.strip():
        return ""

    if target_language not in LANGUAGE_CODES:
        raise ValueError(
            f"Unsupported target language: {target_language}"
        )

    try:

        tokenizer, model = load_translation_model()

        target_code = LANGUAGE_CODES[target_language]

        target_token_id = tokenizer.convert_tokens_to_ids(
            target_code
        )

        if target_token_id is None or target_token_id == tokenizer.unk_token_id:
            raise ValueError(
                f"Language token not found: {target_code}"
            )

        inputs = tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=512
        )

        with torch.no_grad():

            translated_tokens = model.generate(
                **inputs,
                forced_bos_token_id=target_token_id,
                max_new_tokens=150,
                num_beams=4
            )

        translated_text = tokenizer.batch_decode(
            translated_tokens,
            skip_special_tokens=True
        )[0]

        if not translated_text.strip():
            raise ValueError(
                f"{target_language} translation returned empty text."
            )

        print(f"{target_language} translation successful.")

        return translated_text

    except Exception as error:

        print(
            f"{target_language} translation failed: {error}"
        )

        raise
