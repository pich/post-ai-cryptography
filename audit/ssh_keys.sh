#!/bin/sh
# List the key types on both sides of your SSH setup and flag RSA.
# It prints counts and key types only, never key material.
#
# Usage: sh ssh_keys.sh [ssh-directory]        (default: ~/.ssh)
#        sh ssh_keys.sh --host example.com     (key types a server offers, via ssh-keyscan)
set -u

if [ "${1:-}" = "--host" ]; then
  host="${2:?usage: ssh_keys.sh --host example.com}"
  echo "Host key types offered by $host:"
  ssh-keyscan -T 8 -t rsa,ecdsa,ed25519 "$host" 2>/dev/null | awk '{print "  " $2}' | sort | uniq -c
  echo "Key exchange this client negotiates with $host:"
  ssh -v -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "$host" exit 2>&1 | grep "kex: algorithm" | sed 's/^debug1: /  /'
  exit 0
fi

dir="${1:-$HOME/.ssh}"
echo "SSH client: $(ssh -V 2>&1)"
echo
echo "1. Your own public keys in $dir (what you use to log in):"
found=0
for f in "$dir"/*.pub; do
  [ -f "$f" ] || continue
  found=1
  ssh-keygen -lf "$f" 2>/dev/null | awk -v f="$(basename "$f")" '{flag = ($NF == "(RSA)") ? "   <-- RSA: replace with Ed25519" : ""; print "  " f ": " $1 " bits " $NF flag}'
done
[ "$found" = 1 ] || echo "  none found"

echo
echo "2. Keys this account accepts ($dir/authorized_keys, the side that matters if signatures can be forged):"
if [ -f "$dir/authorized_keys" ]; then
  grep -v '^[[:space:]]*#' "$dir/authorized_keys" | grep -oE '(ssh-rsa|ssh-ed25519|ecdsa-sha2-[a-z0-9]+|sk-[a-z0-9@.-]+|ssh-mldsa[a-z0-9-]*)' | sort | uniq -c | awk '{flag = ($2 == "ssh-rsa") ? "   <-- RSA: remove after you have confirmed another key works" : ""; print "  " $1 " x " $2 flag}'
else
  echo "  no authorized_keys file"
fi

echo
echo "3. Host keys you already trust ($dir/known_hosts):"
if [ -f "$dir/known_hosts" ]; then
  awk '{print $2}' "$dir/known_hosts" | grep -E '^(ssh-|ecdsa-|sk-)' | sort | uniq -c | awk '{print "  " $1 " x " $2}'
else
  echo "  no known_hosts file"
fi

echo
echo "4. Post-quantum key exchanges this client supports:"
ssh -Q kex | grep -E 'mlkem|sntrup' | sed 's/^/  /' || echo "  none: upgrade OpenSSH (9.0 or newer)"
