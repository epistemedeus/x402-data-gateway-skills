# Cold buyer Playwright sweep

Role: Cold-Buyer-Playwright-Sweep (Root Plan 35 P4-A).

Audience: Opus and Cash & 5472 Engineer.

This file records what a cold buyer could do in Chromium on the live public sites https://ein.llc and https://samedaydesk.com. It is a journey record. It is not a demand count and it is not a revenue count. No `X-Pilot-QA: 1` header was sent. No account was created. No card number, expiry, or CVC was entered. No Pay control was clicked. No wallet payment was approved.

## Result

SameDayDesk shows the five requested offers on the homepage, plus one extra buy card at 249 USD. The 149 USD and 349 USD buy controls stop on a create-account page. The 499 USD, 999 USD, 249 USD, and 100 USD/mo controls reach a Stripe live-mode payment page after "Continue to pay". The charge itself was not submitted, so the charge step is insufficient-evidence.

EIN full service and EIN-only both stop on a create-account page that already shows the order total. The pay step described on that page was not reached, so the charge step is insufficient-evidence.

Measured largest contentful paint (LCP) on the site pages stayed under 2.5 seconds. The slowest measured value was 512 ms. No console error and no HTTP status of 400 or higher was recorded.

## How this was run

| Item | Value |
| --- | --- |
| Main pass start | 2026-12-10T10:05:29.607Z |
| Main pass end | 2026-12-10T10:10:34.906Z |
| Empty-field check follow-up file time | 2026-12-10T10:13:06.710796Z |
| Mobile menu account-link pass finished by | 2026-12-10T10:14:47Z |
| Browser | Playwright 1.57.0, Chromium 143.0.7499.4, headless |
| Desktop | 1440 x 900, `deviceScaleFactor` 1, desktop Chrome UA |
| Mobile | 375 x 812, `deviceScaleFactor` 2, `isMobile` true, mobile Chrome UA |
| Header `X-Pilot-QA` | not sent |
| Contact address typed into a form | not typed |
| Repo base at branch creation | `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a` |

Slow LCP means a measured LCP above 2500 ms. Poor LCP means above 4000 ms. Those cutoffs are the usual web-vitals bounds used as labels here. They are not a site-published SLO.

LCP for a buy journey was read on the merchant page before the Stripe hop. Stripe-page LCP is not measured. That gap is insufficient-evidence for Stripe render time.

Page text in this file uses ASCII punctuation. A non-ASCII dash or arrow on the live page is written here with a hyphen or `->`.

Stripe session ids and the Stripe publishable key seen in a frame hash are omitted.

Evidence classes used below: `LIVE` for a browser observation in this run, and `insufficient-evidence` where the next step was not taken because it would submit an account, an email, or a payment.

## SameDayDesk

Homepage title, both viewports: "SameDayDesk: make your business usable by AI."

The pricing grid is on the homepage. These buy links were visible at both viewports and were clicked from the homepage.

| Offer asked for | Visible price label | Control text | Href path and query | Where the click landed |
| --- | --- | --- | --- | --- |
| 149 USD | 149 USD | Buy, then 149 USD | `/checkout?offer=agent_workflow` | Create-account page |
| 349 USD | 349 USD | Buy, then 349 USD | `/checkout?offer=agent_mcp_server` | Create-account page |
| 499 USD | 499 USD | Buy, then 499 USD | `/care/buy?offer=machine_payment_route` | Care page, then Stripe |
| 999 USD | 999 USD | Buy, then 999 USD | `/care/buy?offer=agent_storefront` | Care page, then Stripe |
| 100 USD/mo | 100 USD/mo | Start, then 100 USD/mo | `/care/buy?offer=keep_it_working` | Care page, then Stripe |
| Extra grid card | 249 USD | Buy, then 249 USD | `/care/buy?offer=agent_front_door` | Care page, then Stripe |

The 249 USD card sits in the same grid. It was exercised so the grid's buy controls were all followed. It is not one of the five named offers.

### 149 USD and 349 USD: account wall

Evidence class: `LIVE` through the account form. Charge step: `insufficient-evidence`.

Both viewports.

1. Open https://samedaydesk.com/.
2. Click the buy link for that offer.
3. The document response for `/checkout?offer=agent_workflow` or `/checkout?offer=agent_mcp_server` was HTTP 200. No 3xx document response was recorded.
4. The address bar then showed `/signup?offer=<offer>&next=/checkout?offer=<offer>`.
5. Title stayed "Checkout | SameDayDesk". The heading was "Create your account".
6. Visible offer line: "Hand one job to AI | 149 USD" or "Put your app inside ChatGPT and Claude | 349 USD".
7. Fields: email (required, empty, label Email) and password (required, empty, new-password, placeholder "At least 8 characters").
8. Buttons: "Continue with Google" and "Create account". Neither was clicked.

The pay step after account creation was not opened.

Header "Get started" on desktop goes to `/signup` with no offer query. That is a different entry from the 149 and 349 buy links, which keep the offer on the signup URL.

### 499, 999, 249, and 100 USD/mo: Stripe payment page

Evidence class: `LIVE` for the redirect, the amount, and the payment surface. Charge step: `insufficient-evidence`.

Both viewports, from the homepage buy or start control.

The care page loaded with HTTP 200. "Continue to pay ..." was enabled. The receipt email field was empty and not required. Clicking "Continue to pay" with that empty field moved the browser to Stripe Checkout on host `checkout.stripe.com`, path prefix `/g/pay/`. The session id is omitted. The URL used Stripe live mode. The Stripe document response was HTTP 200. No 3xx document response was recorded for that hop. The request that created the session was not captured, so the mint call itself is insufficient-evidence.

Stripe.js frames were present, including a Google Pay frame and a Klarna frame. The publishable key in a frame hash is omitted.

Visible amounts on the Stripe page, both viewports:

| Offer | Care-page button | Stripe heading and amount |
| --- | --- | --- |
| 499 USD | Continue to pay 499 USD | Get paid by AI agents, $499.00 |
| 999 USD | Continue to pay 999 USD | A shop AI agents can buy from, $999.00 |
| 249 USD | Continue to pay 249 USD | One line for your customers' AI, $249.00 |
| 100 USD/mo | Continue to pay 100 USD | Subscribe to Keep it working, $100.00 per month |

The 100 USD/mo care page also says "100 USD each month" and "Billed monthly. Cancel future renewals from your receipt." The continue button says "Continue to pay 100 USD" and does not repeat "/mo". The Stripe page is the one that says "per month".

The desktop 499 screenshot showed a contact email field (placeholder you@example.com), a Card payment-method row, wallet buttons, and a Pay button. Pay was not clicked. Card number fields were not filled. The same stop was used on every Stripe page in this run.

Mobile Stripe screenshots are 750 x 1624 image pixels because the CSS viewport is 375 x 812 at scale 2. A wide blue control sat on the bottom edge:

| Mobile Stripe page | Visible height of the wide blue control |
| --- | --- |
| 499 USD | 95 image px, 47.5 CSS px, fully inside the viewport |
| 249 USD | 95 image px, 47.5 CSS px, fully inside the viewport |
| 999 USD | 37 image px, 18.5 CSS px, cut by the bottom edge |
| 100 USD/mo | 25 image px, 12.5 CSS px, cut by the bottom edge |

On the 999 USD and 100 USD/mo mobile payment pages, most of a control the size of the 499 USD bottom control sits below the 812 CSS-pixel viewport. The amount text itself was in view.

### USDC and bank transfer

Evidence class: `LIVE` for the disabled controls. The enabled payment step: `insufficient-evidence`.

On each care page, "Pay with USDC" was in the DOM and `disabled` while the receipt email was empty. On the 100 USD/mo page, "Pay by bank transfer" was also `disabled`, and "Email for your invoice" was a second email field with `required` true and an empty value. No email was typed, so those buttons were not activated. A click attempt waited on the disabled control and timed out. That timeout is the disabled state, not a separate server error.

### Get started, Sign in, and Check it free

Evidence class: `LIVE`.

Desktop, from the header, no menu:

- "Get started" landed on https://samedaydesk.com/signup. Heading "Create your account". Email and password empty. "Create account" was not clicked.
- "Sign in" landed on https://samedaydesk.com/login. Heading "Welcome back". "Sign in" was not clicked.

Mobile, 375 x 812:

- The header shows Menu. The first screen of the open menu lists Services, How it works, Free tool, Agent payments, Receipts, and an agent-instruction block. Sign in and Get started are not on that first screen.
- A `display: none` Sign in and Get started pair also exists in the DOM. The first scripted click targeted that hidden pair and timed out. That timeout is a selector miss.
- The visible pair, after the menu is open, has its top at y=833.25 CSS pixels, which is below the 812 CSS-pixel viewport. Each control is 48 CSS pixels tall. `scrollIntoView` moved them to about y=738, inside the viewport.
- Clicking the visible Get started then landed on `/signup`. Clicking the visible Sign in landed on `/login`. This second pass finished by 2026-12-10T10:14:47Z.

"Check it free" is a submit button beside a text field with placeholder `yourwebsite.com`. The field was left empty.

- Mobile and desktop clicks left the URL at https://samedaydesk.com/.
- Desktop follow-up: the field was not `required`, `validationMessage` stayed empty, and `aria-invalid` stayed unset.
- A completed free check was not observed. That result is insufficient-evidence.

A "Send the task" submit button is on the desktop homepage. It was not clicked. That path is not in this sweep.

## EIN.LLC

Homepage title, both viewports: "EIN.LLC : US company and EIN in days, no SSN needed."

Visible prices on the homepage and on https://ein.llc/pricing :

- Full service: was 479 USD, now 299 USD, plus a state filing fee.
- EIN only: was 199 USD, now 149 USD.
- Banner text includes "you save 180 USD", "until December 31, 2026", and "22 days left".

Default calculator, both viewports, state select of 51 options, selected Wyoming:

- Full service 299 USD
- State filing fee 100 USD
- Total 399 USD

Changing that select to Delaware, both viewports, without submitting:

- Selected label became Delaware.
- State filing fee 110 USD.
- Total 409 USD.
- The GET STARTED href changed from `state=WY` to `state=DE` and kept `from=/pricing`.
- The ORDER EIN ONLY href stayed the EIN-only signup URL and did not pick up the state.

Other selects seen on `/pricing`, left at their defaults: `entityType` "Single-member LLC" (3 options), `ownerResidency` "Outside the US" (2 options), `formationState` "Wyoming" (51 options). The other option labels were not enumerated.

### Full service

Evidence class: `LIVE` through the account form and the quoted total. Charge step: `insufficient-evidence`.

Clicks that landed here, both viewports:

- Homepage "START YOUR COMPANY"
- Homepage "GET STARTED" in the pricing block
- Pricing page "GET STARTED" (this one uses `from=/pricing`)

The signup page shows:

- Heading "US company, EIN and bank introduction"
- "An LLC in Wyoming"
- "Service was 479 USD 299 USD"
- "Wyoming filing fee 100 USD"
- "Total 399 USD"
- "FOUNDER PRICE UNTIL DECEMBER 31, 2026"
- "You can choose another state in your details; the total follows it."
- "You pay after you review your details."
- Later copy says "Pay. Then we file your company."

Account fields: language select default English (56 options), email required and empty, password required and empty. Buttons: "CONTINUE WITH GOOGLE" and "SIGN UP". Neither was clicked. The review-and-pay screen was not opened.

### EIN only, 149 USD

Evidence class: `LIVE` through the account form and the quoted total. Charge step: `insufficient-evidence`.

Homepage "ORDER EIN ONLY", both viewports, landed on `/signup` with `service=ein-only` in the `next` query. The pricing page exposes the same href. That pricing-page control was recorded and was not given a separate click.

The signup page shows:

- Heading "EIN application"
- "Service was 199 USD 149 USD"
- "Total 149 USD"
- "FOUNDER PRICE UNTIL DECEMBER 31, 2026"
- "Pay. Then we file Form SS-4 with the IRS."
- "You pay after you review your details."

Same account form as full service. It was not submitted. The pay step was not opened.

### Login and pricing entry

Evidence class: `LIVE`.

- "See pricing" on the homepage landed on https://ein.llc/pricing with HTTP 200. Title: "Pricing : 299 USD + state fee : EIN.LLC".
- "LOG IN" landed on https://ein.llc/login?lang=en. Heading "Welcome back". Email and password empty. "SIGN IN" and "CONTINUE WITH GOOGLE" were not clicked. "Forgot Password?" was not clicked.

## Console, network, LCP, layout

Evidence class: `LIVE` for the counts below.

Across the main pass:

- Console errors: 0
- Page errors: 0
- HTTP responses with status 400 or higher: 0
- `X-Pilot-QA` on any outgoing request: not seen

Some requests failed with `net::ERR_ABORTED` and no status code. The paths were `https://samedaydesk.com/api/pulse/journey`, `https://ein.llc/api/journey/events`, and a Google Analytics collect URL. The same abort appears when a navigation starts and when the browser context closes. Calling these user-visible 4xx failures would go past the evidence. They are insufficient-evidence of a broken request.

Measured LCP, merchant documents only, in milliseconds:

| Page | Mobile | Desktop |
| --- | ---: | ---: |
| samedaydesk.com home | 424 | 512 |
| samedaydesk.com signup after 149 buy | 320 | 324 |
| samedaydesk.com signup after 349 buy | 316 | 292 |
| samedaydesk.com care page 499 | 244 | 100 |
| samedaydesk.com care page 999 | 248 | 420 |
| samedaydesk.com care page 100 USD/mo | 320 | 276 |
| samedaydesk.com care page 249 | 240 | 284 |
| samedaydesk.com /signup from header | not in first pass | 416 |
| samedaydesk.com /login from header | not in first pass | 396 |
| ein.llc home | 192 | 208 |
| ein.llc full-service signup | 200 | 312 |
| ein.llc EIN-only signup | 288 | 284 |
| ein.llc /pricing from the banner | 80 | 136 |
| ein.llc /pricing direct | 432 | 176 |
| ein.llc /login | 188 | 252 |
| ein.llc homepage GET STARTED signup | 184 | 216 |

No measured LCP was above 2500 ms. None was slow, and none was poor, under the cutoffs in this file.

Layout:

- In-viewport hit tests did not find a primary control covered by another element.
- Document horizontal overflow was 0, or -10 CSS pixels on some SameDayDesk desktop pages (`scrollWidth` slightly under `clientWidth`). That is not a horizontal scrollbar.
- ein.llc mobile had one empty `p` box at top 8219 with left 337 and right 562, past the 375 CSS-pixel width. The document did not gain horizontal scroll. It did not cover a control in the viewport.
- The mobile menu account links and the mobile Stripe blue control, described above, are the viewport-clip findings.

## Stopping points

| Journey | Stop | Charge step |
| --- | --- | --- |
| SameDayDesk 149 and 349 | Create-account form | insufficient-evidence |
| SameDayDesk 499, 999, 249, 100 USD/mo | Stripe payment page, Pay not clicked | insufficient-evidence |
| Pay with USDC | Button disabled, email not typed | insufficient-evidence |
| Pay by bank transfer | Button disabled, invoice email not typed | insufficient-evidence |
| Google sign-in on either site | Button visible, not clicked | insufficient-evidence |
| EIN full service and EIN only | Create-account form, pay-after-review copy only | insufficient-evidence |
| Check it free | Empty field, no completed check | insufficient-evidence |
| Send the task | Control not clicked | insufficient-evidence |
