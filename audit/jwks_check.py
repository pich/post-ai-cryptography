#!/usr/bin/env python3
"""List the key types an OpenID Connect issuer uses to sign tokens.

Give it issuer URLs (it reads /.well-known/openid-configuration) or direct JWKS URLs.
For each published key it prints the key type, size or curve, the declared algorithm and
whether it is RSA. Read-only: it only fetches public metadata.

Usage: python3 jwks_check.py https://accounts.google.com https://token.actions.githubusercontent.com
       python3 jwks_check.py --csv issuers.txt > jwks.csv
"""
import base64
import csv
import json
import sys
import urllib.request

UA = {'User-Agent': 'post-ai-cryptography-audit/1.0', 'Accept': 'application/json'}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15) as r:
        return json.loads(r.read().decode('utf-8', 'replace'))


def jwks_for(url):
    """Return (jwks_url, advertised signing algorithms, keys) for an issuer or a JWKS URL."""
    algs = []
    try:
        doc = get(url)
    except Exception:
        doc = None
    if not doc or 'keys' not in doc:
        conf = get(url.rstrip('/') + '/.well-known/openid-configuration')
        algs = conf.get('id_token_signing_alg_values_supported', [])
        url = conf['jwks_uri']
        doc = get(url)
    return url, algs, doc.get('keys', [])


def describe(key):
    kty = key.get('kty', '?')
    if kty == 'RSA':
        n = key.get('n', '')
        n = n.replace('+', '-').replace('/', '_').rstrip('=')  # a few issuers publish standard Base64 instead of Base64url
        bits = int.from_bytes(base64.urlsafe_b64decode(n + '=' * (-len(n) % 4)), 'big').bit_length() if n else 0
        return f'RSA-{bits}'
    if kty in ('EC', 'OKP'):
        return f"{kty}-{key.get('crv', '?')}"
    return kty


def signs(key):
    """True for keys that can verify a token signature: skips encryption keys and key-agreement curves."""
    if key.get('use', 'sig') != 'sig' or key.get('crv') in ('X25519', 'X448'):
        return False
    return not str(key.get('alg', '')).startswith(('ECDH', 'RSA-OAEP', 'RSA1_5', 'dir', 'A1', 'A2'))


def main():
    args = sys.argv[1:]
    as_csv = bool(args) and args[0] == '--csv'
    targets = [l.strip() for l in open(args[1]) if l.strip() and not l.startswith('#')] if as_csv else args
    rows = []
    for target in targets:
        try:
            jwks_url, algs, keys = jwks_for(target)
            sig = [k for k in keys if signs(k)]
            kinds = sorted({describe(k) for k in sig})
            declared = sorted({k['alg'] for k in sig if k.get('alg')})
            rows.append({'issuer': target, 'signing_keys': len(sig), 'key_types': ' '.join(kinds), 'key_algs': ' '.join(declared),
                         'advertised_algs': ' '.join(algs), 'rsa_only': 'yes' if kinds and all(k.startswith('RSA') for k in kinds) else 'no', 'jwks_url': jwks_url})
        except Exception as e:
            rows.append({'issuer': target, 'signing_keys': '', 'key_types': '', 'key_algs': '', 'advertised_algs': '', 'rsa_only': '', 'jwks_url': f'ERROR {type(e).__name__}'})
    fields = ['issuer', 'signing_keys', 'key_types', 'key_algs', 'advertised_algs', 'rsa_only', 'jwks_url']
    if as_csv:
        w = csv.DictWriter(sys.stdout, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    else:
        for r in rows:
            print(f"{r['issuer']}\n  keys: {r['signing_keys']}  types: {r['key_types'] or '-'}  alg: {r['key_algs'] or '-'}  advertised: {r['advertised_algs'] or '-'}  RSA only: {r['rsa_only'] or 'n/a'}")


if __name__ == '__main__':
    main()
