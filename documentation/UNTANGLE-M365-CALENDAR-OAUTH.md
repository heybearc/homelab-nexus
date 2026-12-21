# Untangle — Microsoft Calendar OAuth (delegated)

Use a **separate** Entra app from the cloudigan-api mail daemon. That app uses **application** permissions (`Mail.Send`); calendar sync needs **delegated** `Calendars.Read` with user sign-in.

## 1. Register app (Cloudigan tenant)

1. [Azure Portal](https://portal.azure.com) → **Entra ID** → **App registrations** → **New registration**
2. **Name:** `Untangle Calendar`
3. **Supported account types:** **Accounts in any organizational directory** (multitenant)
4. **Redirect URI:** Web → `https://untangle.cloudigan.net/api/auth/microsoft/callback`
5. Register

Copy **Application (client) ID** and **Directory (tenant) ID**.

## 2. Client secret

**Certificates & secrets** → **New client secret** → copy value immediately.

## 3. API permissions (delegated)

**API permissions** → **Add permission** → **Microsoft Graph** → **Delegated permissions**:

| Permission | Purpose |
|------------|---------|
| `Calendars.ReadWrite` | Read + create/edit calendar events (capture) |
| `User.Read` | Identify signed-in account |
| `offline_access` | Refresh token (added automatically with openid) |
| `openid`, `profile` | Sign-in |

**Grant admin consent** for Cloudigan (green check for your org).

Other tenants (Thrive, Bethel, JW Pub) require **user consent** on first sign-in — works only if that org allows it.

## 4. Homelab `.env`

```bash
M365_CLIENT_ID=<untangle-calendar-app-client-id>
M365_TENANT_ID=<cloudigan-tenant-id>
M365_CLIENT_SECRET=<secret>
M365_CALENDAR_REDIRECT_URI=https://untangle.cloudigan.net/api/auth/microsoft/callback
UNTANGLE_SYNC_DATA=/opt/untangle-sync/data
```

Redeploy: `./scripts/ops/bootstrap-untangle.sh`

## 5. Connect accounts

1. Open https://untangle.cloudigan.net
2. **Microsoft calendars** → **Connect Thrive work** (or Cloudigan / Bethel / JW Pub)
3. Sign in with that org’s account (e.g. `callen@thrivenextgen.com`)
4. Accept consent if prompted

Tokens are stored in `untangle-sync/data/microsoft-accounts.json` (not in git).

## Troubleshooting

| Error | Fix |
|-------|-----|
| `AADSTS65001` / admin consent required | Thrive IT must allow user consent or grant admin consent for the app |
| `AADSTS700016` app not found in tenant | Normal for multitenant — user must complete consent flow |
| `invalid_client` | Wrong secret or client ID in `.env` |
| `redirect_uri mismatch` | Redirect URI in Entra must match `M365_CALENDAR_REDIRECT_URI` exactly |
| Connected but no events | Check untangle-sync logs: `pm2 logs untangle-sync` |

## Thrive locked-down tenants

If Thrive blocks third-party apps entirely, OAuth will fail at consent. Use the Mac calendar bridge: Calendar.app already has the Thrive account, and `scripts/install-apple-calendar-bridge.sh` in the untangle repo pushes that calendar to Untangle every 15 minutes (`lifeArea: thrive`). Subscribe Untangle ICS into Thrive Outlook only if you want the merged calendar inside Outlook; the work calendar itself stays native.
