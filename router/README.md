# MikroTik setup (RouterOS 7.1 or newer)

1. Set up the hotspot with IP > Hotspot > Hotspot Setup.
2. Enable the `www-ssl` service with a certificate. The REST API needs it.
3. Create a router user just for this system, with only the rights it needs
   (read, write, rest-api), and limit it to your server's address.
4. Add your portal's domain to the hotspot walled garden.
5. Edit `login.html` and upload it to the router's `hotspot` folder.
6. On the server set `ROUTER_URL`, `ROUTER_USER`, `ROUTER_PASSWORD` and,
   for a self-signed certificate, `ROUTER_CA_FILE`.

The server must be able to reach the router. If it is hosted online, connect
the two with a VPN such as WireGuard. Never expose the router's management
ports to the internet.
