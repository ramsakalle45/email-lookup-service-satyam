import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from typing import Optional
from ..extractor import extract_emails
from ...config import settings
import re
from ..extractor import extract_emails
from ...config import settings


HEADERS = {"User-Agent": "email-lookup-service/1.0"}

MAILTO_RE = re.compile(r'href=[\'"]mailto:([^\'"#?]+)', re.I)
BLOCKED_DOMAINS = {"hf.co", "huggingface.co"}

class HuggingFaceProvider:
    name = "huggingface"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=0.2, max=2),
           retry=retry_if_exception_type((httpx.HTTPError,)))
    async def lookup(self, *, username: str, **kwargs) -> Optional[str]:
        url = f"{settings.HUGGINGFACE_BASE.rstrip('/')}/{username}"
        headers = dict(HEADERS)
        if settings.HUGGINGFACE_TOKEN:
            headers["Authorization"] = f"Bearer {settings.HUGGINGFACE_TOKEN}"

        async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
            r = await client.get(url, headers=headers)
            r.raise_for_status()

            # 1) Prefer mailto: links
            mailtos = []
            for m in MAILTO_RE.findall(r.text):
                mailtos.extend(extract_emails(m))
            mailtos = [e for e in mailtos if e.split("@")[-1].lower() not in BLOCKED_DOMAINS]
            if mailtos:
                return mailtos[0]

            # 2) Fallback: full-page scan but exclude HF corporate domains
            emails = [e for e in extract_emails(r.text) if e.split("@")[-1].lower() not in BLOCKED_DOMAINS]
            return emails[0] if emails else None