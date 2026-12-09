"""
prompt_builder.py — turns a template into real prompts.

The customer never writes a prompt. A template prompt has empty "slots":

    "{product} stands on a stand. Golden sparkles fall. {camera}."

This class fills the slots:
  {product}, {material}, {extra}  -> from the product type the customer picked
  {camera}                        -> a random camera move (so videos are not all the same)
  {name}, {price}, {offer}        -> from the customer's form (used in the text on screen)

Later, a vision AI (for example Ollama + Gemma 3) can look at the photo
and fill {product}, {material}, {extra} by itself.
"""
import random

# Words for each product type. Add a new type here.
PRODUCT_WORDS = {
    "perfume": {"product": "a golden perfume bottle", "material": "glass", "extra": "soft rose petals fall slowly"},
    "watch": {"product": "a luxury wristwatch", "material": "polished metal", "extra": "small golden light dots float"},
    "jewelry": {"product": "a gold jewelry piece", "material": "shiny gold", "extra": "tiny sparkles float"},
    "cosmetics": {"product": "a cosmetic jar", "material": "smooth glass", "extra": "soft flower petals fall slowly"},
    "clothing": {"product": "a folded fabric dress", "material": "soft fabric", "extra": "soft flower petals fall slowly"},
    "other": {"product": "a premium product", "material": "smooth surface", "extra": "small golden light dots float"},
}

# One of these is picked at random for every shot.
CAMERA_MOVES = [
    "The camera slowly pushes in",
    "The camera slowly pulls back",
    "The camera slowly moves to the right",
    "The camera slowly moves to the left",
]


def capitalize_sentences(text):
    """'a bottle stands. soft petals fall.' -> 'A bottle stands. Soft petals fall.'"""
    sentences = text.split(". ")
    return ". ".join(s[:1].upper() + s[1:] for s in sentences)


class PromptBuilder:
    def __init__(self, seed):
        # The same seed always gives the same random choices.
        # A new seed = a new variant of the same template.
        self.rng = random.Random(seed)

    def shot_prompts(self, template, product_type):
        """Return one finished prompt for each shot in the template."""
        words = PRODUCT_WORDS.get(product_type, PRODUCT_WORDS["other"])
        prompts = []
        for shot in template["shots"]:
            slots = dict(words, camera=self.rng.choice(CAMERA_MOVES))
            prompts.append(capitalize_sentences(shot["prompt"].format(**slots)))
        return prompts

    def screen_texts(self, template, form):
        """Fill the on-screen text. Empty texts are skipped.

        form is a dict like: {"name": "Royal Attar", "price": "৳1200", "offer": "20% OFF"}
        """
        texts = []
        for item in template.get("texts", []):
            text = item["text"].format(**form).strip()
            if text:
                texts.append(dict(item, text=text))
        return texts
