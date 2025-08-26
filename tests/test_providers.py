import pytest
import respx
import httpx

from app.services.providers.huggingface import HuggingFaceProvider
from app.services.providers.github import GitHubProvider
from app.services.providers.blog import BlogProvider
from app.config import settings

@pytest.mark.asyncio
async def test_huggingface_provider_extracts_email():
    provider = HuggingFaceProvider()
    url = f"{settings.HUGGINGFACE_BASE.rstrip('/')}/alice"
    with respx.mock(assert_all_called=True) as mock:
        mock.get(url).respond(200, text="<a href='mailto:alice@example.com'>Email</a>")
        email = await provider.lookup(username="alice")
        assert email == "alice@example.com"

@pytest.mark.asyncio
async def test_github_provider_uses_api_email_first():
    provider = GitHubProvider()
    api = f"{settings.GITHUB_API_BASE.rstrip('/')}/users/bob"
    with respx.mock(assert_all_called=True) as mock:
        mock.get(api).respond(200, json={"login": "bob", "email": "bob@example.net"})
        email = await provider.lookup(username="bob")
        assert email == "bob@example.net"

@pytest.mark.asyncio
async def test_github_provider_falls_back_to_blog_when_api_email_null():
    provider = GitHubProvider()
    api = f"{settings.GITHUB_API_BASE.rstrip('/')}/users/cara"
    blog = "https://blog.cara.dev"
    with respx.mock(assert_all_called=True) as mock:
        mock.get(api).respond(200, json={"login": "cara", "email": None, "blog": blog})
        mock.get(blog).respond(200, text="Contact: cara@dev.example")
        email = await provider.lookup(username="cara")
        assert email == "cara@dev.example"

@pytest.mark.asyncio
async def test_github_provider_uses_profile_html_when_no_api_email_or_blog():
    provider = GitHubProvider()
    api = f"{settings.GITHUB_API_BASE.rstrip('/')}/users/dan"
    profile = "https://github.com/dan"
    with respx.mock(assert_all_called=True) as mock:
        mock.get(api).respond(200, json={"login": "dan", "email": None, "blog": ""})
        mock.get(profile).respond(200, text="Reach me at dan@example.org")
        email = await provider.lookup(username="dan")
        assert email == "dan@example.org"

@pytest.mark.asyncio
async def test_blog_provider_tries_common_feeds_when_root_missing():
    provider = BlogProvider()
    root = "https://site.example"
    with respx.mock(assert_all_called=True) as mock:
        mock.get(root).respond(404, text="nope")
        mock.get(root + "/feed").respond(200, text="Email: feed@example.io")
        email = await provider.lookup(blog_url=root)
        assert email == "feed@example.io"
