# The RSA break playbook

What to do in the first hour, week, quarter and year if a break of RSA is announced, and what is worth doing before one is.
Full version with configuration examples: https://piszczek.pl/blog/rsa-break-playbook

As of 29 November 2026 no break of RSA-2048 has been published. Do not rotate keys because of a rumor.
Roles: Individual, Developer, Operations, Lead.

## First hour

- [ ] **Read the dated status before you touch a key.** Open [Did AI Break RSA-2048?](https://piszczek.pl/blog/did-ai-break-rsa-2048) and place the claim on the Claim Verification Ladder. A claim with no factors, no paper and no advisory changes nothing today. _(Everyone)_
- [ ] **Name one person who decides.** One owner and one deputy hold the trigger for rotation. Write down which evidence makes them act and what they do within the hour. _(Lead)_
- [ ] **Update your browser, phone and messengers.** Current browsers and Signal already use hybrid post-quantum key exchange, and you get it by installing updates. Change nothing else today. _(Individual)_
- [ ] **Check what type your SSH keys are.** The last field prints `(RSA)`, `(ED25519)` or `(ECDSA)`. Repeat for every `.pub` file you have. _(Individual, Developer)_

  ```bash
  ssh-keygen -lf ~/.ssh/id_ed25519.pub
  ```

- [ ] **Check that your SSH client supports a hybrid key exchange.** Look for `mlkem768x25519-sha256` (OpenSSH 9.9 or newer) or `sntrup761x25519-sha512` (9.0 or newer). If neither is listed, update the client. _(Individual, Developer, Operations)_

  ```bash
  ssh -Q kex
  ```

- [ ] **Check which key exchange a real SSH session negotiates.** On 29 November 2026 this printed `mlkem768x25519-sha256` for GitHub. Run it against your own servers as well. _(Developer, Operations)_

  ```bash
  ssh -v git@github.com 2>&1 | grep "kex: algorithm"
  ```

- [ ] **Check your edge for the hybrid TLS group.** A line reading `Negotiated TLS1.3 group: X25519MLKEM768` means the server supports it. Your own OpenSSL must be 3.5 or newer. _(Developer, Operations)_

  ```bash
  openssl s_client -connect example.com:443 -groups X25519MLKEM768 -brief </dev/null
  ```

- [ ] **Test whether a server still accepts RSA key exchange.** A completed handshake means the server still accepts it, so sessions from old clients have no forward secrecy. `Cipher is (NONE)` means the server refused. _(Operations)_

  ```bash
  openssl s_client -connect example.com:443 -tls1_2 -cipher 'kRSA:@SECLEVEL=0' </dev/null
  ```

- [ ] **Read the key and signature algorithm of your certificate.** Look at `Public Key Algorithm` and `Signature Algorithm`. This decodes the leaf; the loop for the whole chain is in the first-hour section. _(Operations)_

  ```bash
  openssl s_client -connect example.com:443 -showcerts </dev/null | openssl x509 -noout -text
  ```

- [ ] **Look at what your identity provider signs with.** The output lists the key type and algorithm of each published key. The URL is Google's public key set; replace it with your issuer's `jwks_uri`. _(Developer)_

  ```bash
  curl -s https://www.googleapis.com/oauth2/v3/certs | jq -r '.keys[] | [.kid, .kty, (.alg // "-"), (.crv // "-"), (.use // "-")] | @tsv'
  ```

- [ ] **List where RSA carries a secret.** TLS 1.2 RSA cipher suites, RSA-encrypted email and backups, RSA-wrapped data keys, and every secret sent through them. That exposure is permanent, so this list comes first. _(Developer, Operations, Lead)_
- [ ] **List the keys that sign what others trust.** Code signing, update and firmware keys, private certificate authorities, token-signing keys and SSH certificate authorities. Record the algorithm, the size, the owner and where the verifier lives. _(Developer, Lead)_
- [ ] **Turn on the detection you already have.** OpenSSH 10.6 servers [log clients](https://www.openssh.org/txt/release-10.6) that use a key exchange without post-quantum protection, and AWS [documents a CloudTrail filter](https://docs.aws.amazon.com/kms/latest/developerguide/pqtls.html) for KMS calls made without ML-KEM. Neither needs a new tool. _(Operations)_
- [ ] **Confirm you can reach people without your usual tools.** Keep an offline list of contacts at your certificate authority, identity provider and key vendors, and of your own on-call staff. _(Lead)_

## First week

- [ ] **Generate an Ed25519 SSH key.** Ed25519 has been the `ssh-keygen` default since OpenSSH 9.5. A new key protects nothing until the old RSA public key is removed everywhere it is accepted. _(Individual, Developer)_

  ```bash
  ssh-keygen -t ed25519 -a 64 -C "user@host 2026-11"
  ```

- [ ] **Delete RSA keys from GitHub and GitLab.** GitHub: Settings, SSH and GPG keys, Delete. GitLab: Edit profile, Access, SSH keys, Delete. Compare fingerprints first with `ssh-add -l -E sha256`. _(Individual, Developer)_

  ```bash
  gh ssh-key delete <id> --yes
  ```

- [ ] **Remove RSA keys from every authorized_keys file.** List the keys each account accepts and delete the `(RSA)` lines once their owner has a replacement. _(Developer, Operations)_

  ```bash
  ssh-keygen -lf ~/.ssh/authorized_keys
  ```

- [ ] **Purge old RSA host keys from known_hosts.** A client that still trusts a server's old RSA host key can be shown a forged one after the server has moved on. _(Individual, Developer, Operations)_

  ```bash
  ssh-keygen -R host.example.com
  ```

- [ ] **Stop sshd presenting and accepting RSA.** Set `HostKeyAlgorithms`, `PubkeyAcceptedAlgorithms` and `CASignatureAlgorithms` as shown in the SSH section. Test the file and keep a second session open before you reload. _(Operations)_

  ```bash
  sshd -t
  ```

- [ ] **Restrict SSH key exchange to hybrids where clients allow it.** This `sshd_config` line locks out clients that lack these algorithms, which were not defaults before OpenSSH 9.0. Apply it one host group at a time. _(Operations)_

  ```bash
  KexAlgorithms mlkem768x25519-sha256,sntrup761x25519-sha512,sntrup761x25519-sha512@openssh.com
  ```

- [ ] **Turn off RSA key exchange and old protocol versions.** Allow only ECDHE suites in TLS 1.2, or TLS 1.3 alone. The nginx line is shown; Apache, Caddy and HAProxy are in the TLS section. _(Operations)_

  ```bash
  ssl_ciphers ECDHE+AESGCM:ECDHE+CHACHA20;
  ```

- [ ] **Enable X25519MLKEM768 on every TLS endpoint you run.** With a server linked against OpenSSL 3.5 or newer this is mostly an upgrade. Set the list explicitly if you want the order fixed, then repeat the first-hour check. _(Operations)_

  ```bash
  ssl_ecdh_curve X25519MLKEM768:X25519:prime256v1:secp384r1;
  ```

- [ ] **Check load balancer policies created by scripts or templates.** AWS listeners created through the CLI or CloudFormation default to a 2016 policy with no post-quantum groups. Listeners created in the console get one. _(Operations)_

  ```bash
  aws elbv2 describe-ssl-policies --query "SslPolicies[?contains(Name,'PQ')].Name"
  ```

- [ ] **Upgrade runtimes to versions with hybrid TLS by default.** Go 1.24, JDK 27 ([JEP 527](https://openjdk.org/jeps/527)) and anything linked against OpenSSL 3.5 or newer offer X25519MLKEM768 without configuration. Check that no code pins an older group list. _(Developer)_
- [ ] **Reissue leaf certificates with ECDSA keys.** Certbot keeps the old key type on renewal unless told otherwise. This removes RSA from your own handshake signature, not from the public roots. _(Operations)_

  ```bash
  certbot renew --key-type ecdsa --cert-name example.com --force-renewal
  ```

- [ ] **Remove RSA anchors from trust stores you control.** In private PKI, mutual TLS and service meshes you decide which roots are trusted. There a chain with no RSA does shut out a forged RSA certificate authority. _(Operations, Lead)_
- [ ] **Publish an ES256 or EdDSA signing key next to the RSA one.** Add it to the key set under a new `kid`, wait one cache lifetime, then switch signing. Keep the RSA key published until the longest-lived token has expired. _(Developer)_
- [ ] **Pin the algorithms each verifier accepts.** [RFC 8725](https://www.rfc-editor.org/rfc/rfc8725.html) requires an explicit allow-list and one algorithm per key. Forgery stops when RS256 leaves that list; shorter token lifetimes do not stop it. _(Developer)_
- [ ] **Rotate the secrets that travelled under RSA.** Passwords, API keys, tokens and data keys that crossed a static-RSA TLS session, an RSA-encrypted message or an RSA-wrapped store. Re-encrypting old ciphertext does not help against copies already taken. _(Developer, Operations, Lead)_
- [ ] **Stop sending secrets in RSA-encrypted mail and files.** Use Signal for conversations, and age 1.3.0 or newer with a post-quantum recipient for files. _(Individual, Developer)_

  ```bash
  age-keygen -pq -o key.txt
  ```

- [ ] **Turn on passkeys for your main accounts.** Passkeys sign with elliptic-curve keys by default and resist phishing in every scenario. _(Individual)_
- [ ] **Build the first inventory in one hour.** Scan your host list with pqcscan, testssl.sh and ssh-audit, and your repositories with gitleaks. Record the algorithm, key size, owner and what each key protects. _(Developer, Operations, Lead)_

  ```bash
  pqcscan tls-scan -t example.com:443 -o tls.json
  ```

- [ ] **Shorten certificate and token lifetimes.** A forged certificate only pays while the key it imitates is trusted. Let's Encrypt already offers [45-day and 6-day certificates](https://letsencrypt.org/2025/12/02/from-90-to-45/). _(Operations, Lead)_
- [ ] **Rotate one low-risk signing key to another algorithm.** Do it end to end, including the verifiers and the removal of the old key, and write down how long it took. _(Operations, Lead)_

## First quarter

- [ ] **Generate the inventory in CI as a CBOM.** A CycloneDX cryptographic bill of materials for each image and repository stays true because the pipeline rebuilds it. _(Developer, Operations)_

  ```bash
  cbomkit-theia image nginx > cbom.json
  ```

- [ ] **Review every asymmetric key in cloud KMS and HSMs.** `aws kms describe-key` reports each key's `KeySpec`. ACM's `list-certificates` [hides every key type](https://docs.aws.amazon.com/cli/latest/reference/acm/list-certificates.html) except RSA-1024 and RSA-2048 unless you ask for the others with its `includes` option. _(Operations, Lead)_
- [ ] **Replace RSA key wrapping.** Re-wrap data keys under a symmetric KMS key or a hybrid KEM key, then rotate the data keys themselves. _(Developer, Operations)_
- [ ] **Dual-sign releases.** Add an ML-DSA or SLH-DSA signature next to the classical one and make verifiers require both. Needs OpenSSL 3.5 or newer. _(Developer)_

  ```bash
  openssl pkeyutl -sign -inkey mldsa.key -in release.tar.gz -out release.tar.gz.mldsa.sig
  ```

- [ ] **Finish the move from RS256 to ES256 or EdDSA.** Remove the RSA key from the key set and RS256 from every verifier allow-list. If your identity provider offers only RS256, put it on the vendor list. _(Developer)_
- [ ] **Give every system a recovery path that avoids its own algorithm.** Provision a second root or verifier key from a different family now. A rotation signed only by the broken key is itself forgeable. _(Developer, Lead)_
- [ ] **Run a full rotation drill with a stopwatch.** Rotate one production signing key to a different algorithm, including verifiers and revocation. The time it takes is your real response time. _(Operations, Lead)_
- [ ] **Add pre-shared keys to the few tunnels that matter most.** A symmetric key mixed into IKEv2 ([RFC 8784](https://www.rfc-editor.org/rfc/rfc8784.html)) or WireGuard keeps a link confidential whatever happens to public-key algorithms. _(Operations, Lead)_
- [ ] **Monitor Certificate Transparency and key-usage logs.** A certificate forged through a broken RSA authority has to be logged before Chrome accepts it, so a monitor on your domains can see it. Alert on signing or decryption by callers you do not expect. _(Operations)_
- [ ] **Send the vendor questions.** Ask every supplier the questions in the first-quarter section and record the dates they give. For new purchases, CISA [lists the product categories](https://www.cisa.gov/resources-tools/resources/product-categories-technologies-use-post-quantum-cryptography-standards) where post-quantum key exchange is widely available. _(Lead)_
- [ ] **Review who can recover your accounts and how.** Recovery email addresses, phone numbers and backup codes decide who can take over an account. Remove the ones you no longer control. _(Individual)_
- [ ] **Check how your password manager shares and recovers vaults.** Sharing, emergency access and account recovery wrap vault keys with RSA in several products, as the [checklist fact-check](https://piszczek.pl/blog/rsa-break-checklist-fact-checked) documents. Change the passwords you shared that way. _(Individual)_

## First year

- [ ] **Move firmware and long-lived roots to hash-based signatures.** LMS and XMSS are approved in [NIST SP 800-208](https://csrc.nist.gov/pubs/sp/800/208/final) and SLH-DSA in FIPS 205. They rest on hash functions alone. _(Developer, Lead)_
- [ ] **Adopt post-quantum signatures where both ends support them.** OpenSSH 10.6 has a hybrid of ML-DSA-44 and Ed25519. Client and server both need 10.6 or newer. _(Developer, Operations)_

  ```bash
  ssh-keygen -t mldsa44-ed25519
  ```

- [ ] **Track Merkle Tree Certificates.** No post-quantum certificate is publicly trusted for TLS. Chrome's plan reaches requirements for a new root store in the third quarter of 2027. _(Operations, Lead)_
- [ ] **Write the exit plan for hardware you cannot update.** List devices whose verification key or code is fixed at manufacture, restrict their network paths, and set a replacement date for each. _(Operations, Lead)_
- [ ] **Automate certificate renewal before the limits drop.** Public TLS certificates are capped at 100 days from 15 March 2027 and 47 days from 15 March 2029. ACME renewal information ([RFC 9773](https://www.rfc-editor.org/rfc/rfc9773.html)) lets the certificate authority ask clients to renew early. _(Operations)_
- [ ] **Plan against 2030, 2031 and 2035.** NIST deprecates RSA, ECDSA and EdDSA after 2030 and disallows them after 2035. US federal high-impact systems need post-quantum key establishment by the end of 2030 and signatures by the end of 2031. _(Lead)_
- [ ] **Remove hard-coded algorithms.** Read algorithms from configuration and tag stored data and tokens with a key identifier, so the next change is a setting. _(Developer)_
- [ ] **Keep less.** Nothing repairs ciphertext an attacker already holds. Shorter retention is the one control that shrinks what a future break can open. _(Lead)_
- [ ] **Replace a personal RSA OpenPGP key.** Post-quantum OpenPGP is [RFC 9980](https://www.rfc-editor.org/rfc/rfc9980.html), and [GnuPG 2.5.23](https://github.com/gpg/gnupg/blob/master/NEWS) added ML-KEM encryption. Publish the new key and retire the old one. _(Individual)_
