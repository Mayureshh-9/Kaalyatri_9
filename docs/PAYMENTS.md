# Online payments with Razorpay

Customers can pay for a tour on the website through Razorpay (UPI, cards, net banking and wallets, as enabled on your Razorpay account). When no Razorpay keys are set, the website keeps the original request-only booking flow, so it is safe to deploy this before the account is ready.

## How a payment works

1. The customer fills in the booking form and clicks **Proceed to payment**.
2. The server creates the booking as *unpaid*, works out the amount itself (per-person price times everyone travelling), and creates a Razorpay order for that amount. The browser's amount is ignored.
3. Razorpay Checkout opens. The customer pays.
4. The browser sends Razorpay's signature to the server. The server checks it with the key secret, then asks Razorpay for the payment and checks the amount. Only then is the booking marked **paid**.
5. Razorpay also sends a webhook to the server. If the browser was interrupted, the webhook still marks the booking paid. Repeats of the same webhook change nothing.
6. The customer lands on the booking status page. It shows what the server has confirmed: paid, not completed (with a button to pay again), failed (with the bank's reason), refunded, or still being confirmed (checked every few seconds).

A booking is never marked paid because the browser says the payment succeeded.

**Booking statuses**

- `payment_status`: `unpaid` (no attempt yet), `pending` (order open or being confirmed), `paid`, `failed` (last attempt failed, booking kept), `refunded`.
- `status` (existing): a paid booking becomes `confirmed`, unless the departure no longer has enough seats. Then it stays `pending`, and the admin notes say so for staff.

## 1. Create the Razorpay account and test keys

1. Sign up at Razorpay and open the dashboard.
2. Switch on **Test Mode** (there is a toggle in the dashboard). Test mode uses fake money.
3. Go to **Account & Settings → API Keys** and click **Generate Test Key**.
   - The **Key ID** starts with `rzp_test_`.
   - The **Key Secret** is shown once. Copy it now.

## 2. Set the environment variables

Put these in `backend/.env` on your PC, and in the server's `.env` on Hostinger (see [DEPLOYMENT.md](DEPLOYMENT.md)). Leave the key values blank in any file you share.

```
RAZORPAY_KEY_ID=rzp_test_xxxxxxxxxxxx
RAZORPAY_KEY_SECRET=<key secret>
RAZORPAY_WEBHOOK_SECRET=<webhook secret, from step 3>
```

- `RAZORPAY_KEY_SECRET` must never reach the browser. The server never sends it.
- Restart the backend after changing these.

## 3. Create the webhook

Razorpay can only call a public HTTPS address. On your PC, `localhost` will not work; use the live site or a tunnel for testing.

1. In the Razorpay dashboard (test mode), go to **Account & Settings → Webhooks → Add New Webhook**.
2. **Webhook URL:** `https://yourdomain.com/api/payments/webhook`
3. **Secret:** create one and paste it into `RAZORPAY_WEBHOOK_SECRET`. It is different from the key secret.
4. **Active events:** tick `payment.captured`, `order.paid`, `payment.failed` and `refund.processed`.
5. Save, and keep the webhook **Active**. Razorpay disables a webhook that keeps failing, so check its delivery log after changes.

## 4. Test the whole flow (test mode)

Use the test card and UPI details that Razorpay publishes in its test-mode documentation. They change from time to time, so check there first.

Walk through these in order, on the live site with test keys:

1. **Successful payment.** Book a tour, pay with a test card. The status page should show *Payment received* with a Payment ID. The admin **Bookings** tab should show the booking as paid and confirmed.
2. **Failed payment.** Use a card that Razorpay's docs list as failing. The status page should show *Payment did not go through* with the reason. Click **Try payment again**: the same booking is reused, and no second booking appears.
3. **Closed checkout.** Open Checkout and close it with the X. The status page should show *Complete your payment*. Pay from there.
4. **Refresh during payment.** Reload the status page while it says *Confirming your payment*. It should carry on checking and then show the result.
5. **Duplicate verification.** Not something you can trigger from the browser on purpose. The automated tests cover it (`tests/test_payments.py`, repeated verification).
6. **Invalid signature.** Covered by the automated tests (a forged signature is refused and the booking stays unpaid).
7. **Webhook received many times.** If Razorpay's webhook page offers a resend for a delivered event, use it. Otherwise make the same request from the webhook's delivery log. The booking must not change twice, and the admin notes must not repeat.
8. **Payment succeeded but the browser was interrupted.** Pay, then close the tab before the success message. Within a minute, the status page (or the admin panel) should show the booking as paid, from the webhook.
9. **Pending, then successful.** Use a test method that stays pending, then complete it. The status page should keep showing *Confirming* until the success arrives.
10. **Retry after failure.** Covered by step 2.

**Refunds (admin):** open the admin **Bookings** tab, find the **Online payments** panel, click **Refund** on a paid row, check the amount, then **Confirm refund**. Only the main administrator can refund. The refund appears in the panel and in the booking's *Paid so far* figure. Once Razorpay's refund webhook arrives, the booking shows as refunded.

## 5. Go live (only after step 4 passes)

1. Complete Razorpay's business verification (KYC) in the dashboard. Live payments are not possible until it is approved.
2. Generate **live** keys (they start with `rzp_live_`). Replace the test keys on the server only.
3. Create a second webhook in **Live mode** with the same URL and events, and use its secret.
4. Make a small real payment for a test tour, check it, and refund it from the admin panel.
5. Confirm the refund and cancellation policy text on the site matches what you will do.

## Behaviour to know about

- **Amount.** Price per person (the departure price if the departure has one, otherwise the package price) times adults plus children. Children are not discounted, because the site has no children's rate. The full amount is paid online; there is no deposit option.
- **Seats.** Paying confirms the booking only if the departure still has the seats. If the seats have gone, the booking stays pending and the admin notes say the customer has paid and needs contacting.
- **Second payment on one order.** If a customer somehow pays twice for the same order, the second payment is not counted. The admin notes say which payment to refund.
- **Refunds are manual.** Cancelling a booking does not refund it automatically. Use the refund button.
- **No emails are sent** by the site. The status page and the admin panel are where customers and staff see progress.
- **Pay later.** On the booking page, *Send a request and pay later* keeps the original request flow for customers who prefer to talk first.

## If something goes wrong

- **"Online payment is not available right now"** on the booking page: the keys are missing or the backend was not restarted after adding them.
- **"We could not start the payment"**: Razorpay refused the request or could not be reached. Check the key ID and secret (test keys must be used with test mode on Razorpay) and the server's internet access.
- **Webhook shows errors in Razorpay's dashboard**: check the URL is `https`, the webhook secret matches `RAZORPAY_WEBHOOK_SECRET`, and that `journalctl -u kaalyatri` shows the requests arriving.
- **A payment shows in Razorpay but not on the site**: the webhook may be failing. Resend it from the Razorpay dashboard. The server's log will say why.

## Database changes

Migration `0006_online_payments` only adds columns and one table. It changes no existing values, except that bookings which staff had already marked as having money received offline (payment status *Completed* or *Received*) are shown as **paid**. Take a backup before running it (`alembic upgrade head`). Downgrading removes the new columns and the table, so the payment details would be lost; keep the backup.
