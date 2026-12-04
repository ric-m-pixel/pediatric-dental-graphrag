"""Load research evidence from private Streamlit Secrets, never from a public URL."""
import base64
import gzip
import hashlib
import hmac
import io

MAX_BYTES = 20_000_000

def password_matches(candidate, expected):
    return isinstance(expected, str) and len(expected) >= 16 and hmac.compare_digest(
        str(candidate).encode('utf-8'), expected.encode('utf-8'))

def auth_stamp(password):
    return hashlib.sha256(('evidence-session:' + password).encode()).hexdigest()

def load_private_corpus(settings):
    try:
        encoded = settings['gzip_base64']
        if not isinstance(encoded, str) or len(encoded) > MAX_BYTES:
            raise ValueError()
        compressed = base64.b64decode(encoded, validate=True)
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as source:
            raw = source.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES or not hmac.compare_digest(
            hashlib.sha256(raw).hexdigest(), settings['sha256']):
            raise ValueError()
        return raw
    except Exception:
        raise ValueError('Private knowledge base could not be loaded. Check that the complete settings file was pasted into Streamlit Secrets.') from None
