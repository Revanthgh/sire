#!/usr/bin/env python3
"""
Mock Duckling HTTP Server
Replaces `stack run duckling-example-exe -- -p 8000` when Haskell/Stack is unavailable.
Parses temporal expressions, numbers, and other entities from text using regex patterns.
"""

import json
import re
import sys
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime, timedelta
from urllib.parse import parse_qs

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("duckling")

RELATIVE_TIME_PATTERNS = [
    (r"\b(\d+)\s+minutes?\s+ago\b", "minute", -1),
    (r"\b(\d+)\s+hours?\s+ago\b", "hour", -1),
    (r"\b(\d+)\s+days?\s+ago\b", "day", -1),
    (r"\b(\d+)\s+weeks?\s+ago\b", "week", -1),
    (r"\b(\d+)\s+months?\s+ago\b", "month", -1),
    (r"\bin\s+(\d+)\s+minutes?\b", "minute", 1),
    (r"\bin\s+(\d+)\s+hours?\b", "hour", 1),
    (r"\bin\s+(\d+)\s+days?\b", "day", 1),
    (r"\bin\s+(\d+)\s+weeks?\b", "week", 1),
    (r"\bin\s+(\d+)\s+months?\b", "month", 1),
]

NAMED_TIME_PATTERNS = [
    (r"\btoday\b", 0),
    (r"\btomorrow\b", 1),
    (r"\byesterday\b", -1),
    (r"\bnow\b", 0),
    (r"\bthis morning\b", 0),
    (r"\bthis afternoon\b", 0),
    (r"\bthis evening\b", 0),
    (r"\btonight\b", 0),
    (r"\bnext week\b", 7),
    (r"\blast week\b", -7),
    (r"\bnext month\b", 30),
    (r"\blast month\b", -30),
]

TIME_PATTERN = re.compile(
    r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(am|pm|AM|PM)?\b"
)

DATE_PATTERNS = [
    re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b"),
    re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b"),
    re.compile(
        r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(\d{4})?\b",
        re.IGNORECASE,
    ),
]

MONTH_NAMES = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}

DURATION_PATTERN = re.compile(
    r"\b(\d+)\s*(seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b",
    re.IGNORECASE,
)

NUMBER_PATTERN = re.compile(r"\b(\d+(?:\.\d+)?)\b")

ORDINAL_PATTERN = re.compile(r"\b(\d+)(?:st|nd|rd|th)\b", re.IGNORECASE)

NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000,
    "million": 1000000,
}

TEMP_PATTERN = re.compile(r"\b(-?\d+(?:\.\d+)?)\s*°?\s*(F|C|fahrenheit|celsius)\b", re.IGNORECASE)

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")

URL_PATTERN = re.compile(r"\bhttps?://[^\s<>\"]+\b")

PHONE_PATTERN = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")

MONEY_PATTERN = re.compile(r"\$\s*(\d+(?:,\d{3})*(?:\.\d{2})?)\b")


def parse_time_entities(text, ref_time=None):
    now = ref_time or datetime.now()
    results = []

    for pattern, unit, direction in RELATIVE_TIME_PATTERNS:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            amount = int(m.group(1)) * direction
            if unit == "minute":
                target = now + timedelta(minutes=amount)
            elif unit == "hour":
                target = now + timedelta(hours=amount)
            elif unit == "day":
                target = now + timedelta(days=amount)
            elif unit == "week":
                target = now + timedelta(weeks=amount)
            elif unit == "month":
                target = now + timedelta(days=amount * 30)
            else:
                target = now
            results.append({
                "body": m.group(0),
                "start": m.start(),
                "end": m.end(),
                "dim": "time",
                "latent": False,
                "value": {
                    "type": "value",
                    "value": target.strftime("%Y-%m-%dT%H:%M:%S.000+00:00"),
                    "grain": unit,
                },
            })

    for pattern, day_offset in NAMED_TIME_PATTERNS:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            target = now + timedelta(days=day_offset)
            results.append({
                "body": m.group(0),
                "start": m.start(),
                "end": m.end(),
                "dim": "time",
                "latent": False,
                "value": {
                    "type": "value",
                    "value": target.strftime("%Y-%m-%dT%H:%M:%S.000+00:00"),
                    "grain": "day",
                },
            })

    for m in TIME_PATTERN.finditer(text):
        h, mi = int(m.group(1)), int(m.group(2))
        s = int(m.group(3)) if m.group(3) else 0
        ampm = m.group(4)
        if ampm and ampm.lower() == "pm" and h < 12:
            h += 12
        elif ampm and ampm.lower() == "am" and h == 12:
            h = 0
        target = now.replace(hour=h, minute=mi, second=s)
        results.append({
            "body": m.group(0),
            "start": m.start(),
            "end": m.end(),
            "dim": "time",
            "latent": False,
            "value": {
                "type": "value",
                "value": target.strftime("%Y-%m-%dT%H:%M:%S.000+00:00"),
                "grain": "minute" if s == 0 else "second",
            },
        })

    for dp in DATE_PATTERNS:
        for m in dp.finditer(text):
            try:
                groups = m.groups()
                if groups[0].isdigit() and len(groups[0]) == 4:
                    y, mo, d = int(groups[0]), int(groups[1]), int(groups[2])
                elif groups[0].isdigit() and len(groups) >= 3 and len(groups[2]) == 4:
                    mo, d, y = int(groups[0]), int(groups[1]), int(groups[2])
                else:
                    mo = MONTH_NAMES.get(groups[0].lower(), 1)
                    d = int(groups[1])
                    y = int(groups[2]) if groups[2] else now.year
                target = datetime(y, mo, d)
                results.append({
                    "body": m.group(0),
                    "start": m.start(),
                    "end": m.end(),
                    "dim": "time",
                    "latent": False,
                    "value": {
                        "type": "value",
                        "value": target.strftime("%Y-%m-%dT%H:%M:%S.000+00:00"),
                        "grain": "day",
                    },
                })
            except (ValueError, IndexError):
                pass

    return results


def parse_duration_entities(text):
    results = []
    for m in DURATION_PATTERN.finditer(text):
        amount = int(m.group(1))
        unit = m.group(2).lower().rstrip("s")
        seconds_map = {
            "second": 1, "minute": 60, "hour": 3600,
            "day": 86400, "week": 604800, "month": 2592000, "year": 31536000,
        }
        results.append({
            "body": m.group(0),
            "start": m.start(),
            "end": m.end(),
            "dim": "duration",
            "latent": False,
            "value": {
                "type": "value",
                "value": amount,
                "unit": unit,
                "normalized": {"value": amount * seconds_map.get(unit, 1), "unit": "second"},
            },
        })
    return results


def parse_number_entities(text):
    results = []
    for m in NUMBER_PATTERN.finditer(text):
        val = float(m.group(1)) if "." in m.group(1) else int(m.group(1))
        results.append({
            "body": m.group(0),
            "start": m.start(),
            "end": m.end(),
            "dim": "number",
            "latent": False,
            "value": {"type": "value", "value": val},
        })
    for m in ORDINAL_PATTERN.finditer(text):
        results.append({
            "body": m.group(0),
            "start": m.start(),
            "end": m.end(),
            "dim": "ordinal",
            "latent": False,
            "value": {"type": "value", "value": int(m.group(1))},
        })
    for word, val in NUMBER_WORDS.items():
        for m in re.finditer(r"\b" + word + r"\b", text, re.IGNORECASE):
            results.append({
                "body": m.group(0),
                "start": m.start(),
                "end": m.end(),
                "dim": "number",
                "latent": False,
                "value": {"type": "value", "value": val},
            })
    return results


def parse_temperature_entities(text):
    results = []
    for m in TEMP_PATTERN.finditer(text):
        val = float(m.group(1))
        unit = "fahrenheit" if m.group(2).upper().startswith("F") else "celsius"
        results.append({
            "body": m.group(0),
            "start": m.start(),
            "end": m.end(),
            "dim": "temperature",
            "latent": False,
            "value": {"type": "value", "value": val, "unit": unit},
        })
    return results


def parse_contact_entities(text):
    results = []
    for m in EMAIL_PATTERN.finditer(text):
        results.append({
            "body": m.group(0), "start": m.start(), "end": m.end(),
            "dim": "email", "latent": False,
            "value": {"type": "value", "value": m.group(0)},
        })
    for m in URL_PATTERN.finditer(text):
        results.append({
            "body": m.group(0), "start": m.start(), "end": m.end(),
            "dim": "url", "latent": False,
            "value": {"type": "value", "value": m.group(0)},
        })
    for m in PHONE_PATTERN.finditer(text):
        results.append({
            "body": m.group(0), "start": m.start(), "end": m.end(),
            "dim": "phone-number", "latent": False,
            "value": {"type": "value", "value": m.group(0)},
        })
    return results


def parse_money_entities(text):
    results = []
    for m in MONEY_PATTERN.finditer(text):
        val = float(m.group(1).replace(",", ""))
        results.append({
            "body": m.group(0), "start": m.start(), "end": m.end(),
            "dim": "amount-of-money", "latent": False,
            "value": {"type": "value", "value": val, "unit": "USD"},
        })
    return results


def parse_all(text, dims=None, ref_time=None):
    all_entities = []
    dim_set = set(dims) if dims else None

    if not dim_set or dim_set & {"time"}:
        all_entities.extend(parse_time_entities(text, ref_time))
    if not dim_set or dim_set & {"duration"}:
        all_entities.extend(parse_duration_entities(text))
    if not dim_set or dim_set & {"number", "ordinal"}:
        all_entities.extend(parse_number_entities(text))
    if not dim_set or dim_set & {"temperature"}:
        all_entities.extend(parse_temperature_entities(text))
    if not dim_set or dim_set & {"email", "url", "phone-number"}:
        all_entities.extend(parse_contact_entities(text))
    if not dim_set or dim_set & {"amount-of-money"}:
        all_entities.extend(parse_money_entities(text))

    all_entities.sort(key=lambda e: e["start"])
    return all_entities


class DucklingHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/health", "/health/"):
            self._json(200, {"status": "healthy", "service": "duckling-mock"})
        elif self.path == "/":
            self._json(200, {"service": "duckling-mock", "status": "running", "endpoints": ["/parse", "/health"]})
        else:
            self._json(404, {"error": "Not Found"})

    def do_POST(self):
        if self.path != "/parse":
            self._json(404, {"error": "Not Found"})
            return

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode() if content_length else ""
        params = parse_qs(body)

        text = params.get("text", [""])[0]
        locale = params.get("locale", ["en_US"])[0]
        dims_raw = params.get("dims", [None])[0]
        ref_time = params.get("reftime", [None])[0]

        dims = None
        if dims_raw:
            try:
                dims = json.loads(dims_raw)
            except json.JSONDecodeError:
                dims = [d.strip().strip('"') for d in dims_raw.split(",")]

        rt = None
        if ref_time:
            try:
                rt = datetime.fromisoformat(ref_time.replace("Z", "+00:00"))
            except (ValueError, TypeError):
                pass

        results = parse_all(text, dims, rt)
        self._json(200, results)

    def _json(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def log_message(self, fmt, *args):
        logger.info("HTTP %s", fmt % args)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Mock Duckling Server")
    parser.add_argument("-p", "--port", type=int, default=8000)
    args = parser.parse_args()

    server = HTTPServer(("0.0.0.0", args.port), DucklingHandler)
    logger.info("Mock Duckling server running on http://0.0.0.0:%d", args.port)
    logger.info("Endpoints: POST /parse, GET /health")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
        logger.info("Server stopped.")


if __name__ == "__main__":
    main()
