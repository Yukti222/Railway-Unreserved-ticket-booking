from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def generate_keypair() -> tuple[Path, Path]:
    backend_dir = Path(__file__).resolve().parents[1]
    keys_dir = backend_dir / "keys"
    keys_dir.mkdir(parents=True, exist_ok=True)

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    private_path = keys_dir / "private.pem"
    public_path = keys_dir / "public.pem"
    private_path.write_bytes(private_pem)
    public_path.write_bytes(public_pem)

    return private_path, public_path


if __name__ == "__main__":
    private_path, public_path = generate_keypair()
    print(f"Generated private key: {private_path}")
    print(f"Generated public key: {public_path}")
