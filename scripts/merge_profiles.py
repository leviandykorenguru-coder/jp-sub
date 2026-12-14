#!/usr/bin/env python3
"""Gabungkan profil VPN Gate per negara menjadi satu profil Mihomo."""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml


COUNTRIES = {
    "JP": "Jepang",
    "KR": "Korea Selatan",
    "SG": "Singapura",
    "US": "Amerika Serikat",
    "CA": "Kanada",
}


def load_country(path: Path) -> list[dict]:
    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    proxies = data.get("proxies") or []
    return [proxy for proxy in proxies if isinstance(proxy, dict) and proxy.get("name")]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    by_country: dict[str, list[dict]] = {}
    seen: set[str] = set()
    all_proxies: list[dict] = []

    for code in COUNTRIES:
        proxies = load_country(args.input_dir / f"{code}.yaml")
        unique: list[dict] = []
        for proxy in proxies:
            name = str(proxy["name"])
            if name in seen:
                continue
            seen.add(name)
            unique.append(proxy)
            all_proxies.append(proxy)
        if unique:
            by_country[code] = unique

    if not all_proxies:
        raise SystemExit("Tidak ada node yang berhasil diambil; profil lama tidak diubah.")

    test_url = "https://www.gstatic.com/generate_204"
    groups: list[dict] = [
        {
            "name": "Otomatis Tercepat",
            "type": "url-test",
            "url": test_url,
            "interval": 180,
            "tolerance": 80,
            "lazy": False,
            "proxies": [str(proxy["name"]) for proxy in all_proxies],
        }
    ]

    country_group_names: list[str] = []
    for code, proxies in by_country.items():
        group_name = COUNTRIES[code]
        country_group_names.append(group_name)
        groups.append(
            {
                "name": group_name,
                "type": "url-test",
                "url": test_url,
                "interval": 180,
                "tolerance": 80,
                "lazy": False,
                "proxies": [str(proxy["name"]) for proxy in proxies],
            }
        )

    groups.append(
        {
            "name": "Pilihan Utama",
            "type": "select",
            "proxies": ["Otomatis Tercepat", *country_group_names, *[str(p["name"]) for p in all_proxies]],
        }
    )

    profile = {
        "mixed-port": 7890,
        "allow-lan": False,
        "mode": "rule",
        "log-level": "info",
        "ipv6": False,
        "dns": {
            "enable": True,
            "listen": "127.0.0.1:1053",
            "ipv6": False,
            "enhanced-mode": "redir-host",
            "nameserver": ["https://1.1.1.1/dns-query", "https://8.8.8.8/dns-query"],
            "proxy-server-nameserver": ["1.1.1.1", "8.8.8.8"],
            "default-nameserver": ["1.1.1.1", "8.8.8.8"],
        },
        "proxies": all_proxies,
        "proxy-groups": groups,
        "rules": ["MATCH,Pilihan Utama"],
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    rendered = yaml.safe_dump(profile, allow_unicode=True, sort_keys=False, width=1000)
    args.out.write_text(rendered, encoding="utf-8")
    print(f"Berhasil membuat {args.out} dengan {len(all_proxies)} node.")


if __name__ == "__main__":
    main()
