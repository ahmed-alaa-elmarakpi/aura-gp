from django.db import models

from .encryption import decrypt, encrypt


class EncryptedTextField(models.TextField):
    """TextField stored as a Fernet token.

    Encrypted on the way into the database, decrypted on the way out.
    Because the stored value is randomised ciphertext, the column cannot be
    searched, filtered or indexed by content.
    """

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        if value is None:
            return None
        return encrypt(value)

    def from_db_value(self, value, expression, connection):
        if value is None:
            return None
        return decrypt(value)
