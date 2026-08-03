# NimbusCart — Common Error Codes

- **ERR-4012** — Payment gateway timeout. Ask the customer to retry after 30 seconds. If it persists, the charge did **not** go through; no order was created.
- **ERR-4033** — Card declined by the issuing bank. The customer should contact their bank; NimbusCart cannot override a bank decline.
- **ERR-5001** — Login/authentication failure. Reset the password from the account page; lockout clears after 15 minutes.
- **ERR-7788** — Coupon code invalid or expired. Coupons are single-use and case-sensitive.
