"""
Authentication utilities for the Robo Advisor frontend.
"""
from typing import Dict, Any, Optional, Tuple
import streamlit as st
from ..config import SESSION_KEYS, get_endpoint
from ..services.api_client import get_api_client, login as api_login

def is_authenticated() -> bool:
    """Check if the user is currently authenticated."""
    return SESSION_KEYS['AUTH_TOKEN'] in st.session_state and \
           st.session_state[SESSION_KEYS['AUTH_TOKEN']] is not None

def get_auth_token() -> Optional[str]:
    """Get the current authentication token."""
    return st.session_state.get(SESSION_KEYS['AUTH_TOKEN'])

def get_current_user() -> Optional[Dict[str, Any]]:
    """Get the current user's data."""
    return st.session_state.get(SESSION_KEYS['USER_DATA'])

def login(username: str, password: str) -> Tuple[bool, Optional[str]]:
    """
    Attempt to log in with the given credentials.
    
    Args:
        username: The username
        password: The password
        
    Returns:
        Tuple of (success, error_message)
    """
    try:
        # Call the API login
        response = api_login(username, password)
        
        if response and 'access_token' in response:
            # Store the token and user data in session state
            st.session_state[SESSION_KEYS['AUTH_TOKEN']] = response['access_token']
            st.session_state[SESSION_KEYS['USER_DATA']] = response.get('user', {})
            return True, None
        
        return False, "Invalid username or password"
        
    except Exception as e:
        return False, str(e)

def logout() -> None:
    """Log out the current user."""
    # Clear the session state
    for key in [SESSION_KEYS['AUTH_TOKEN'], SESSION_KEYS['USER_DATA']]:
        if key in st.session_state:
            del st.session_state[key]

def require_auth() -> bool:
    """
    Check if the user is authenticated, and redirect to login if not.
    
    Returns:
        bool: True if authenticated, False otherwise
    """
    if not is_authenticated():
        st.session_state['redirect_to'] = st.experimental_get_query_params().get('page', ['dashboard'])[0]
        st.experimental_set_query_params(page='login')
        st.experimental_rerun()
        return False
    return True

def get_auth_headers() -> Dict[str, str]:
    """
    Get the authentication headers for API requests.
    
    Returns:
        Dict containing the Authorization header
    """
    token = get_auth_token()
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}

def refresh_user_data() -> bool:
    """
    Refresh the current user's data from the API.
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not is_authenticated():
        return False
        
    try:
        client = get_api_client()
        user_data = client.get_user_info()
        if user_data:
            st.session_state[SESSION_KEYS['USER_DATA']] = user_data
            return True
    except Exception:
        pass
    return False

def has_permission(permission: str) -> bool:
    """
    Check if the current user has the specified permission.
    
    Args:
        permission: The permission to check (e.g., 'trading', 'admin')
        
    Returns:
        bool: True if the user has the permission, False otherwise
    """
    if not is_authenticated():
        return False
        
    user_data = get_current_user()
    if not user_data:
        return False
        
    # Check for admin override
    if user_data.get('is_superuser', False) or user_data.get('is_staff', False):
        return True
        
    # Check specific permissions
    user_permissions = user_data.get('permissions', [])
    return permission in user_permissions

def get_user_preference(key: str, default: Any = None) -> Any:
    """
    Get a user preference from the current user's data.
    
    Args:
        key: The preference key
        default: Default value if the preference is not set
        
    Returns:
        The preference value or the default
    """
    user_data = get_current_user()
    if not user_data:
        return default
        
    preferences = user_data.get('preferences', {})
    return preferences.get(key, default)
