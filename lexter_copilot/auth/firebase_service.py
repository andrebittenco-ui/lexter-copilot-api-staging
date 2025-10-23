import json

import firebase_admin
from firebase_admin import auth, credentials

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg


class FirebaseService:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(FirebaseService, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        try:
            service_account_json_str = cfg.secrets.LAAS_FIREBASE_PRIVATE_KEY_SECRET_KEY
            logger.info("Initializing Firebase Admin SDK from secret")
            service_account_info = json.loads(service_account_json_str.get_secret_value())
            cred = credentials.Certificate(service_account_info)
            if not firebase_admin._apps:
                firebase_admin.initialize_app(cred)
                logger.info("Firebase Admin SDK initialized successfully")
            else:
                logger.info("Firebase Admin SDK already initialized")
            self.__class__._initialized = True

        except Exception as e:
            logger.error(f"Failed to initialize Firebase Admin SDK: {e}")
            self.__class__._initialized = False

    def authorize(self, token: str) -> dict:
        if not self._initialized:
            raise Exception("Firebase service not initialized")
        try:
            decoded_token = auth.verify_id_token(token)
            return decoded_token
        except Exception as e:
            logger.error(f"Error verifying Firebase token: {e}")
            raise


firebase_service = FirebaseService()
