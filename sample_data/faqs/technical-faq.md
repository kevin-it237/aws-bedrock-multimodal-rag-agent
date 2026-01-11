# Technical FAQ

## System Requirements

### What are the browser requirements?
Supported browsers:
- Google Chrome (latest 2 versions)
- Mozilla Firefox (latest 2 versions)
- Microsoft Edge (latest 2 versions)
- Safari (latest 2 versions)

Note: Internet Explorer is not supported.

### What are the mobile app requirements?
**iOS App:**
- iOS 14.0 or later
- iPhone 8 or newer
- iPad (5th generation) or newer

**Android App:**
- Android 10.0 or later
- 4GB RAM minimum
- Google Play Services required

### Is there a desktop application?
Yes, we offer desktop apps for:
- Windows 10/11 (64-bit)
- macOS 11 (Big Sur) or later
- Linux (Ubuntu 20.04+, Fedora 34+)

Download from Settings > Applications > Desktop Apps.

## API and Integrations

### How do I get API credentials?
To generate API credentials:
1. Log in to your account
2. Navigate to Settings > API Access
3. Click "Generate New API Key"
4. Copy and securely store your API key and secret
5. Set appropriate permissions for the key

Note: API access requires Professional plan or higher.

### What are the API rate limits?
Rate limits by plan:

| Plan | Requests/Minute | Requests/Day |
|------|-----------------|--------------|
| Starter | 100 | 10,000 |
| Professional | 1,000 | 100,000 |
| Enterprise | 10,000 | 1,000,000 |

Rate limit headers are included in all API responses.

### How do I set up webhooks?
To configure webhooks:
1. Go to Settings > Integrations > Webhooks
2. Click "Add Webhook"
3. Enter your endpoint URL (must be HTTPS)
4. Select events to subscribe to
5. Optionally add a secret for signature verification
6. Test the webhook connection
7. Save the configuration

Webhook payload format and event types are documented at docs.acme-enterprise.com/webhooks.

### What authentication methods does the API support?
Supported authentication:
- **API Key**: Header-based authentication (X-API-Key)
- **OAuth 2.0**: For user-delegated access
- **JWT**: Short-lived tokens for secure integrations
- **HMAC**: Request signing for high-security applications

## Performance and Reliability

### What is your uptime SLA?
Uptime commitments by plan:

| Plan | SLA | Service Credits |
|------|-----|-----------------|
| Starter | 99.5% | None |
| Professional | 99.9% | 10% for each 0.1% below SLA |
| Enterprise | 99.99% | 25% for each 0.01% below SLA |

Current status: status.acme-enterprise.com

### How do you handle data backups?
Our backup strategy:
- **Frequency**: Continuous replication + daily snapshots
- **Retention**: 30 days (90 days for Enterprise)
- **Location**: Geographically distributed backup sites
- **Recovery**: Point-in-time recovery available
- **Testing**: Monthly backup restoration tests

### What is your disaster recovery plan?
DR capabilities:
- **RPO (Recovery Point Objective)**: < 1 hour
- **RTO (Recovery Time Objective)**: < 4 hours
- **Failover**: Automatic failover to secondary region
- **Testing**: Quarterly DR drills

Enterprise customers can request custom DR configurations.

## Troubleshooting

### The application is loading slowly. What should I do?
Try these steps:
1. Clear browser cache and cookies
2. Disable browser extensions
3. Check your internet connection speed
4. Try a different browser
5. Check our status page for incidents
6. Contact support if issues persist

### I'm getting a 403 Forbidden error
This error typically means:
- Your session has expired (log in again)
- You don't have permission for that resource
- Your IP has been blocked (contact support)
- Your account is suspended

Check your permissions in Settings > Users & Permissions.

### I can't upload files. What's wrong?
Common upload issues:
- **File too large**: Check plan limits (Starter: 100MB, Pro: 500MB, Enterprise: 5GB)
- **Invalid format**: Verify file type is supported
- **Storage full**: Check available storage in Settings
- **Network timeout**: Try a smaller file or faster connection

### Data isn't syncing correctly
Sync troubleshooting:
1. Check your last sync time in Settings > Sync Status
2. Force a manual sync using the refresh button
3. Verify integration credentials are valid
4. Check for sync errors in the activity log
5. Contact support with sync error details

## Data Management

### How do I export my data?
To export data:
1. Go to Settings > Data Management > Export
2. Select data types to export
3. Choose format (CSV, JSON, or XML)
4. Click "Start Export"
5. Download link sent to your email (valid 24 hours)

Large exports may take several hours.

### What is the data retention policy?
Default retention periods:
- **Active data**: Indefinite while account is active
- **Deleted items**: 30 days (recoverable)
- **Audit logs**: 2 years
- **Analytics data**: 13 months

Enterprise customers can configure custom retention.

### Can I import data from another platform?
Yes, we support imports from:
- Salesforce
- HubSpot
- Microsoft Dynamics
- Zoho
- CSV/Excel files
- Custom API imports

Use our Import Wizard at Settings > Data Management > Import.

## Security

### How do I enable two-factor authentication (2FA)?
To enable 2FA:
1. Go to Settings > Security > Two-Factor Authentication
2. Choose authentication method (Authenticator app, SMS, or hardware key)
3. Scan QR code or enter setup key
4. Enter verification code
5. Save backup codes securely

We recommend using an authenticator app for best security.

### How do I set up SSO?
SSO configuration (Enterprise plan):
1. Navigate to Settings > Security > Single Sign-On
2. Select your identity provider (Okta, Azure AD, Google, etc.)
3. Enter IdP metadata URL or upload metadata XML
4. Configure attribute mappings
5. Test SSO connection
6. Enable for your organization

Contact support for help with SSO setup.

### What encryption is used?
Encryption standards:
- **At rest**: AES-256 encryption
- **In transit**: TLS 1.3
- **Key management**: AWS KMS with customer-managed keys (Enterprise)
- **Database**: Transparent data encryption
- **Backups**: Encrypted with separate keys
