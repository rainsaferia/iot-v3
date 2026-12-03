from app.core.encryption import decrypt_secret, encrypt_secret
from app.modules.data_sources.schemas import DataSourceOut


def test_fernet_secret_encryption_roundtrip_hides_plaintext():
    secret_payload = {"mqtt_username": "plant_a", "mqtt_password": "super-secret-password-999"}
    encrypted = encrypt_secret(secret_payload)

    assert isinstance(encrypted, bytes)
    assert b"super-secret-password-999" not in encrypted
    assert b"plant_a" not in encrypted

    decrypted = decrypt_secret(encrypted)
    assert decrypted == secret_payload


def test_datasource_output_schema_never_exposes_secrets():
    fields = set(DataSourceOut.model_fields.keys())
    assert "secrets" not in fields
    assert "encrypted_secrets" not in fields
    assert "has_secrets" in fields
