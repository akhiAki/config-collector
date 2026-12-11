# Statistics

Updated: 2026-12-11 19:34 UTC

- Total configs: **7440**
- Countries: **64**
- Behind Cloudflare: **2379** ([Cloudflare.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/Cloudflare.txt))
- Behind other CDNs: **487** ([CDN.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/CDN.txt))
- All configs: [all-config.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/all-config.txt)
- Limited version: 1000 configs (max 1000, spread across countries): [limited/all-config.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/limited/all-config.txt)

## Pipeline

- Valid configs: 25720
- After smart dedupe: 13848
- TCP servers tested: 8500 (open: 3721, liveness check: done)
- Failed this run but kept (failure memory): 243; removed after repeated failures: 92
- UDP-based configs kept untested: 49
- Final (after locating): 7440
- An open port does not prove the proxy works.

## Changes since last run

- Added: **907** | Removed: **1087** | Previous run: 7620 configs

### Recent runs

| Date (UTC) | Total | Cloudflare | CDN | Countries |
|---|---:|---:|---:|---:|
| 2026-12-11 19:34 | 7440 | 2379 | 487 | 64 |
| 2026-12-10 18:11 | 7620 | 2422 | 500 | 57 |
| 2026-12-09 16:44 | 7717 | 2275 | 446 | 58 |
| 2026-12-07 12:23 | 7696 | 2237 | 493 | 57 |
| 2026-12-06 06:35 | 7215 | 2232 | 463 | 58 |

## Protocols

| Protocol | Configs | File |
|---|---:|---|
| vless | 3403 | [vless.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/vless.txt) |
| vmess | 3056 | [vmess.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/vmess.txt) |
| ss | 512 | [ss.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/ss.txt) |
| trojan | 420 | [trojan.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/trojan.txt) |
| hysteria2 | 49 | [hysteria2.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/protocols/hysteria2.txt) |

## Countries

| Country | Configs | File |
|---|---:|---|
| United States | 968 | [United_States.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/United_States.txt) |
| Germany | 817 | [Germany.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Germany.txt) |
| The Netherlands | 531 | [The_Netherlands.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/The_Netherlands.txt) |
| Iran | 346 | [Iran.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Iran.txt) |
| Russia | 209 | [Russia.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Russia.txt) |
| Japan | 201 | [Japan.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Japan.txt) |
| France | 189 | [France.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/France.txt) |
| United Kingdom | 166 | [United_Kingdom.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/United_Kingdom.txt) |
| Finland | 113 | [Finland.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Finland.txt) |
| Canada | 96 | [Canada.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Canada.txt) |
| Poland | 92 | [Poland.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Poland.txt) |
| Turkey | 92 | [Turkey.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Turkey.txt) |
| Hong Kong | 82 | [Hong_Kong.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Hong_Kong.txt) |
| Sweden | 57 | [Sweden.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Sweden.txt) |
| Singapore | 54 | [Singapore.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Singapore.txt) |
| Spain | 49 | [Spain.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Spain.txt) |
| South Korea | 47 | [South_Korea.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/South_Korea.txt) |
| Kazakhstan | 46 | [Kazakhstan.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Kazakhstan.txt) |
| India | 32 | [India.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/India.txt) |
| China | 31 | [China.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/China.txt) |
| Bulgaria | 26 | [Bulgaria.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Bulgaria.txt) |
| Italy | 26 | [Italy.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Italy.txt) |
| Latvia | 26 | [Latvia.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Latvia.txt) |
| Switzerland | 25 | [Switzerland.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Switzerland.txt) |
| Estonia | 24 | [Estonia.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Estonia.txt) |
| Serbia | 21 | [Serbia.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Serbia.txt) |
| Australia | 20 | [Australia.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Australia.txt) |
| Others (37 countries) | 188 | [Others.txt](https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Others.txt) |

Others holds countries with fewer than 20 configs: Albania (8), Austria (5), Belarus (7), Belgium (2), Brazil (13), Chile (3), Croatia (14), Cyprus (3), Czechia (7), Denmark (15), Georgia (2), Greece (1), Hungary (4), Indonesia (1), Ireland (10), Israel (7), Kuwait (1), Kyrgyzstan (1), Lithuania (16), Luxembourg (1), Malaysia (5), Mexico (6), Moldova (1), Mongolia (1), New Zealand (3), Niger (6), Norway (4), Philippines (1), Romania (7), Slovakia (1), South Africa (6), Taiwan (12), Thailand (1), Ukraine (1), United Arab Emirates (8), Uzbekistan (1), Vietnam (3).

## Top cities

| Country | City | Configs |
|---|---|---:|
| Germany | Frankfurt am Main | 498 |
| The Netherlands | Amsterdam | 352 |
| Iran | Tehrān | 178 |
| United States | Chicago | 166 |
| Russia | Moscow | 163 |
| Japan | Shibuya City | 157 |
| Finland | Helsinki | 113 |
| United States | New York | 107 |
| France | Paris | 103 |
| United Kingdom | London | 103 |
| Germany | Nuremberg | 101 |
| Germany | Limburg an der Lahn | 97 |
| United States | Miami | 90 |
| The Netherlands | Haarlem | 84 |
| Poland | Warsaw | 76 |

## Top providers (network)

| Provider | Configs | Type |
|---|---:|---|
| Cloudflare, Inc. | 2230 | CDN |
| GTHost | 491 |  |
| OVH SAS | 296 |  |
| Alibaba (US) Technology Co., Ltd. | 269 |  |
| Fastly, Inc. | 243 | CDN |
| Hetzner Online GmbH | 200 |  |
| Railway | 154 |  |
| Cloudflare London, LLC | 149 | CDN |
| Amazon.com, Inc. | 136 |  |
| Scaleway SAS | 122 |  |
| Datacamp Limited | 121 | CDN |
| YottaSrc | 98 |  |
| G-Core Labs S.A. | 89 | CDN |
| Oracle Corporation | 85 |  |
| Orion Network Limited | 81 |  |

## Sources

Sorted by unique configs (alive and found in no other source). *Usable* = alive and located; configs that differ only by name count as the same config.

| Source | Lines | Valid | Usable | Unique | Note |
|---|---:|---:|---:|---:|---|
| `https://raw.githubusercontent.com/SoliSpirit/v2ray-configs/refs/heads/main/all_configs.txt` | 13367 | 12495 | 6577 | 2178 |  |
| `https://raw.githubusercontent.com/MatinGhanbari/v2ray-configs/main/subscriptions/v2ray/all_sub.txt` | 3999 | 3931 | 1670 | 514 |  |
| `https://raw.githubusercontent.com/barry-far/V2ray-config/main/All_Configs_Sub.txt` | 8863 | 8693 | 3462 | 205 |  |
| `https://raw.githubusercontent.com/0xRadikal/Free-v2ray-Configs/main/verified/configs_base64.txt` | 722 | 722 | 719 | 128 |  |
