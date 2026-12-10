"""Bounded, verified HTTPS retrieval; redirects stay inside the source allowlist."""
import time
import httpx

MAX_RESPONSE_BYTES = 10_000_000
RETRYABLE_STATUSES = {429, 500, 502, 503, 504}


def fetch(
    url: str,
    allowed_urls: set[str],
    client: httpx.Client,
    interval: float = 1.0,
) -> httpx.Response:
    current = url
    for _ in range(6):
        if current not in allowed_urls:
            raise ValueError('Redirect destination is not in the selected source allowlist')
        response = None
        for attempt in range(3):
            time.sleep(interval)
            with client.stream('GET', current) as stream:
                if int(stream.headers.get('content-length', 0)) > MAX_RESPONSE_BYTES:
                    raise ValueError('Response exceeds 10 MB limit')
                parts, size = [], 0
                for part in stream.iter_bytes():
                    size += len(part)
                    if size > MAX_RESPONSE_BYTES:
                        raise ValueError('Response exceeds 10 MB limit')
                    parts.append(part)
                # iter_bytes has already decoded compressed HTTP content. Do not
                # ask Response to decompress those bytes a second time.
                headers = dict(stream.headers)
                headers.pop('content-encoding', None)
                headers.pop('content-length', None)
                response = httpx.Response(stream.status_code, headers=headers,
                                          content=b''.join(parts), request=stream.request)
            if response.status_code not in RETRYABLE_STATUSES or attempt == 2:
                break
            time.sleep(2 ** attempt)
        if response.is_redirect:
            current = str(response.url.join(response.headers['location']))
            continue
        response.raise_for_status()
        if 'text/html' not in response.headers.get('content-type', '').lower():
            raise ValueError('Unsupported content type: HTML pipeline only')
        return response
    raise ValueError('Too many redirects')
