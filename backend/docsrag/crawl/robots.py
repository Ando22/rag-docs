from __future__ import annotations

from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx


class RobotsPolicy:
    def __init__(self, user_agent: str = "docsrag-bot") -> None:
        self.user_agent = user_agent
        self._parsers: dict[str, RobotFileParser] = {}

    def allowed(self, url: str, client: httpx.Client) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        parser = self._parsers.get(origin)
        if parser is None:
            parser = RobotFileParser()
            robots_url = urljoin(origin, "/robots.txt")
            try:
                response = client.get(robots_url, follow_redirects=True)
                if response.status_code >= 400:
                    return True
                parser.parse(response.text.splitlines())
            except httpx.HTTPError:
                return True
            self._parsers[origin] = parser
        return parser.can_fetch(self.user_agent, url)

