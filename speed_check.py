"""Measure download speed with ten consecutive HTTP GET requests."""

import argparse
import sys
from http.client import HTTPException
from time import perf_counter
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


REQUEST_COUNT = 10
CHUNK_SIZE = 64 * 1024
TIMEOUT_SECONDS = 30


def download(url):
    """Read the entire response and return the number of body bytes."""
    request = Request(url, headers={"Accept-Encoding": "identity"})
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        size = 0
        while chunk := response.read(CHUNK_SIZE):
            size += len(chunk)

        # A connection can close cleanly before the advertised body is complete.
        length = response.headers.get("Content-Length")
        if (length is not None and "Transfer-Encoding" not in response.headers
                and response.status not in (204, 304) and size != int(length)):
            raise OSError(f"ожидалось {length} байт, получено {size}")
    return size


def main():
    parser = argparse.ArgumentParser(description="Измерить скорость скачивания по HTTP(S).")
    parser.add_argument("url", help="полный URL файла с http:// или https://")
    args = parser.parse_args()
    try:
        address = urlsplit(args.url)
        if address.scheme not in ("http", "https") or not address.hostname:
            parser.error("укажите полный HTTP(S) URL")
    except ValueError as error:
        parser.error(str(error))

    total_bytes = 0
    total_seconds = 0.0
    for number in range(1, REQUEST_COUNT + 1):
        started = perf_counter()
        try:
            size = download(args.url)
        except (URLError, OSError, HTTPException, ValueError) as error:
            print(f"Запрос {number}/{REQUEST_COUNT}: {error}", file=sys.stderr)
            return 1
        total_seconds += perf_counter() - started
        total_bytes += size

    print(f"Завершено запросов: {REQUEST_COUNT}")
    print(f"Среднее время запроса: {total_seconds * 1000 / REQUEST_COUNT:.3f} мс")
    print(f"Всего скачано: {total_bytes} байт")
    print(f"Скорость скачивания: {total_bytes * 8 / total_seconds / 1_000_000:.3f} Мбит/с")
    return 0


if __name__ == "__main__":
    sys.exit(main())
