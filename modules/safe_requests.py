"""
Safe HTTP requests wrapper.
Automatically retries with verify=False on SSL errors (for networks with
firewalls/proxies that do HTTPS interception).
"""
import requests
import urllib3

# Suppress InsecureRequestWarning when verify=False is used
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def safe_get(url, **kwargs):
    """requests.get with automatic SSL fallback."""
    try:
        return requests.get(url, **kwargs)
    except requests.exceptions.SSLError:
        kwargs['verify'] = False
        return requests.get(url, **kwargs)


def safe_post(url, **kwargs):
    """requests.post with automatic SSL fallback."""
    try:
        return requests.post(url, **kwargs)
    except requests.exceptions.SSLError:
        kwargs['verify'] = False
        return requests.post(url, **kwargs)
