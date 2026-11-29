from .config_loader import read_config


MESSAGES = {language: read_config(f"messages_{language}") for language in ("en", "es")}


class Text:
    def __init__(self, language="en"):
        self.messages = MESSAGES.get(language, MESSAGES["en"])

    def __call__(self, key, **values):
        return self.messages[key].format(**values)


class UserError(ValueError):
    def __init__(self, key, **values):
        super().__init__(key)
        self.key = key
        self.values = values

    def localize(self, text):
        return text(self.key, **self.values)


EN = Text()
