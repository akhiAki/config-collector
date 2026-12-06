# Statistics

Updated: 2026-12-06 06:35 UTC

- Total configs: **7215**
- Countries: **58**
- Behind Cloudflare: **2232** ([Cloudflare.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/Cloudflare.txt))
- Behind other CDNs: **463** ([CDN.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/CDN.txt))
- All configs: [all-config.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/all-config.txt)
- Limited version: 1000 configs (max 1000, spread across countries): [limited/all-config.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/limited/all-config.txt)

## Pipeline

- Valid configs: 25447
- After smart dedupe: 13406
- TCP servers tested: 8466 (open: 3859, liveness check: done)
- Failed this run but kept (failure memory): 0; removed after repeated failures: 0
- UDP-based configs kept untested: 54
- Final (after locating): 7215
- An open port does not prove the proxy works.

## Changes since last run

- First run with change tracking; the next run will show differences.

### Recent runs

| Date (UTC) | Total | Cloudflare | CDN | Countries |
|---|---:|---:|---:|---:|
| 2026-12-06 06:35 | 7215 | 2232 | 463 | 58 |

## Protocols

| Protocol | Configs | File |
|---|---:|---|
| vless | 3347 | [vless.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/vless.txt) |
| vmess | 2851 | [vmess.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/vmess.txt) |
| ss | 494 | [ss.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/ss.txt) |
| trojan | 469 | [trojan.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/trojan.txt) |
| hysteria2 | 51 | [hysteria2.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/hysteria2.txt) |
| tuic | 3 | [tuic.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/tuic.txt) |

## Countries

| Country | Configs | File |
|---|---:|---|
| United States | 1027 | [United_States.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/United_States.txt) |
| Germany | 818 | [Germany.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Germany.txt) |
| The Netherlands | 456 | [The_Netherlands.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/The_Netherlands.txt) |
| Iran | 316 | [Iran.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Iran.txt) |
| Russia | 219 | [Russia.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Russia.txt) |
| France | 203 | [France.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/France.txt) |
| Japan | 170 | [Japan.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Japan.txt) |
| United Kingdom | 157 | [United_Kingdom.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/United_Kingdom.txt) |
| Finland | 117 | [Finland.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Finland.txt) |
| Hong Kong | 113 | [Hong_Kong.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Hong_Kong.txt) |
| Singapore | 92 | [Singapore.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Singapore.txt) |
| Poland | 88 | [Poland.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Poland.txt) |
| Turkey | 75 | [Turkey.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Turkey.txt) |
| Canada | 74 | [Canada.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Canada.txt) |
| Sweden | 55 | [Sweden.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Sweden.txt) |
| Kazakhstan | 54 | [Kazakhstan.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Kazakhstan.txt) |
| South Korea | 53 | [South_Korea.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/South_Korea.txt) |
| Spain | 44 | [Spain.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Spain.txt) |
| Latvia | 35 | [Latvia.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Latvia.txt) |
| Switzerland | 34 | [Switzerland.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Switzerland.txt) |
| China | 31 | [China.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/China.txt) |
| Taiwan | 27 | [Taiwan.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Taiwan.txt) |
| Italy | 26 | [Italy.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Italy.txt) |
| Bulgaria | 25 | [Bulgaria.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Bulgaria.txt) |
| Estonia | 24 | [Estonia.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Estonia.txt) |
| India | 24 | [India.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/India.txt) |
| Others (32 countries) | 163 | [Others.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Others.txt) |

Others holds countries with fewer than 20 configs: Albania (2), Australia (12), Austria (4), Belarus (9), Belgium (4), Brazil (14), Chile (3), Colombia (1), Czechia (5), Denmark (9), Georgia (2), Hungary (2), Indonesia (1), Ireland (3), Lithuania (16), Luxembourg (1), Malaysia (7), Mexico (5), Moldova (5), New Zealand (2), Niger (7), Nigeria (3), Norway (3), Romania (9), Saudi Arabia (1), Serbia (10), Slovakia (2), South Africa (6), Thailand (1), United Arab Emirates (12), Uzbekistan (1), Vietnam (1).

## Top cities

| Country | City | Configs |
|---|---|---:|
| Germany | Frankfurt am Main | 483 |
| The Netherlands | Amsterdam | 297 |
| Russia | Moscow | 165 |
| United States | Chicago | 159 |
| Iran | Tehrān | 151 |
| Japan | Shibuya City | 132 |
| United States | New York | 131 |
| Finland | Helsinki | 117 |
| France | Paris | 117 |
| Germany | Falkenstein | 115 |
| Germany | Limburg an der Lahn | 106 |
| United States | Los Angeles | 94 |
| The Netherlands | Haarlem | 89 |
| Singapore | Singapore | 88 |
| United States | Miami | 84 |

## Top providers (network)

| Provider | Configs | Type |
|---|---:|---|
| Cloudflare, Inc. | 2079 | CDN |
| GTHost | 509 |  |
| OVH SAS | 293 |  |
| Fastly, Inc. | 288 | CDN |
| Alibaba (US) Technology Co., Ltd. | 284 |  |
| Hetzner Online GmbH | 206 |  |
| Cloudflare London, LLC | 153 | CDN |
| Railway | 152 |  |
| Scaleway SAS | 128 |  |
| Datacamp Limited | 107 | CDN |
| Amazon.com, Inc. | 103 |  |
| Oracle Corporation | 91 |  |
| Orion Network Limited | 87 |  |
| Inception Hosting Limited | 77 |  |
| Greenhost BV | 73 |  |

## Sources

Sorted by unique configs (alive and found in no other source). *Usable* = alive and located; configs that differ only by name count as the same config.

| Source | Lines | Valid | Usable | Unique | Note |
|---|---:|---:|---:|---:|---|
| `https://raw.githubusercontent.com/SoliSpirit/v2ray-configs/refs/heads/main/all_configs.txt` | 12505 | 11696 | 5999 | 1762 |  |
| `https://raw.githubusercontent.com/MatinGhanbari/v2ray-configs/main/subscriptions/v2ray/all_sub.txt` | 3999 | 3926 | 1575 | 529 |  |
| `https://raw.githubusercontent.com/0xRadikal/Free-v2ray-Configs/main/verified/configs_base64.txt` | 1239 | 1239 | 1235 | 487 |  |
| `https://raw.githubusercontent.com/barry-far/V2ray-config/main/All_Configs_Sub.txt` | 8903 | 8705 | 3384 | 193 |  |
