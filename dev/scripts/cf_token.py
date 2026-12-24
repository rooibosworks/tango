"""Pretend Cloudflare Access sign-in, for tests. Cloudflare adds a signed token
(Cf-Access-Jwt-Assertion) to each request; these helpers make such tokens with a
test key and teach accounts.py to trust that key instead of Cloudflare's.

Use: set the two environment values below before importing the app, then call
trust_test_key(accounts) and send cf_header(email) with each request."""
import time

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

TEAM = "testteam.cloudflareaccess.com"
AUD = "test-audience-tag"
ENV = {"CF_ACCESS_TEAM_DOMAIN": TEAM, "CF_ACCESS_AUD": AUD}

# A test key pair: the private half signs tokens, the public half checks them.
_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)


# Stands in for PyJWKClient: always hands back the test public key.
class _TestKeys:
    def get_signing_key_from_jwt(self, token):
        return type("Key", (), {"key": _private_key.public_key()})()


def trust_test_key(accounts):
    """Make accounts.py check tokens with the test key (no internet needed)."""
    accounts._cloudflare_keys = _TestKeys()


def token(email, aud=AUD, issuer="https://" + TEAM, minutes=60, key=None):
    """A sign-in token like Cloudflare's, for this email."""
    now = int(time.time())
    claims = {"email": email, "aud": [aud], "iss": issuer, "iat": now, "exp": now + minutes * 60}
    return jwt.encode(claims, key or _private_key, algorithm="RS256")


def cf_header(email, **options):
    """The header Cloudflare adds to each request of a signed-in person."""
    return {"Cf-Access-Jwt-Assertion": token(email, **options)}


def other_key():
    """A key that isn't the trusted one (a forged token)."""
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)
