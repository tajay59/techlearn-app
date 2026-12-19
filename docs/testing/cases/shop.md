# Test cases: shop

Cases for PRD section 6.11 (SHOP-1, SHOP-2 and SHOP-4). The seed has three products: one out of stock, and one linked to a published tutorial. The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

## SHOP-1 Browse the catalogue

### TC-SHOP-01 Browse parts with prices and stock

*Proves* SHOP-1 · *Run* auto, J-16 · *As* anonymous · *Today* pass

1. Signed out, open `/shop`.

**Expected:** The three seed products are listed, each with its name, price, category, tags and stock status (In stock, or Backorder for the one out of stock). Prices show two decimals (today always with a `$` sign: the store currency is decided by Data Schema D-11 but not built).

### TC-SHOP-02 Filter and sort the catalogue

*Proves* SHOP-1 · *Run* auto, J-16 · *As* anonymous · *Today* pass

1. Choose a category; then In stock only; then Used in a tutorial; then Has bundle savings.
2. Search for part of a product's name; change the sort.
3. Choose Reset filters.

**Expected:** Each filter narrows the list to products that match all chosen filters; In stock only hides the backordered product; Used in a tutorial shows only the linked product. Filters that match nothing say "No products match your filters." Step 3 shows all three again.

### TC-SHOP-03 The shop takes no orders

*Proves* SHOP-1 (APD F-4) · *Run* auto, J-16 · *As* anonymous · *Today* fail (FLOW-2)

1. Signed out, open `/shop` for the first time in a fresh browser.

**Expected:** There is no cart, no checkout and no pre-filled demo items; nothing suggests an order can be placed (APD F-4: a catalogue until the store, PRD SHOP-6, is built). Today a cart starts with two demo parts, and Checkout empties it and says "Order submitted. Pickup at lab — 16:00 CET cutoff." although no order exists (FLOW-2).

## SHOP-2 From a part to its tutorials

### TC-SHOP-04 Open the tutorials that use a part

*Proves* SHOP-2 · *Run* auto, J-16 · *As* anonymous · *Today* pass

1. On `/shop`, open the tutorials listed on the linked product.

**Expected:** The product lists the published tutorial that uses it; choosing it opens the tutorial. Unpublished tutorials aren't listed.

### TC-SHOP-05 From a tutorial or the home page to a part

*Proves* SHOP-2 · *Run* auto, J-16 · *As* anonymous · *Today* fail (FLOW-16)

1. On the home page, choose a hardware card.

**Expected:** The shop opens showing that part. Today `/shop?sku=…` ignores the part and shows the whole catalogue (FLOW-16).

## SHOP-4 Manage products

### TC-SHOP-06 Add a product

*Proves* SHOP-4 · *Run* auto, J-16 · *As* admin, anonymous · *Today* pass since PR #60

1. As an admin, open Admin › Products and choose New product. Enter a SKU, name, category, price, stock status, a tag, a description, an image and a linked tutorial; choose Create product.
2. Signed out, open `/shop`.

**Expected:** Within a second, "Product created", and the product is listed in the admin page and in the shop, linked to the tutorial.

### TC-SHOP-07 Edit and remove a product

*Proves* SHOP-4 · *Run* auto, J-16 · *As* admin · *Today* pass since PR #60

1. Change the product's price and stock status; save changes.
2. Delete it, confirming "Delete product?".

**Expected:** "Product updated", then "Deleted"; the shop shows the new price and stock at once, and then no longer lists the product.

### TC-SHOP-08 A product with missing or wrong details

*Proves* SHOP-4 · *Run* auto, J-16 · *As* admin · *Today* pass

1. Create a product without a name, then with a negative price, then with a SKU already used.

**Expected:** Each is refused and nothing is saved: the first two in the form ("Check the form", with the field's message), the third by the server ("SKU '…' already exists", `409`).

### TC-SHOP-09 See the stock overview

*Proves* SHOP-4 · *Run* auto, J-16 · *As* admin · *Today* pass

1. Open Admin › Products and filter by In stock, then Backorder; search by SKU.

**Expected:** The counts and the list match the products' stock statuses; the search finds the product by its SKU.
