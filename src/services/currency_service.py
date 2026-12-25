import asyncio
import json
import logging
import os
import time
from decimal import Decimal, InvalidOperation

import aiohttp

from ..i18n import UserError


LOG = logging.getLogger(__name__)
URLS = (
    "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json",
    "https://latest.currency-api.pages.dev/v1/currencies/usd.json",
)
TTL = 6 * 60 * 60


class RatesUnavailable(UserError):
    pass


class CurrencyService:
    def __init__(self, session, path, codes):
        self.session = session
        self.path = path
        self.codes = {code.lower() for code in codes}
        self.lock = asyncio.Lock()
        self.timestamp = 0
        self.retry_at = 0
        self.rates = None
        try:
            cache = json.loads(path.read_text(encoding="utf-8"))
            self.rates = self.validate(cache["rates"])
            if self.codes <= self.rates.keys() or set(cache.get("codes", [])) == self.codes:
                self.timestamp = float(cache["timestamp"])
        except (OSError, ValueError, KeyError, TypeError, InvalidOperation):
            pass

    def validate(self, rates):
        result = {code: Decimal(str(rates[code])) for code in self.codes if code in rates}
        if not (result.keys() - {"usd"}) or not all(value.is_finite() and value > 0 for value in result.values()):
            raise ValueError("Tasas inválidas.")
        result["usd"] = Decimal(1)
        return result

    async def get_rates(self):
        async with self.lock:
            now = time.time()
            if self.rates and (
                now < self.retry_at or now - self.timestamp < TTL
            ):
                return self.rates
            for url in URLS:
                try:
                    async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=7)) as response:
                        response.raise_for_status()
                        payload = await response.json(content_type=None)
                    rates = self.validate(payload["usd"])
                except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError, InvalidOperation):
                    LOG.warning("No se pudieron obtener tasas de %s", url)
                    continue
                self.rates, self.timestamp = rates, time.time()
                try:
                    await asyncio.to_thread(self.save_cache, rates, self.timestamp)
                except OSError:
                    LOG.warning("No se pudo guardar la caché de tasas.", exc_info=True)
                return rates
            if self.rates:
                self.retry_at = time.time() + 60
                return self.rates
            raise RatesUnavailable("rates_unavailable")

    def save_cache(self, rates, timestamp):
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps({
                "timestamp": timestamp,
                "codes": sorted(self.codes),
                "rates": {code: str(rate) for code, rate in rates.items()},
            }),
            encoding="utf-8",
        )
        os.replace(temporary, self.path)

    @staticmethod
    def convert(value, source, target, rates):
        return value * rates[target.lower()] / rates[source.lower()]
