#!/usr/bin/env bash
# Makes the certificates tablet/serve.mjs needs to serve the app over HTTPS on the home network:
# a private root certificate (to install and trust on the iPad, once) and a server certificate
# signed by it. No third party is involved. Run it in Git Bash (openssl comes with Git for Windows).
#
# Usage: tablet/make-certificates.sh <folder outside the repository> <name or address of this PC>...
#   Give every name the iPad may use to reach the PC, for example its fixed address on the home
#   network and its name ending in .local. The app installed on the iPad belongs to the address it
#   was opened with, so keep using the same one.
#
# Writes root.crt, server.crt and server.key in the folder. The key of the root certificate is
# deleted at the end: whoever held it could pass for any site to the iPad. So a new server
# certificate means running this again and installing the new root on the iPad.
# Both certificates last 820 days: iPadOS refuses a server certificate of more than 825 days.
set -euo pipefail
# Git Bash would rewrite "/CN=..." as a Windows path.
export MSYS_NO_PATHCONV=1

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <folder outside the repository> <name or address of this PC>..." >&2
  exit 1
fi
folder=$1
shift
mkdir -p "$folder"
cd "$folder"

names=""
for name in "$@"; do
  if [[ $name =~ ^[0-9.]+$ ]]; then kind=IP; else kind=DNS; fi
  names="${names:+$names,}$kind:$name"
done

openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 820 \
  -keyout root.key -out root.crt -subj "/CN=compta-maison, racine locale" \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign"
openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj "/CN=$1"
printf 'subjectAltName=%s\nextendedKeyUsage=serverAuth\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\n' "$names" > server.ext
openssl x509 -req -in server.csr -CA root.crt -CAkey root.key -CAcreateserial -sha256 -days 820 \
  -extfile server.ext -out server.crt
rm -f root.key root.srl server.csr server.ext

echo "Certificates for $names written in $folder (root.crt, server.crt, server.key)."
