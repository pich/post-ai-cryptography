# Post-AI Cryptography

Checklists, audit scripts and data for running cryptography as if a break could be announced tomorrow.

**Post-AI cryptography** is the practice of choosing, deploying and running cryptography on the assumption that AI systems can find mathematical and implementation weaknesses faster than people can replace algorithms. It is an operating discipline, not a new family of algorithms.

The full guide, with sources: **https://piszczek.pl/blog/post-ai-cryptography**

> Status, 29 November 2026: no AI system has publicly broken RSA-2048, elliptic curves, AES or the post-quantum standards. The largest RSA number factored in public is 896 bits (19 September 2026). The dated record is kept at https://piszczek.pl/blog/did-ai-break-rsa-2048.

## What is here

| Path | What it is |
|---|---|
| `playbook/PLAYBOOK.md` | The checklist for the first hour, week, quarter and year, by role. Copy it into a ticket. |
| `audit/ssh_keys.sh` | Key types on both sides of your SSH setup, with RSA flagged. Prints types and counts, never key material. |
| `audit/tls_check.sh` | One host: key exchange, certificate chain key types, RSA key exchange without forward secrecy, TLS 1.2. |
| `audit/tls_survey.py` | The same checks for a list of hosts, as CSV. |
| `audit/jwks_check.py` | Key types an OpenID Connect issuer uses to sign login tokens. |
| `audit/verify_factors.py` | Check a claimed factorization of an RSA challenge number. A real break is two primes that multiply back. |
| `data/blast-radius.json` | The Break Matrix: what an attacker gains in 23 systems under four different breaks. |
| `data/algorithms.json` | The catalogue of 60 algorithms in five risk tiers, by family. |
| `data/claims.json` | The viral 10-step checklist, claim by claim. |
| `data/ai-cryptanalysis-timeline.json` | Dated list of what AI has actually done in cryptanalysis. |
| `data/tls-survey-2026-11-29.csv`, `data/jwks-survey-2026-11-29.csv` | Raw results of the survey of 72 services and 56 login providers. |
| `data/hosts-2026-11-29.txt`, `data/issuers-2026-11-29.txt` | The lists the survey ran on. |
| `data/rsa-challenge-numbers.json` | RSA-250 with its factors, RSA-1024 and RSA-2048, for `verify_factors.py`. |
| `scripts/sync_from_article.py` | Refreshes the data files and the playbook from the article sources. |

## Quick start

```bash
sh audit/ssh_keys.sh
```

```bash
sh audit/tls_check.sh example.com
```

```bash
python3 audit/jwks_check.py https://accounts.google.com
```

```bash
python3 audit/tls_survey.py data/hosts-2026-11-29.txt > results.csv
```

```bash
python3 audit/verify_factors.py --self-test
```

The TLS scripts need OpenSSL 3.5 or newer to offer the hybrid group X25519MLKEM768. Everything is read-only: the scripts perform ordinary handshakes and fetch public metadata.

## The seven principles

1. **Assume the archive is being read.** Forward secrecy everywhere. Stop moving secrets under long-lived keys.
2. **Depend on two assumptions, not one.** Hybrid key exchange now, hybrid signatures as they arrive.
3. **Put bedrock under what must outlive you.** Hash-based signatures and pre-shared symmetric keys for roots and critical links.
4. **Keep lifetimes short.** A forged signature is only useful while the key it imitates is trusted.
5. **Rehearse the change.** Rotate one production key to a different algorithm and time it.
6. **Keep a living inventory.** You cannot rotate what you cannot find.
7. **Ask for proof before you act.** Decide in advance what evidence triggers what action.

## Read the past, fake the present

A break does two kinds of damage. Where the broken algorithm carried a key, an attacker can read the past: recorded traffic and stored messages open, and nothing repairs that. Where it signs, an attacker can fake the present: certificates, updates and tokens can be forged until the key is replaced. Fix the first kind first.

## Limits

The survey is a hand-picked snapshot from one machine on one day, not a representative sample. Risk tiers are editorial judgment based on stated criteria. Nothing here is a substitute for your own inventory.

## Contributing

Corrections with a primary source are welcome. Open an issue with the claim, the source and the date.

## License

Code: MIT. Text and data: CC BY 4.0, attribution to Michał Piszczek, https://piszczek.pl/blog/post-ai-cryptography.
