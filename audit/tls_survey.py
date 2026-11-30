#!/usr/bin/env python3
"""Survey how public HTTPS endpoints would fare if RSA fell.

For every host it performs three read-only TLS handshakes with the local `openssl`:
  1. The newest TLS the server accepts, offering the hybrid post-quantum group X25519MLKEM768 first,
     then X25519, P-256 and P-384.
  2. TLS 1.2 offering only static-RSA key exchange (no forward secrecy).
  3. TLS 1.2 with the default cipher list (is TLS 1.2 still accepted at all?).
It records the negotiated group, the cipher suite of each TLS 1.2 attempt (empty when refused), the key type of every certificate the server sends in the
first handshake and the algorithm each one was signed with. `rsa_anywhere` is yes when RSA showed up in that chain or in either TLS 1.2 handshake.
Needs OpenSSL 3.5 or newer for the hybrid group.

Usage: python3 tls_survey.py hosts.txt > results.csv
"""
import csv
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

OPENSSL = 'openssl'
TIMEOUT = 12


def run(args, stdin=''):
    try:
        p = subprocess.run([OPENSSL, *args], input=stdin, capture_output=True, text=True, timeout=TIMEOUT)
        return p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return 'TIMEOUT'


def describe(pem):
    text = run(['x509', '-noout', '-text'], pem)
    key = re.search(r'Public Key Algorithm: (\S+)', text)
    bits = re.search(r'Public-Key: \((\d+) bit', text)
    sig = re.search(r'Signature Algorithm: (\S+)', text)
    kind = {'rsaEncryption': 'RSA', 'id-ecPublicKey': 'EC', 'ED25519': 'Ed25519'}.get(key.group(1) if key else '', key.group(1) if key else '?')
    signed = 'RSA' if sig and 'rsa' in sig.group(1).lower() else 'ECDSA' if sig and 'ecdsa' in sig.group(1).lower() else (sig.group(1) if sig else '?')
    return f"{kind}-{bits.group(1) if bits else '?'}", signed


def negotiated(out):
    """Cipher suite of a completed handshake, or an empty string when the server refused."""
    m = re.search(r'New, \S+, Cipher is (\S+)', out)
    return '' if not m or m.group(1) in ('(NONE)', '0000') else m.group(1)


GROUPS = 'X25519MLKEM768:X25519:P-256:P-384'  # hybrid first, then the classical groups every server knows
CURVES = {'prime256v1': 'P-256', 'secp256r1': 'P-256', 'secp384r1': 'P-384', 'secp521r1': 'P-521'}  # one name per curve


def probe(name):
    host = name
    out = run(['s_client', '-connect', f'{host}:443', '-servername', host, '-groups', GROUPS, '-showcerts'])
    if not negotiated(out) and not name.startswith('www.'):  # some apex domains do not serve HTTPS themselves
        host = 'www.' + name
        out = run(['s_client', '-connect', f'{host}:443', '-servername', host, '-groups', GROUPS, '-showcerts'])
    row = {'host': host}
    proto = re.search(r'New, (TLSv[\d.]+), Cipher is (?!\(NONE\))', out)
    group = re.search(r'Negotiated TLS1\.3 group: (\S+)|(?:Peer|Server) Temp Key: (?:ECDH, )?([^,\n]+)', out)
    row['tls'] = proto.group(1) if proto else 'no handshake'
    row['group'] = CURVES.get(group.group(1) or group.group(2), group.group(1) or group.group(2)) if group and proto else ''
    certs = re.findall(r'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----', out, re.S)
    described = [describe(c) for c in certs]
    row['leaf_key'] = described[0][0] if described else ''
    row['chain_keys'] = ' > '.join(d[0] for d in described)
    row['chain_signed_with'] = ' > '.join(d[1] for d in described)
    row['rsa_in_chain'] = 'yes' if any(d[0].startswith('RSA') or d[1] == 'RSA' for d in described) else ('no' if described else '')
    static = run(['s_client', '-connect', f'{host}:443', '-servername', host, '-tls1_2', '-cipher', 'kRSA:@SECLEVEL=0'])
    row['static_rsa_cipher'] = negotiated(static)
    tls12 = run(['s_client', '-connect', f'{host}:443', '-servername', host, '-tls1_2'])
    row['tls12_cipher'] = negotiated(tls12)
    # A server can hold two certificates and pick one per handshake. A static-RSA or RSA-authenticated
    # TLS 1.2 handshake proves it also holds an RSA certificate, whatever the first handshake showed.
    rsa_cert_12 = bool(row['static_rsa_cipher']) or '-RSA-' in row['tls12_cipher']
    row['rsa_anywhere'] = 'yes' if row['rsa_in_chain'] == 'yes' or rsa_cert_12 else ('no' if described else '')
    return row


def main():
    hosts = [h.strip() for h in open(sys.argv[1]) if h.strip() and not h.startswith('#')]
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(probe, hosts))
    fields = ['host', 'tls', 'group', 'leaf_key', 'chain_keys', 'chain_signed_with', 'rsa_in_chain', 'static_rsa_cipher', 'tls12_cipher', 'rsa_anywhere']
    w = csv.DictWriter(sys.stdout, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)


if __name__ == '__main__':
    main()
