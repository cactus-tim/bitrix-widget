import hmac
import hashlib
import json
from cryptography.fernet import Fernet
from config import settings
import base64


class SecurityManager:
    def __init__(self):
        self.hmac_secret = settings.HMAC_SECRET_KEY.encode()
        # Generate or use encryption key for message encryption
        if settings.ENCRYPTION_KEY:
            # Ensure the key is properly formatted for Fernet
            key = settings.ENCRYPTION_KEY.encode()
            if len(key) != 32:
                # If key is not 32 bytes, derive it using SHA256
                key = hashlib.sha256(key).digest()
            self.encryption_key = base64.urlsafe_b64encode(key)
        else:
            # Generate a new key if none provided
            self.encryption_key = Fernet.generate_key()
        
        self.cipher = Fernet(self.encryption_key)
    
    def generate_hmac_signature(self, data: dict, nonce: str) -> str:
        """Generate HMAC-SHA256 signature for outgoing requests"""
        # Create payload string for signing
        payload = json.dumps(data, sort_keys=True, separators=(',', ':'))
        message = f"{payload}{nonce}"
        
        signature = hmac.new(
            self.hmac_secret,
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return signature
    
    def verify_hmac_signature(self, data: dict, nonce: str, signature: str) -> bool:
        """Verify HMAC-SHA256 signature for incoming requests"""
        expected_signature = self.generate_hmac_signature(data, nonce)
        return hmac.compare_digest(expected_signature, signature)
    
    def encrypt_message(self, message: str) -> str:
        """Encrypt message content for storage"""
        encrypted_data = self.cipher.encrypt(message.encode())
        return base64.b64encode(encrypted_data).decode()
    
    def decrypt_message(self, encrypted_message: str) -> str:
        """Decrypt message content from storage"""
        encrypted_data = base64.b64decode(encrypted_message.encode())
        decrypted_data = self.cipher.decrypt(encrypted_data)
        return decrypted_data.decode()


# Global security manager instance
security_manager = SecurityManager()

