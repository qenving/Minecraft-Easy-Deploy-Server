"""
Security utilities for MineManager
Provides encrypted storage for sensitive data like API tokens
"""

import os
import json
import base64
from typing import Optional

# Try to import cryptography, fall back to base64 encoding if not available
try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False

SECURE_CONFIG_FILE = "secure_config.dat"
KEY_FILE = ".key"


class SecureStorage:
    """Encrypted storage for sensitive configuration data."""
    
    def __init__(self, base_dir: str = None):
        if base_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        self.base_dir = base_dir
        self.config_path = os.path.join(base_dir, SECURE_CONFIG_FILE)
        self.key_path = os.path.join(base_dir, KEY_FILE)
        self._fernet = None
        
        if HAS_CRYPTO:
            self._init_encryption()
    
    def _init_encryption(self):
        """Initialize or load encryption key."""
        if os.path.exists(self.key_path):
            with open(self.key_path, 'rb') as f:
                key = f.read()
        else:
            key = Fernet.generate_key()
            with open(self.key_path, 'wb') as f:
                f.write(key)
            # Hide the key file on Windows
            try:
                import ctypes
                ctypes.windll.kernel32.SetFileAttributesW(self.key_path, 2)  # FILE_ATTRIBUTE_HIDDEN
            except:
                pass
        
        self._fernet = Fernet(key)
    
    def save(self, key: str, value: str) -> bool:
        """Save a value securely."""
        try:
            # Load existing data
            data = self._load_all()
            
            # Add/update value
            if HAS_CRYPTO and self._fernet:
                encrypted = self._fernet.encrypt(value.encode()).decode()
                data[key] = {"encrypted": True, "value": encrypted}
            else:
                # Fallback: base64 (not secure, just obfuscation)
                encoded = base64.b64encode(value.encode()).decode()
                data[key] = {"encrypted": False, "value": encoded}
            
            # Save
            with open(self.config_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            return True
        except Exception as e:
            print(f"SecureStorage save error: {e}")
            return False
    
    def load(self, key: str) -> Optional[str]:
        """Load a value securely."""
        try:
            data = self._load_all()
            
            if key not in data:
                return None
            
            entry = data[key]
            value = entry.get("value", "")
            
            if entry.get("encrypted") and HAS_CRYPTO and self._fernet:
                return self._fernet.decrypt(value.encode()).decode()
            else:
                return base64.b64decode(value.encode()).decode()
                
        except Exception as e:
            print(f"SecureStorage load error: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """Delete a value."""
        try:
            data = self._load_all()
            if key in data:
                del data[key]
                with open(self.config_path, 'w') as f:
                    json.dump(data, f, indent=2)
            return True
        except Exception:
            return False
    
    def _load_all(self) -> dict:
        """Load all data from config file."""
        if not os.path.exists(self.config_path):
            return {}
        
        try:
            with open(self.config_path, 'r') as f:
                return json.load(f)
        except:
            return {}


# Singleton instance
_storage = None

def get_secure_storage() -> SecureStorage:
    """Get the singleton SecureStorage instance."""
    global _storage
    if _storage is None:
        _storage = SecureStorage()
    return _storage
