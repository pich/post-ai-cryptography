#!/bin/sh
# One host, four questions: which key exchange, which certificate key types,
# does it still accept RSA key exchange without forward secrecy, does it accept TLS 1.2.
# Read-only. Needs OpenSSL 3.5 or newer for the hybrid group.
#
# Usage: sh tls_check.sh example.com [port]
set -u
host="${1:?usage: tls_check.sh example.com [port]}"
port="${2:-443}"
o() { openssl s_client -connect "$host:$port" -servername "$host" "$@" </dev/null 2>&1; }

echo "OpenSSL: $(openssl version)"
out=$(o -groups X25519MLKEM768:X25519:P-256:P-384 -showcerts)
echo "1. Key exchange"
echo "$out" | grep -E "^New, |Negotiated TLS1.3 group|Temp Key" | sed 's/^/   /'
case "$out" in
  *"Negotiated TLS1.3 group: X25519MLKEM768"*) echo "   Hybrid post-quantum key exchange: yes";;
  *) echo "   Hybrid post-quantum key exchange: no (recorded sessions depend on one classical assumption)";;
esac

echo "2. Certificate chain as sent (key type, then what signed it)"
tmp=$(mktemp -d)
echo "$out" | awk -v d="$tmp" '/BEGIN CERTIFICATE/{n++; f=1} f{print > (d "/cert." n)} /END CERTIFICATE/{f=0}'
for c in "$tmp"/cert.*; do
  [ -f "$c" ] || continue
  openssl x509 -in "$c" -noout -subject -text 2>/dev/null | awk '/subject=/{s=$0} /Signature Algorithm/ && !sig {sig=$3} /Public Key Algorithm/{k=$4} /Public-Key:/{b=$2} END{gsub(/^subject=/,"",s); print "   " k " " b " bit), signed with " sig "  |  " s}'
done
rm -rf "$tmp"

echo "3. RSA key exchange without forward secrecy (TLS 1.2, static RSA only)"
static=$(o -tls1_2 -cipher 'kRSA:@SECLEVEL=0' | grep "^New, ")
case "$static" in
  *"(NONE)"*|"") echo "   refused";;
  *) echo "   ACCEPTED: $static"; echo "   Sessions negotiated this way can be decrypted later by anyone who obtains or computes the RSA private key.";;
esac

echo "4. TLS 1.2 with default ciphers"
o -tls1_2 | grep "^New, " | sed 's/^/   /'
