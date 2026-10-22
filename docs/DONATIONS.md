# Omascope PayPal support

The donation button needs a PayPal.Me or PayPal-hosted donation URL controlled by the maintainer. No destination has been assumed from a username or email address.

After obtaining the link from your PayPal account, run:

```bash
python3 scripts/set-donation-link.py 'https://www.paypal.com/donate/?hosted_button_id=YOUR_BUTTON_ID'
# Or use your real https://paypal.me/... link.
```

The helper updates the README's “Buy me a coffee” badge and `.github/FUNDING.yml` (GitHub's Sponsor button). It does not create a PayPal account, change financial settings, or initiate a payment. Verify the destination in a browser before publishing.

A coffee is voluntary support for development, not a purchase requirement or a claim of charitable/tax-deductible status. PayPal eligibility, supported receiving methods, and fees depend on the account and country; check those with PayPal.
