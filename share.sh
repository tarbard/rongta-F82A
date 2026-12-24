#!/bin/bash
# Share the F82A printer with the local network, or stop: ./share.sh [on|off]
set -euo pipefail
zone=$(firewall-cmd --get-default-zone)
case "${1:-on}" in
on)
    sudo cp -n /etc/cups/cupsd.conf /etc/cups/cupsd.conf.before-sharing
    sudo lpadmin -p F82A -o printer-is-shared=true
    sudo cupsctl --share-printers --no-remote-any --no-remote-admin
    sudo systemctl enable cups.service
    sudo firewall-cmd --permanent --zone="$zone" --add-service=ipp
    sudo firewall-cmd --zone="$zone" --add-service=ipp
    echo "Sharing is on. Address: ipp://$(ip -4 route get 1.1.1.1 | grep -oP "src \K\S+"):631/printers/F82A"
    ;;
off)
    sudo cupsctl --no-share-printers
    sudo firewall-cmd --permanent --zone="$zone" --remove-service=ipp
    sudo firewall-cmd --zone="$zone" --remove-service=ipp
    echo "Sharing is off."
    ;;
*) echo "Usage: $0 [on|off]" >&2; exit 2 ;;
esac
