# Checkout Session metadata does not land on the PaymentIntent or the Subscription

A Checkout Session has its own `metadata` map. Stripe stores that map on the Session. It does not copy the map onto the PaymentIntent created for `mode=payment`, and it does not copy the map onto the Subscription created for `mode=subscription`.

The metadata guide states the rule as: an object's metadata does not automatically copy to related objects. The exceptions that do copy are a PaymentIntent onto its Charge, a Payment Link onto the Checkout Session, a Subscription onto `parent.subscription_details.metadata` of the Invoice, and a Subscription onto an Invoice line item whose type is `subscription`. Checkout Session to PaymentIntent is not in that list. Checkout Session to Subscription is not in that list.

If the only place you set `offer`, `route`, or `ref` is the top-level `metadata`, then `checkout.session.completed` has the map and `payment_intent.succeeded` does not.

## Where each map is stored

| Field you set | Object that stores it |
| --- | --- |
| `metadata` | The Checkout Session. This is the map on `checkout.session.completed`. |
| `payment_intent_data.metadata` | The PaymentIntent, for a Session in `payment` mode. |
| `subscription_data.metadata` | The Subscription, for a Session in `subscription` mode. |

`payment_intent_data` is a subset of the parameters passed when Checkout creates the PaymentIntent for a payment-mode Session. `subscription_data` is the subset passed when Checkout creates the Subscription for a subscription-mode Session.

Send `payment_intent_data` only when `mode` is `payment`. Send `subscription_data` only when `mode` is `subscription`. If you build both child objects before the mode is chosen, delete the child that does not match the mode before the POST.

## The dual map

Use the same non-personal map in two places: on the Session, and on the child that matches the mode.

Payment mode:

```json
{
  "mode": "payment",
  "metadata": { "offer": "sku_14", "route": "catalog", "hop": "1", "ref": "00000000-0000-4000-8000-000000000000" },
  "payment_intent_data": {
    "metadata": { "offer": "sku_14", "route": "catalog", "hop": "1", "ref": "00000000-0000-4000-8000-000000000000" }
  }
}
```

Subscription mode:

```json
{
  "mode": "subscription",
  "metadata": { "offer": "sku_14", "route": "catalog", "hop": "1", "ref": "00000000-0000-4000-8000-000000000000" },
  "subscription_data": {
    "metadata": { "offer": "sku_14", "route": "catalog", "hop": "1", "ref": "00000000-0000-4000-8000-000000000000" }
  }
}
```

`ref` is an id you mint for that payment attempt. `hop` is the string `0`, `1`, or `2`. Values are strings. The sample `ref` above is a placeholder, not an id from a live payment.

Stripe limits: up to 50 keys, key names up to 40 characters, values up to 500 characters, and no square brackets in key names. Do not put bank account numbers or card details in metadata. Also leave out personal data: no email, no phone number, no postal address, no IP address, no wallet address, and no customer name. Do not use these key names: `ip`, `email`, `phone`, `wallet`, `payer`, `payTo`, `fromAddress`, `toAddress`, `source_ips`, `creation_ip`, `user_agent`, `raw_query`, `kya_sub`, `kya_hid`, `traceparent`, `nonce`, `userId`.

## What still does not receive the Session map

Setting `subscription_data.metadata` stores the map on the Subscription. It does not store that map on the PaymentIntent that pays the invoice. The invoice carries a one-time snapshot at `parent.subscription_details.metadata`. A later edit to the Subscription metadata does not change that snapshot. An invoice line item of type `subscription` shows the Subscription's current metadata.

A PaymentIntent metadata map is copied once onto the Charge. Later edits to the PaymentIntent metadata do not update the Charge. A Payment Link copies its metadata once onto the Checkout Session, and later edits to the Payment Link do not update that Session.

## Which webhook has which map

| Event | Map you can read |
| --- | --- |
| `checkout.session.completed` | Session `metadata`, including the top-level map. |
| `payment_intent.succeeded` | PaymentIntent `metadata`, present when `payment_intent_data.metadata` was set. |
| `customer.subscription.created` | Subscription `metadata`, present when `subscription_data.metadata` was set. |

Read the event that matches the object you set. Do not expect `payment_intent.succeeded` to repeat the Session map unless you also set `payment_intent_data.metadata`.
