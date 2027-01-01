# Pranjay – Ad Publish Checklist (ready to copy)

Last updated: 13 Dec 2026

## What is true on the site today

| Item | Value |
| --- | --- |
| Store | https://pranjay.com |
| Backend | https://pranjay-backend.onrender.com |
| Payment | Cash on Delivery (COD) |
| Delivery fee | ₹50 on orders below ₹1000 |
| Free delivery | Orders of ₹1000 and above |
| Christmas banner | Live on the home page, "Christmas Sale - Upto 70% Off" |
| Admin panel | Working: orders, products, users, banners, status change |

Do not write "Free delivery above ₹299" in any ad. The real limit is ₹1000.

## Step 1 – Storage and invoice: DONE (13 Dec, evening)

1. `SUPABASE_URL` was already in Render. `SUPABASE_KEY` was missing; it is now saved on `pranjay-backend` and the service was redeployed.
2. `GET /api/v1/admin/storage/status` (admin login) returns `"configured": true`, `"upload_ok": true`, `"mode": "supabase"`.
3. Banner upload tested: `POST /api/v1/admin/banners/upload-image` returned 201 with a Supabase URL, and the image opens (200, 239 KB).
4. Invoice tested: opening an order in Admin → Orders created the PDF and saved `invoice_url`. The file opens (200, 2.7 KB PDF).
5. Bug fixed: the local upload fallback made the folder with `mkdir(True, True)`, so every upload failed with "Failed to upload banner image". It now uses `parents=True, exist_ok=True`.

To check storage again at any time: open `/api/v1/admin/storage/status` while logged in as admin.

## Step 2 – Creative

Ready files in the project folder:

- `Christmas-Sale-1080x1080.jpg` – feed, square
- `Christmas-Sale-1920x640.jpg` – wide / story crop

Add these lines under the image text if you edit it (the creative has no price, COD or delivery line yet):

- `COD Available` – this is the biggest reason people order from a new site.
- `Pay only after delivery` – builds trust for new customers.
- `Register & get a free product on your first order` – drives sign-ups.
- `Free Delivery Above ₹1000`
- One real price, for example `Lipstick from ₹99` – a number beats "70% off".

## Step 3 – Ad copy (English)

Primary text:

> Christmas Sale is live 🎄 Up to 70% off on cosmetics, skincare and salon essentials.
> ✅ Cash on Delivery in Darbhanga (pay only after delivery)
> ✅ Free product when you register
> ✅ Free delivery above ₹1000
> ✅ Ships across India
> Order now at pranjay.com

Headline: `Christmas Sale – Up to 70% Off`
Description: `COD in Darbhanga · Free product on signup · Free delivery above ₹1000`
Button: `Shop Now`
Link: `https://pranjay.com/products`

## Step 4 – Ad copy (Hindi, Hinglish – better for this audience)

> 🎄 Christmas Sale – 70% तक छूट
> Cosmetics, skincare और salon products पर।
> ✅ Darbhanga में Cash on Delivery (delivery ke baad pay)
> ✅ Register karne par free product
> ✅ ₹1000 से ऊपर free delivery
> ✅ पूरे India में delivery
> अभी order करें – pranjay.com

## Step 5 – Campaign settings

| Setting | Value |
| --- | --- |
| Goal | Sales (website), or Traffic if Sales needs a pixel event |
| Budget | ₹94/day |
| Duration | 3–4 days, then look at the numbers |
| Placements | Automatic, but turn off Audience Network if cost per click is high |
| Location | India, or only the states you can ship to fast |
| Age | 18–45 |
| Interest | Cosmetics, skincare, makeup, beauty salon |
| Pixel | Check that the Meta pixel fires on `pranjay.com` – without it, Sales ads cannot optimise |

## Step 6 – Before you press Publish

- [ ] Funds added to the ad account (balance was ₹0.00)
- [ ] Instagram account connected to the Facebook Page
- [ ] Pixel event "Purchase" seen in Events Manager (place one test COD order)
- [ ] `https://pranjay.com` opens in 3 seconds on mobile data
- [ ] Product page shows price, COD and delivery time
- [ ] WhatsApp / phone support number visible
- [ ] One test COD order placed and shown in Admin → Orders

## Step 7 – What to watch, and when

- Day 1: check that the ad is "Active" and gets impressions. No impressions = payment or review problem.
- Day 2: cost per click. Above ₹8–10 in India for this niche is high.
- Day 3: add-to-cart and checkout starts in Events Manager.
- Day 4: if 0 orders from 100+ clicks, stop and change the creative, not the budget.
- Do not raise the budget before the first order. A thin margin means 2 orders a day is the break-even point.
