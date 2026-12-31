"""Browser fingerprint generation utilities."""

import random

CHROME_VERSIONS = [120, 123, 124, 131, 136, 142]

IMPERSONATE_MAP = {
    120: "chrome120",
    123: "chrome123",
    124: "chrome124",
    131: "chrome131",
    136: "chrome136",
    142: "chrome142",
}

SCREEN_RESOLUTIONS = [
    "1920x1080",
    "1366x768",
    "1536x864",
    "1440x900",
    "1280x720",
    "1600x900",
    "2560x1440",
    "1920x1200",
]

PLATFORMS = {
    "Windows": {
        "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{v}.0.0.0 Safari/537.36",
        "nav": "Win32",
        "sec": '"Windows"',
    },
    "Linux": {
        "ua": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{v}.0.0.0 Safari/537.36",
        "nav": "Linux x86_64",
        "sec": '"Linux"',
    },
    "macOS": {
        "ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{v}.0.0.0 Safari/537.36",
        "nav": "MacIntel",
        "sec": '"macOS"',
    },
}

LANGUAGES = [
    "en-US,en;q=0.9",
    "en-GB,en;q=0.8",
    "en-US,en;q=0.9,es;q=0.7",
]


def random_fingerprint() -> dict:
    """Generate a realistic random browser fingerprint."""
    plat_name = random.choices(["Windows", "macOS", "Linux"], weights=[72, 20, 8])[0]
    plat = PLATFORMS[plat_name]
    version = random.choices(CHROME_VERSIONS, weights=[3, 6, 10, 18, 24, 39])[0]
    resolution = random.choices(SCREEN_RESOLUTIONS, weights=[35, 20, 15, 10, 8, 6, 4, 2])[0]

    brand_orders = [
        f'"Chromium";v="{version}", "Not:A-Brand";v="24", "Google Chrome";v="{version}"',
        f'"Google Chrome";v="{version}", "Chromium";v="{version}", "Not:A-Brand";v="24"',
    ]

    return {
        "user_agent": plat["ua"].format(v=version),
        "platform": plat_name,
        "navigator_platform": plat["nav"],
        "sec_ch_ua": random.choice(brand_orders),
        "sec_ch_ua_platform": plat["sec"],
        "language": random.choice(LANGUAGES),
        "resolution": resolution,
        "chrome_version": version,
    }
