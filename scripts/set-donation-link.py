#!/usr/bin/env python3
"""Set Omascope's PayPal funding link without inventing a payment destination."""
import json,re,sys
from pathlib import Path
from urllib.parse import urlparse
root=Path(__file__).resolve().parents[1]
if len(sys.argv)!=2:raise SystemExit('Usage: set-donation-link.py HTTPS_PAYPAL_URL')
url=sys.argv[1];parsed=urlparse(url)
if parsed.scheme!='https' or parsed.hostname not in ('paypal.me','www.paypal.me','paypal.com','www.paypal.com') or parsed.username or parsed.password or any(c in url for c in '\n\r<>"()'):
    raise SystemExit('Use a valid HTTPS PayPal.Me or PayPal donation URL.')
if parsed.path in ('','/'):raise SystemExit('Use your payment link, not the PayPal home page.')
readme=root/'README.md';text=readme.read_text()
block='<!-- OMASCOPE_DONATION_START -->\n[![Buy me a coffee via PayPal](https://img.shields.io/badge/Buy_me_a_coffee-PayPal-0070ba?logo=paypal&logoColor=white)]('+url+')\n<!-- OMASCOPE_DONATION_END -->'
text,count=re.subn(r'<!-- OMASCOPE_DONATION_START -->.*?<!-- OMASCOPE_DONATION_END -->',lambda _:block,text,flags=re.S)
if count!=1:raise SystemExit('README donation section not found exactly once')
readme.write_text(text)
(root/'.github/FUNDING.yml').write_text('custom: ['+json.dumps(url)+']\n')
print('Omascope README donation badge and GitHub funding link configured. Verify the recipient before publishing.')
