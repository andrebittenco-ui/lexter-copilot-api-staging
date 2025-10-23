from typing import Optional

from ldclient import Config, Context, LDClient

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import feature_flags
from lexter_copilot.external_services.users_api import users_api

launchdarkly_client = LDClient(Config(cfg.secrets.LAUNCH_DARKLY_API_SECRET_KEY.get_secret_value()))


def get_feature_flag_bool_by_company_id(
    flag_key: str,
    company_id: Optional[str] = None,
    default_value: bool = False,
) -> bool:
    """
    Get boolean feature flag value for a specific company from LaunchDarkly

    Args:
        flag_key: Feature flag identifier to check
        company_id: Company identifier to check the flag for
        default_value: Fallback value if flag cannot be retrieved

    Returns:
        Boolean flag value for that company
    """
    try:
        if not company_id:
            logger.warning("No company identifier provided, returning default value")
            return default_value

        company_context = Context.builder("user-key").set("company_id", company_id).build()
        flag_value = launchdarkly_client.variation(flag_key, company_context, default_value)
        # logger.debug(f"LaunchDarkly flag {flag_key} for company {company_id}: {flag_value}")

        return flag_value

    except Exception as e:
        logger.error(f"Error retrieving feature flag {flag_key} for company {company_id}: {str(e)}")
        return default_value


def get_feature_flag_bool(
    flag_key: str,
    user_id: Optional[str] = None,
    default_value: bool = False,
) -> bool:
    """Gets boolean feature flag value from LaunchDarkly for a user"""
    try:
        if not user_id or user_id == "test-user_id":
            # Use a default context to check global flag value
            default_context = Context.builder("default-key").build()
            flag_value = launchdarkly_client.variation(flag_key, default_context, default_value)
            logger.debug(f"LaunchDarkly flag {flag_key} global value: {flag_value}")
            return flag_value

        # Get user email from users API
        user_email = None
        try:
            user = users_api.get_user(user_id)
            user_email = user.get("email")
        except Exception as e:
            logger.error(f"Error getting user email for user {user_id}: {str(e)}")
            # Continue with the default value if we can't get the email

        # If we couldn't get a valid email, try with user_id directly
        if not user_email:
            user_context = Context.builder("user-key").set("user_id", user_id).build()
        else:
            user_context = Context.builder("user-key").set("email", user_email).build()

        flag_value = launchdarkly_client.variation(flag_key, user_context, default_value)
        return flag_value

    except Exception as e:
        logger.error(f"Error retrieving feature flag {flag_key} for user {user_id}: {str(e)}")
        return default_value


def get_feature_flag_bool_by_phone_number(
    flag_key: str,
    phone_number: Optional[str] = None,
    default_value: bool = False,
) -> bool:
    """
    Get boolean feature flag value for a specific phone number from LaunchDarkly

    Args:
        flag_key: Feature flag identifier to check
        phone_number: Phone number to check the flag for
        default_value: Fallback value if flag cannot be retrieved

    Returns:
        Boolean flag value for that phone number
    """
    try:
        if not phone_number:
            logger.warning("No phone number provided, returning default value")
            return default_value

        phone_context = Context.builder("user-key").set("phone_number", phone_number).build()
        flag_value = launchdarkly_client.variation(flag_key, phone_context, default_value)
        # logger.debug(f"LaunchDarkly flag {flag_key} for phone number {phone_number}: {flag_value}")

        return flag_value

    except Exception as e:
        logger.error(f"Error retrieving feature flag {flag_key} for phone number {phone_number}: {str(e)}")
        return default_value


def test_feature_flag():
    """Test feature flag retrieval with various scenarios"""
    # Test with valid user and flag
    test_user_id = "673fa3b63c215384759b6208"
    test_flag_key = feature_flags.SKIP_SLEEP_ENABLE
    flag_result = get_feature_flag_bool(flag_key=test_flag_key, user_id=test_user_id)
    print(f"Valid case - Flag {test_flag_key} value for user {test_user_id}: {flag_result}")

    # Test with invalid user
    test_user_id = "invalid_user_id"
    flag_result = get_feature_flag_bool(flag_key=test_flag_key, user_id=test_user_id)
    print(f"Invalid user - Flag {test_flag_key} value for user {test_user_id}: {flag_result}")

    # Test with invalid flag
    test_user_id = "603d34158c4ec11478b775a2"
    test_flag_key = "invalid_flag_key"
    flag_result = get_feature_flag_bool(flag_key=test_flag_key, user_id=test_user_id)
    print(f"Invalid flag - Flag {test_flag_key} value for user {test_user_id}: {flag_result}")

    # Test with phone number
    test_phone_number = "+5511950206297"
    test_flag_key = feature_flags.SKIP_SLEEP_ENABLE
    flag_result = get_feature_flag_bool_by_phone_number(flag_key=test_flag_key, phone_number=test_phone_number)
    print(f"Phone number test - Flag {test_flag_key} value for phone {test_phone_number}: {flag_result}")


def get_feature_flag_float(
    flag_key: str,
    default_value: float = -1.0,
) -> float:
    """
    Get float feature flag value from LaunchDarkly for a company or phone number

    Args:
        flag_key: Feature flag identifier to check
        company_id: Company identifier to check the flag for
        phone_number: Phone number to check the flag for
        default_value: Fallback value if flag cannot be retrieved

    Returns:
        Float flag value for that company or phone number
    """
    try:
        default_context = Context.builder("default-key").build()

        flag_value = launchdarkly_client.variation(flag_key, default_context, default_value)

        try:
            return float(flag_value)
        except (ValueError, TypeError) as conversion_error:
            logger.error(f"Error converting flag value to float for {flag_key}: {str(conversion_error)}")
            return default_value

    except Exception as e:
        logger.error(f"Error retrieving float feature flag {flag_key}: {str(e)}")
        return default_value
