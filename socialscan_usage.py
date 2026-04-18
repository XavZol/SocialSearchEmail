import argparse
import asyncio
import hashlib
import json
import re

import aiohttp
import requests
from aiohttp import ClientError

from socialscan.platforms import Platforms
from socialscan.util import sync_execute_queries

PLATFORM_CATEGORIES = {
    "GitHub": ["code_hosting", "developer", "profile"],
    "GitLab": ["code_hosting", "developer", "profile"],
    "Instagram": ["social", "photo_sharing", "media", "profile"],
    "Pinterest": ["social", "visual_discovery", "media"],
    "Reddit": ["social", "forum", "community"],
    "Twitter": ["social", "microblogging", "news"],
    "Tumblr": ["social", "blogging", "media"],
    "Firefox": ["browser", "service", "security"],
}

CUSTOM_WEB_SITES = {
    "TikTok": {
        "url": "https://www.tiktok.com/@{username}",
        "category": "social",
    },
    "LinkedIn": {
        "url": "https://www.linkedin.com/in/{username}",
        "category": "professional",
    },
    "Facebook": {
        "url": "https://www.facebook.com/{username}",
        "category": "social",
    },
    "YouTube": {
        "url": "https://www.youtube.com/{username}",
        "category": "video",
    },
    "Medium": {
        "url": "https://medium.com/@{username}",
        "category": "publishing",
    },
    "SoundCloud": {
        "url": "https://soundcloud.com/{username}",
        "category": "audio",
    },
    "OnlyFans": {
        "url": "https://onlyfans.com/{username}",
        "category": "adult",
    },
    "Pornhub": {
        "url": "https://www.pornhub.com/users/{username}",
        "category": "adult",
    },
    "XVideos": {
        "url": "https://www.xvideos.com/profiles/{username}",
        "category": "adult",
    },
    "XHamster": {
        "url": "https://xhamster.com/users/{username}",
        "category": "adult",
    },
    "RedTube": {
        "url": "https://www.redtube.com/profile/{username}",
        "category": "adult",
    },
    "Chaturbate": {
        "url": "https://chaturbate.com/{username}",
        "category": "adult",
    },
    "TikTokMusic": {
        "url": "https://music.tiktok.com/@{username}",
        "category": "music",
    },
    "Twitch": {
        "url": "https://www.twitch.tv/{username}",
        "category": "video",
    },
    "Tinder": {
        "url": "https://tinder.com/@{username}",
        "category": "dating",
    },
    "Grindr": {
        "url": "https://www.grindr.com/{username}",
        "category": "dating",
    },
    "Bumble": {
        "url": "https://bumble.com/{username}",
        "category": "dating",
    },
    "Hinge": {
        "url": "https://hinge.co/{username}",
        "category": "dating",
    },
    "Snapchat": {
        "url": "https://www.snapchat.com/add/{username}",
        "category": "social",
    },
    "Pinterest": {
        "url": "https://www.pinterest.com/{username}",
        "category": "social",
    },
    "Reddit": {
        "url": "https://www.reddit.com/user/{username}",
        "category": "forum",
    },
    "GitHub": {
        "url": "https://github.com/{username}",
        "category": "developer",
    },
    "GitLab": {
        "url": "https://gitlab.com/{username}",
        "category": "developer",
    },
    "StackOverflow": {
        "url": "https://stackoverflow.com/users/{username}",
        "category": "developer",
    },
    "Steam": {
        "url": "https://steamcommunity.com/id/{username}",
        "category": "gaming",
    },
    "EpicGames": {
        "url": "https://www.epicgames.com/id/{username}",
        "category": "gaming",
    },
    "Roblox": {
        "url": "https://www.roblox.com/users/{username}/profile", 
        "category": "gaming",
    },
    "Xbox": {
        "url": "https://account.xbox.com/en-us/profile?gamertag={username}",
        "category": "gaming",
    },
    "PlayStation": {
        "url": "https://my.playstation.com/{username}",
        "category": "gaming",
    },
    "Spotify": {
        "url": "https://open.spotify.com/user/{username}",
        "category": "music",
    },
    "Deezer": {
        "url": "https://www.deezer.com/{username}",
        "category": "music",
    },
    "Tidal": {
        "url": "https://tidal.com/browse/user/{username}",
        "category": "music",
    },
    "Netflix": {
        "url": "https://www.netflix.com/{username}",
        "category": "streaming",
    },
    "Hulu": {
        "url": "https://www.hulu.com/profile/{username}",
        "category": "streaming",
    },
    "DisneyPlus": {
        "url": "https://www.disneyplus.com/profile/{username}",
        "category": "streaming",
    },
    "Amazon": {
        "url": "https://www.amazon.com/{username}",
        "category": "shopping",
    },
    "eBay": {
        "url": "https://www.ebay.com/usr/{username}",
        "category": "shopping",
    },
    "Etsy": {
        "url": "https://www.etsy.com/shop/{username}",
        "category": "shopping",
    },
    "Airbnb": {
        "url": "https://www.airbnb.com/users/show/{username}",
        "category": "travel",
    },
    "Uber": {
        "url": "https://www.uber.com/global/en/people/{username}",
        "category": "transport",
    },
    "Lyft": {
        "url": "https://www.lyft.com/users/{username}",
        "category": "transport",
    },
    "DoorDash": {
        "url": "https://www.doordash.com/{username}",
        "category": "food",
    },
    "Deliveroo": {
        "url": "https://deliveroo.co.uk/profile/{username}",
        "category": "food",
    },
    "Slack": {
        "url": "https://{username}.slack.com", 
        "category": "productivity",
    },
    "Telegram": {
        "url": "https://t.me/{username}",
        "category": "messaging",
    },
    "DiscordUser": {
        "url": "https://discord.com/users/{username}",
        "category": "messaging",
    },
    "Zoom": {
        "url": "https://zoom.us/{username}",
        "category": "productivity",
    },
    "PayPal": {
        "url": "https://www.paypal.me/{username}",
        "category": "finance",
    },
    "Venmo": {
        "url": "https://venmo.com/{username}",
        "category": "finance",
    },
    "CashApp": {
        "url": "https://cash.app/{username}",
        "category": "finance",
    },
    "Chase": {
        "url": "https://www.chase.com/{username}",
        "category": "bank",
    },
    "BankOfAmerica": {
        "url": "https://www.bankofamerica.com/{username}",
        "category": "bank",
    },
    "WellsFargo": {
        "url": "https://www.wellsfargo.com/{username}",
        "category": "bank",
    },
    "Citi": {
        "url": "https://www.citi.com/{username}",
        "category": "bank",
    },
    "HSBC": {
        "url": "https://www.hsbc.com/{username}",
        "category": "bank",
    },
    "Santander": {
        "url": "https://www.santander.com/{username}",
        "category": "bank",
    },
    "BBVA": {
        "url": "https://www.bbva.com/{username}",
        "category": "bank",
    },
    "Barclays": {
        "url": "https://www.barclays.co.uk/{username}",
        "category": "bank",
    },
    "CapitalOne": {
        "url": "https://www.capitalone.com/{username}",
        "category": "bank",
    },
    "SantanderUK": {
        "url": "https://www.santander.co.uk/{username}",
        "category": "bank",
    },
    "RBC": {
        "url": "https://www.rbc.com/{username}",
        "category": "bank",
    },
    "TD": {
        "url": "https://www.td.com/{username}",
        "category": "bank",
    },
    "Scotiabank": {
        "url": "https://www.scotiabank.com/{username}",
        "category": "bank",
    },
    "N26": {
        "url": "https://n26.com/{username}",
        "category": "bank",
    },
    "Revolut": {
        "url": "https://www.revolut.com/{username}",
        "category": "bank",
    },
    "Monzo": {
        "url": "https://monzo.com/{username}",
        "category": "bank",
    },
    "CaixaBank": {
        "url": "https://www.caixabank.com/{username}",
        "category": "bank",
    },
    "DeutscheBank": {
        "url": "https://www.db.com/{username}",
        "category": "bank",
    },
    "Sabadell": {
        "url": "https://www.bancsabadell.com/{username}",
        "category": "bank",
    },
    "ING": {
        "url": "https://www.ing.com/{username}",
        "category": "bank",
    },
    "Ally": {
        "url": "https://www.ally.com/{username}",
        "category": "bank",
    },
    "HSBCUS": {
        "url": "https://www.us.hsbc.com/{username}",
        "category": "bank",
    },
    "Discover": {
        "url": "https://www.discover.com/{username}",
        "category": "bank",
    },
    "CapitalOneBusiness": {
        "url": "https://business.capitalone.com/{username}",
        "category": "bank",
    },
}

HIBP_API_URL = "https://haveibeenpwned.com/api/v3"
PWNED_PASSWORDS_URL = "https://api.pwnedpasswords.com/range"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


def scan_social_profiles(queries, platform_names=None, include_websites=True):
    """Consulta usernames o emails en plataformas soportadas por socialscan y páginas web adicionales."""
    if platform_names:
        selected = []
        for name in platform_names:
            key = name.upper()
            if key in Platforms.__members__:
                selected.append(Platforms[key])
            else:
                raise ValueError(f"Plataforma inválida: {name}")
        platforms = selected
    else:
        platforms = list(Platforms)

    social_results = sync_execute_queries(queries, platforms=platforms)
    enriched_results = [result_to_dict(result) for result in social_results]

    if include_websites:
        username_queries = [q for q in queries if detect_query_type(q) == "username"]
        enriched_results.extend(sync_check_custom_websites(username_queries))

    return enriched_results


def result_to_dict(result):
    platform_name = str(result.platform)
    categories = PLATFORM_CATEGORIES.get(platform_name, ["unknown"])
    return {
        "query": result.query,
        "platform": platform_name,
        "platform_categories": categories,
        "platform_category": categories[0] if categories else "unknown",
        "available": result.available,
        "valid": result.valid,
        "success": result.success,
        "message": result.message,
        "link": result.link,
        "source": "socialscan",
    }


def hash_password(password):
    return hashlib.sha1(password.encode("utf-8")).hexdigest().upper()


def check_password_breach(password):
    sha1 = hash_password(password)
    prefix, suffix = sha1[:5], sha1[5:]
    headers = {"User-Agent": USER_AGENT}
    response = requests.get(f"{PWNED_PASSWORDS_URL}/{prefix}", headers=headers, timeout=10)
    if response.status_code != 200:
        return {
            "password": password,
            "pwned": None,
            "count": None,
            "error": f"HTTP {response.status_code}",
            "source": "pwnedpasswords",
        }
    for line in response.text.splitlines():
        hash_suffix, count = line.split(":")
        if hash_suffix == suffix:
            return {
                "password": password,
                "pwned": True,
                "count": int(count),
                "error": None,
                "source": "pwnedpasswords",
            }
    return {
        "password": password,
        "pwned": False,
        "count": 0,
        "error": None,
        "source": "pwnedpasswords",
    }


def check_email_breach(email, hibp_api_key=None):
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    if hibp_api_key:
        headers["hibp-api-key"] = hibp_api_key
    try:
        response = requests.get(
            f"{HIBP_API_URL}/breachedaccount/{email}",
            headers=headers,
            params={"truncateResponse": "false"},
            timeout=10,
        )
    except requests.RequestException as exc:
        return {
            "email": email,
            "breached": None,
            "breaches": None,
            "error": str(exc),
            "source": "hibp",
        }

    if response.status_code == 200:
        return {
            "email": email,
            "breached": True,
            "breaches": response.json(),
            "error": None,
            "source": "hibp",
        }
    if response.status_code == 404:
        return {
            "email": email,
            "breached": False,
            "breaches": [],
            "error": None,
            "source": "hibp",
        }
    if response.status_code == 401:
        return {
            "email": email,
            "breached": None,
            "breaches": None,
            "error": "Unauthorized: API key missing or invalid",
            "source": "hibp",
        }
    if response.status_code == 429:
        return {
            "email": email,
            "breached": None,
            "breaches": None,
            "error": "Rate limited by HIBP API",
            "source": "hibp",
        }

    return {
        "email": email,
        "breached": None,
        "breaches": None,
        "error": f"HTTP {response.status_code}",
        "source": "hibp",
    }


def scan_breaches(emails, passwords, hibp_api_key=None):
    breach_results = {
        "emails": [],
        "passwords": [],
    }
    if emails:
        if not hibp_api_key:
            for email in emails:
                breach_results["emails"].append(
                    {
                        "email": email,
                        "breached": None,
                        "breaches": None,
                        "error": "HIBP API key not provided",
                        "source": "hibp",
                    }
                )
        else:
            for email in emails:
                breach_results["emails"].append(check_email_breach(email, hibp_api_key))
    for password in passwords:
        breach_results["passwords"].append(check_password_breach(password))
    return breach_results


def detect_query_type(query):
    return "email" if "@" in query and "." in query else "username"


def extract_title(html_text):
    match = re.search(r"<title>(.*?)</title>", html_text, re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else None


async def fetch_page(session, url):
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"}
    async with session.get(url, headers=headers, allow_redirects=True, timeout=10) as response:
        text = await response.text()
        return response.status, str(response.url), text


async def check_custom_site(session, username, site_name, site_data):
    requested_url = site_data["url"].format(username=username)
    try:
        status, final_url, text = await fetch_page(session, requested_url)
    except asyncio.TimeoutError:
        return {
            "query": username,
            "platform": site_name,
            "site_category": site_data["category"],
            "requested_url": requested_url,
            "available": False,
            "valid": False,
            "success": False,
            "message": "Timeout al consultar la página",
            "link": requested_url,
            "status_code": None,
            "final_url": None,
            "page_title": None,
            "is_redirect": False,
            "availability_reason": "timeout",
            "source": "web-check",
        }
    except ClientError as exc:
        return {
            "query": username,
            "platform": site_name,
            "site_category": site_data["category"],
            "requested_url": requested_url,
            "available": False,
            "valid": False,
            "success": False,
            "message": f"Error HTTP: {exc}",
            "link": requested_url,
            "status_code": None,
            "final_url": None,
            "page_title": None,
            "is_redirect": False,
            "availability_reason": "http_error",
            "source": "web-check",
        }

    page_title = extract_title(text)
    is_redirect = final_url != requested_url
    if status == 404:
        availability_reason = "not_found"
        available = True
        valid = True
        success = True
        message = "Página no encontrada, nombre de usuario disponible"
        link = requested_url
    elif status in (200, 301, 302, 303, 307, 308):
        availability_reason = "found"
        available = False
        valid = True
        success = True
        message = "Página encontrada, posible nombre de usuario en uso"
        link = final_url
    else:
        availability_reason = "unexpected_status"
        available = False
        valid = False
        success = False
        message = f"Respuesta inesperada: {status}"
        link = requested_url

    site_categories = (
        site_data["category"]
        if isinstance(site_data["category"], list)
        else [site_data["category"]]
    )
    return {
        "query": username,
        "platform": site_name,
        "site_categories": site_categories,
        "site_category": site_categories[0] if site_categories else None,
        "requested_url": requested_url,
        "available": available,
        "valid": valid,
        "success": success,
        "message": message,
        "link": link,
        "status_code": status,
        "final_url": final_url,
        "page_title": page_title,
        "is_redirect": is_redirect,
        "availability_reason": availability_reason,
        "source": "web-check",
    }


async def gather_custom_web_checks(usernames):
    async with aiohttp.ClientSession() as session:
        tasks = []
        for username in usernames:
            for site_name, site_data in CUSTOM_WEB_SITES.items():
                tasks.append(check_custom_site(session, username, site_name, site_data))
        return await asyncio.gather(*tasks)


def sync_check_custom_websites(usernames):
    if not usernames:
        return []
    return asyncio.run(gather_custom_web_checks(usernames))


def summarize_results(platform_results):
    summary = {
        "total": len(platform_results),
        "available": 0,
        "unavailable": 0,
        "invalid": 0,
        "errors": 0,
        "success": 0,
        "failures": 0,
    }
    for result in platform_results:
        available = result["available"] if isinstance(result, dict) else result.available
        valid = result["valid"] if isinstance(result, dict) else result.valid
        success = result["success"] if isinstance(result, dict) else result.success

        if not success:
            summary["errors"] += 1
            summary["failures"] += 1
        else:
            summary["success"] += 1
            if not valid:
                summary["invalid"] += 1
            elif available:
                summary["available"] += 1
            else:
                summary["unavailable"] += 1
    return summary


def results_to_dict(results):
    grouped = {}
    for result in results:
        query = result["query"] if isinstance(result, dict) else result.query
        platform = result["platform"] if isinstance(result, dict) else str(result.platform)
        available = result["available"] if isinstance(result, dict) else result.available
        valid = result["valid"] if isinstance(result, dict) else result.valid
        success = result["success"] if isinstance(result, dict) else result.success
        message = result["message"] if isinstance(result, dict) else result.message
        link = result["link"] if isinstance(result, dict) else result.link
        source = result["source"] if isinstance(result, dict) else "socialscan"

        grouped.setdefault(query, []).append(
            {
                "platform": platform,
                "platform_categories": result.get("platform_categories") if isinstance(result, dict) else PLATFORM_CATEGORIES.get(platform, ["unknown"]),
                "platform_category": result.get("platform_category") if isinstance(result, dict) else PLATFORM_CATEGORIES.get(platform, ["unknown"])[0],
                "site_categories": result.get("site_categories") if isinstance(result, dict) else None,
                "site_category": result.get("site_category") if isinstance(result, dict) else None,
                "requested_url": result.get("requested_url") if isinstance(result, dict) else None,
                "available": available,
                "valid": valid,
                "success": success,
                "message": message,
                "link": link,
                "source": source,
                "status_code": result.get("status_code") if isinstance(result, dict) else None,
                "final_url": result.get("final_url") if isinstance(result, dict) else None,
                "page_title": result.get("page_title") if isinstance(result, dict) else None,
                "is_redirect": result.get("is_redirect") if isinstance(result, dict) else None,
                "availability_reason": result.get("availability_reason") if isinstance(result, dict) else None,
            }
        )

    total_summary = {
        "total": 0,
        "available": 0,
        "unavailable": 0,
        "invalid": 0,
        "errors": 0,
        "success": 0,
        "failures": 0,
    }
    enriched = {
        "queries": [],
        "platforms": [str(platform) for platform in Platforms] + list(CUSTOM_WEB_SITES.keys()),
        "total_results": len(results),
        "overall_summary": total_summary,
    }
    for query, platform_results in grouped.items():
        query_summary = summarize_results(platform_results)
        total_summary["total"] += query_summary["total"]
        total_summary["available"] += query_summary["available"]
        total_summary["unavailable"] += query_summary["unavailable"]
        total_summary["invalid"] += query_summary["invalid"]
        total_summary["errors"] += query_summary["errors"]
        total_summary["success"] += query_summary["success"]
        total_summary["failures"] += query_summary["failures"]
        enriched["queries"].append(
            {
                "query": query,
                "type": detect_query_type(query),
                "platforms_checked": [item["platform"] for item in platform_results],
                "summary": query_summary,
                "results": platform_results,
            }
        )
    return enriched


def main():
    parser = argparse.ArgumentParser(
        description="Ejemplo de uso de socialscan para obtener más datos de usernames o emails."
    )
    parser.add_argument(
        "queries",
        nargs="+",
        help="Lista de usernames o emails a consultar",
    )
    parser.add_argument(
        "-p",
        "--platforms",
        nargs="+",
        help="Plataformas a consultar (por ejemplo: github instagram twitter). Si no se pasa, se usan todas.",
        choices=[p.name.lower() for p in Platforms],
    )
    parser.add_argument(
        "--json-file",
        help="Archivo JSON de salida para guardar los resultados enriquecidos.",
    )
    parser.add_argument(
        "--hibp-api-key",
        help="Clave de API para Have I Been Pwned (para comprobar correos vulnerados).",
    )
    parser.add_argument(
        "--passwords",
        nargs="*",
        help="Lista de contraseñas a comprobar en pwnedpasswords.",
    )
    parser.add_argument(
        "--password-file",
        help="Archivo con contraseñas, una por línea, para comprobar.",
        type=argparse.FileType("r", encoding="utf-8"),
    )
    parser.add_argument(
        "--no-websites",
        action="store_true",
        help="Desactivar la comprobación de páginas web adicionales.",
    )
    args = parser.parse_args()

    password_list = []
    if args.passwords:
        password_list.extend(args.passwords)
    if args.password_file:
        with args.password_file as f:
            password_list.extend([line.strip() for line in f if line.strip()])

    results = scan_social_profiles(
        args.queries,
        platform_names=args.platforms,
        include_websites=not args.no_websites,
    )
    output = results_to_dict(results)

    if args.hibp_api_key or password_list:
        emails = [q for q in args.queries if detect_query_type(q) == "email"]
        output["breach_checks"] = scan_breaches(emails, password_list, args.hibp_api_key)

    if args.json_file:
        with open(args.json_file, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        print(f"Resultados guardados en {args.json_file}")
    else:
        print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
# python socialscan_usage.py prueba@test.com --hibp-api-key TU_API_KEY
# python socialscan_usage.py prueba@test.com --passwords password123 123456python socialscan_usage.py prueba@test.com --password-file contrasenas.txt
# python socialscan_usage.py prueba@test.com --password-file contrasenas.txt