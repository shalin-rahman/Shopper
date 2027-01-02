# Shopper User Manual

[বাংলা সংস্করণ](USER_MANUAL.bn.md)

Shopper helps you sell, keep stock, follow dues and see your accounts. You use it in two ways:

- **Website**: for the office. All features.
- **Phone app**: for the counter. It sells even without internet.

Words in **bold** are names of menus and buttons. The website and the app work in English and বাংলা.

## Contents
1. [Getting started](#1-getting-started)
2. [Who can do what](#2-who-can-do-what)
3. [First-time setup](#3-first-time-setup)
4. [Products](#4-products)
5. [Selling on the website](#5-selling-on-the-website)
6. [Selling on the phone](#6-selling-on-the-phone)
7. [Customers and dues](#7-customers-and-dues)
8. [Suppliers and buying](#8-suppliers-and-buying)
9. [Stock](#9-stock)
10. [Expenses and accounts](#10-expenses-and-accounts)
11. [Reports and VAT](#11-reports-and-vat)
12. [Staff and branches](#12-staff-and-branches)
13. [Settings](#13-settings)
14. [Daily routine](#14-daily-routine)
15. [Problems and answers](#15-problems-and-answers)

## 1. Getting started

### Open your shop
1. Open the registration page (`/register`) of your Shopper server.
2. Fill in **Subdomain** (your shop code: small letters, numbers and hyphens), the business name, an admin username and a password of at least 8 characters. Easy passwords are refused.
3. Accept the terms and privacy notice, then press **Create shop**.
4. Some servers approve new shops first. Until then you cannot sign in.

Keep your shop code. You need it on the phone.

### Sign in
- **Website:** open your shop's address, enter **Username** and **Password**, press **Sign in**.
- **Phone:** enter **Shop code**, **Username** and **Password**. The first sign-in needs internet.

After several wrong tries you must wait a few minutes.

To change your password, use **Change password**. Your other devices are signed out. Press **Sign out** when you leave a shared computer.

## 2. Who can do what
| Role | Main work |
|---|---|
| Owner (Admin) | Everything, including branches. |
| Manager | Daily running: products, payments, staff, settings, Excel import. |
| Accountant | Office work: stock, buying, accounts, reports. |
| Cashier | Selling and the shift. |

You see only the menus your role and your shop's modules allow.

## 3. First-time setup
Do these once, in this order.

1. **Settings**: shop details, logo, what prints on invoices, VAT details, then **Save settings**.
2. **Staff**: add your people.
3. **Branches**: add them, if you have more than one shop.
4. **Products**: add them (section 4).
5. **Customers** and **Suppliers**: add them, with any **Opening due** (money already owed before you started).
6. **Accounting > Opening balances**: enter your cash, bank and mobile wallet money.

## 4. Products

### Add one product
**Products > Add product**. Give the SKU (your own code), English name and sell price. Add the Bangla name, barcode, unit, buying price, VAT %, **Reorder at** (the low stock warning) and other details as needed. Press **Save**.

To stop selling a product, **Deactivate** it.

### Add many products
- **Standard items:** **View catalog**, tick what you sell, **Add N items**. Give each a price, or it will not show on the phone.
- **Excel:** **Excel import > Download the template**, fill it, choose the file, check the result, **Save all**. Up to 1 MB and 2,000 rows a sheet. It also imports customers and suppliers.

### Other tools
- **Sizes and colours > Make variants**: one product in several sizes or colours.
- **Boxes and other packs**: sell or buy by the box. Say how many pieces are in it and its price.
- **Each piece has a serial number or IMEI**: for phones, fans and other goods with their own number. See "Serial numbers" in section 9.

### Price tags, so that selling is a scan
1. In **Products**, tick the items. If you tick none, every product on the page is printed.
2. Set **Copies of each**, choose the **Paper** and press **Print price tags**. A PDF downloads.
3. Print it at **100% (actual size)**, not "fit to page".

A tag shows the shop name, brand, English product name, SKU, price and a barcode (the product's barcode, or its SKU if it has none). Bangla names are not printed on tags. The phone scans a tag with **Scan Product**; on the website, a USB or Bluetooth barcode scanner can be used in **New invoice**.

| To print cheaply | You need | Good for |
|---|---|---|
| **A4 sheet (24 tags)** on plain paper, cut and taped | any printer or print shop | trying it out |
| **A4 sheet (24 tags)** on sticker paper, 3 × 8, 70 × 37 mm | any printer or print shop | a small shop |
| **Label printer**, 2 × 1 inch rolls | a thermal label printer (no ink) | tagging many items often |

- Before buying stickers or a printer, print one page on plain paper and scan it.
- If goods already have a factory barcode, no tag is needed: put that barcode on the product and scan the pack.
- For loose goods such as rice or dal, keep a printed sheet of tags at the counter.

## 5. Selling on the website

### Make a sale
1. **Invoices > New invoice**.
2. Scan the product, or type its name and press Enter. **Add your own item** is for something not in your list.
3. Choose the customer, or leave it as a walk-in. For a new customer, choose **New customer** and give the name and phone; the lines stay. Add a discount or note if needed.
4. Choose one:
   - **Sell and take payment**: enter **Paid now**. If you leave it empty, the sale is on credit.
   - **Save draft**: finish later, then **Issue**.

### After the sale
| To do this | Use |
|---|---|
| Receive more money | **Take payment** (Cash, bKash, Nagad, Rocket, Bank or Card) |
| Take a payment by Bangla QR | In **Take payment**, choose the method and amount: your shop's QR appears with the amount in it. Check that the money has arrived before you save |
| Take goods back | **Return**: choose product, quantity and reason |
| Give money back | **Refund** |
| Fix a wrong invoice | Correct it and **Save correction**. The old one is cancelled and a new number is made. The correction counts on the old invoice's date. |
| Stop an invoice | **Cancel invoice**. A till sale stops counting on the phone when you pull down on its home screen (or at its next product refresh). |
| Send a pay link | **Copy pay link** or the QR code |

You can print the invoice (Mushak 6.3 for VAT shops) and a delivery challan. A large sale may need the buyer's BIN, NID or TIN: **Add buyer number**.

A sale above a customer's credit limit needs a manager: **Issue above the limit**.

### Advance on a sale (VAT shops)
1. Make the sale and press **Save draft**.
2. On the draft, press **Advances**, enter the amount and how it was paid, then **Take advance**. VAT on it is counted now; print its Mushak 6.3 from the list.
3. **Issue** the sale when the goods go. The advance comes off what is due and off the VAT.

A draft holding an advance cannot be cancelled. A manager presses **Give back** first.

### Quotations
1. On **Invoices**, fill in the new invoice form and press **Save as quotation**. No stock is taken and nothing is counted as sold.
2. On **Quotations**, press **PDF** to print it or send it to the customer.
3. When the customer agrees, press **Make invoice**. It makes a draft at the quoted prices; **Issue** it on **Invoices**. A quotation can become an invoice only once, unless that invoice is cancelled.

After its last valid day a quotation shows **Expired**. You can still make the invoice, but you are asked first.

### Online orders
1. In **Settings**, turn on **Take orders online**. For home delivery also turn on **Deliver to the customer** and set the fee and its VAT.
2. Mark the products to show in **Products** (the marketplace switch), then share your shop page: your shop's address followed by `/shop`.
3. Customers order with their name and mobile number, without an account. They pay nothing yet.
4. Open **Orders**. Call the customer, then **accept** (an invoice is made and stock goes down) or **reject**.
5. Mark the order as it moves. Take payment on the invoice, or send its pay link.

### Shifts
- **Open shift** and enter the cash at the start.
- At the end, count the cash and **Close shift**. Shopper shows the expected cash and the difference.
- **Day-end report** can be printed or saved to Excel.

## 6. Selling on the phone
The bottom bar has **Home**, **Products**, **Cart**, **Reports** and **Settings**.

### Before you start
Sign in with internet so that products and prices download. To get new prices later, use **Refresh**. If something looks wrong, use **Download all products again**. Selling with old prices is possible; the app tells you their age.

### Make a sale
1. Tap **New sale**, or **Scan Product** to point the camera at a price tag. You can also type the code. A scan adds the product at once, unless you must choose a size or a quantity; the cart button on the scan screen opens the cart.
2. Open **Cart**. Change quantities, a price (for this sale only) or add a discount.
3. Press **Checkout** and choose the payment method: Cash, bKash, Nagad, Rocket, Bank Card or On Credit. Customer and order notes are folded; tap the heading to open one.
4. For cash, type **Money received** (the first digit replaces the total), or tap the exact total, ৳500 or ৳1000, to see the change. If it is less than the total, the rest is recorded as due.
5. For credit, choose a customer or give a name and phone.
6. For bKash, Nagad or Rocket, the screen shows your shop's Bangla QR with the amount, if it is set in **Settings** on the website. The customer scans it with a bank or wallet app. Check that the money has arrived: the app cannot see it.
7. Press **Place Order & Print Receipt**.

A discount above the cashier's limit needs a manager's approval, with internet.

If a product has a warranty, the receipt and the bill show its length and the day it ends.

If a product has serial numbers, scan or type them at checkout. You can leave them empty and sell; then write them on the web under **Serial numbers**. The receipt shows the numbers.

### Hold a sale
When a customer goes to fetch something, press **Hold this sale** under the products in the cart. You may write a note, such as the customer's name. Then serve the next customer.

Press **Held sales** to see the sales you set aside, and tap one to bring it back with its customer and discount. If the cart is not empty, it is held first. The app tells you if a price has changed or a product is no longer sold.

Held sales stay on this phone only and do not change your stock. **Logging out deletes them.**

### Selling without internet
Sales are saved on the phone and sent when the internet comes back. A bar at the top of the app shows how many sales are waiting, and says when the server cannot be reached; tap it to send them. You can also use the sync button in **Reports**.

- **Not synced** on the home screen should be 0 at the end of the day.
- **Do not uninstall the app or delete its data while sales are not synced.** They are lost for good.
- **Logout** warns you if sales are not sent. Sync first.
- If the server refuses a sale, read the message, fix the cause (for example, receive the stock on the website) and **Retry**.

### Receipt printer
Pair a 58 mm or 80 mm Bluetooth printer in the phone's Bluetooth settings. Then in **Settings > Thermal Printer** press **Scan Printers**, choose it, set **Paper width** and press **Test Print**. If the scan says Bluetooth is off, turn it on and scan again; if it says Bluetooth cannot be used, allow Location (or Nearby devices) for the app in the phone settings.

### Also on the phone
- **Shift**: open with the cash in the drawer, close with the cash counted.
- **Stock adjustment** (managers): record damaged, expired, gift or returned goods.
  If the home screen says stock changes wait for a manager, a manager signs in on that phone. If it says the server did not accept them, they stay on the phone and are tried again.
- **Reports**: sales, VAT and stock summaries. The phone keeps recent sales only; see older ones on the website.

## 7. Customers and dues
- **Customers > Add customer**: name, phone, type (retail or wholesale) and credit limit. The code may be left empty; the next one is given.
- **Record collection**: money received against a due.
- **Statement**: a PDF of the customer's account, in Bangla or English.
- **WhatsApp** and **SMS** under a due (here and on **Reports > Due list**): open a reminder with the customer's name, the amount and your shop's name written in. You read it and send it yourself. The links show only for a customer with a mobile number.

A shop sets a default credit limit in Settings. Each customer can have their own, or no credit.

## 8. Suppliers and buying
1. **Suppliers > Add supplier**.
2. **Procurement > New purchase order**.
3. When goods arrive, press **Receive**: enter the supplier's invoice number, quantities, VAT and other costs. If less comes, receive what came; **Close the rest** if no more will come.
4. **Record payment** when you pay. You can pay in advance.
5. **Record return** to send goods back.

### VAT you keep back from a supplier (Mushak 6.6)
Only for a VAT registered shop that must deduct VAT at source.

1. On **VAT kept back**, choose the supplier. The supplier needs a BIN.
2. Press **Use** beside an invoice, or type the Mushak 6.3 number, date, value and VAT. Check the amount you keep back, then **Save**. You now owe the supplier that much less.
3. After the VAT is in your return or paid to the treasury, press **Issue certificate** and give the supplier the PDF.

To correct a mistake, a manager uses **Cancel entry** on that payment under **Procurement**; then record it again. The list for a period can be saved as Excel or PDF. A VAT consultant has not confirmed this form yet, so ask yours before you give one.

## 9. Stock
**Inventory** shows what you have and its movement log.

| To do this | Use |
|---|---|
| Add stock without a purchase order | **Receive stock** |
| Record damaged, lost, expired, gift or bonus goods | **Record adjustment** |
| Move stock between branches | **Branch transfer** |
| See goods near expiry | **Expiry** |

### Count your stock
1. **Start a count**.
2. Enter what you count and **Save counts**. Empty lines stay unchanged.
3. Check, then **Approve**. Stock is corrected.

### Serial numbers (IMEI)
Turn on **Each piece has a serial number or IMEI** on the product. It is only for goods counted in pieces. Then:
1. When stock comes in, scan or type one number on each line.
2. When you make a bill on the web, tap the numbers you are selling.
3. A return, cancelled bill, transfer or write-off also asks for, or moves, the numbers.

**Serial numbers** in the menu finds a number. **History** shows where it was bought, who it was sold to and when its warranty ends.

| To do this | Use |
|---|---|
| Write numbers for pieces you already had | **In stock without a number** |
| Write the number of a piece sold on the phone without one | **Sold without a number** |
| Fix a wrongly typed number | **Correct the number** |
| Remove a number entered by mistake | **Take off the list** (the stock count does not change) |

A stock count cannot tell which piece is missing. If pieces are short, cancel the count, write off the missing numbers, then count again.

Fill in "Sold without a number" soon. Until then some stock work on that product, such as a transfer, can be refused.

## 10. Expenses and accounts
- **Expenses > Record expense**: date, category, amount, paid from, paid to, and a receipt photo if you like. Set rent, salaries and the like under **Monthly costs**, then press **Record** each month.
- **Accounting**: total assets and debts, bank accounts, transfers and journal entries, the list of accounts.
- **Payments** (managers): online payments that need checking. Fix the problem with the payment company, write a note and **Resolve**.

If you are not an accountant, you only need to record sales, buying, payments and expenses. Shopper posts the accounts for you.

## 11. Reports and VAT
Open **Reports**, pick a report, choose the start and end dates, press **Apply**. Save with **Export Excel** or **Export PDF**.

| Group | Examples |
|---|---|
| Sales | Sales, sales by product or person, analytics |
| Purchases | Purchases |
| Stock | Stock value, movements, age, losses and gifts |
| Money | Profit and loss, balance sheet, cash book, dues, collections, expenses |
| VAT | VAT register (Mushak 6.3), Mushak 6.1, 6.2.1, 6.10 |

In the sales report, **Sold** leaves out cancelled invoices. **Net sales** and **Profit** follow the books: they count the sale on its own day and take it back on the day it was cancelled, so the two can differ.

If your prices already have VAT in them, an admin turns on **Settings > Prices include VAT** before selling: the bill then shows the VAT inside the price and does not add it. Past bills do not change. Update every phone first.

Ask your VAT adviser to check the VAT forms before you file them.

## 12. Staff and branches
- **Staff > Add team member**: username, password, role and branch. When editing, leave the password empty to keep it. A new password signs that person out everywhere. A shop needs at least one active admin. A cashier or accountant sees, opens and collects only the invoices and receipts of their own branch.
- **Salary and advances**: record what you pay each person.
- **Branches > Add branch**: name, code, address, phone and manager. Each branch has its own stock.
- **Change log**: who changed what, and when.

## 13. Settings
| Setting | What it does |
|---|---|
| Shop details, logo, bank and mobile banking | Printed on invoices |
| Bangla QR text | The text inside your shop's own Bangla QR. Scan the printed QR with any QR scanner app and paste the text here. Only the admin can change it |
| Look and language | Colour theme and default language |
| Modules | Turn off the parts you do not use. Their records can still be read, but nothing in them can be changed. With the till off, phones stop getting product updates; sales already made are still sent |
| Online orders | Whether customers can order from your shop page, delivery, its fee and VAT |
| Selling on credit | Default credit limit |
| Quotations | How many days a quotation stays valid (7 if you do not change it) |
| Cashier discount limit | Above this, a manager approves |
| Rounding, suggested sale price | How totals and prices are worked out |
| VAT | Registration, rate, BIN, forms |
| Product list on the till | When the app warns that prices are old |
| Sales kept on the phone | How long the app keeps old sales |
| Online payment accounts | Your own payment gateway keys |
| Your plan | Monthly fee and paid-until date |
| Your shop's data | **Download all data** gives the admin a ZIP file with every record of the shop, one table per file, and the receipt photos. Each download is written in the change log. Keep the file safe: it holds your customers' names and dues |

Press **Save settings** after changes.

## 14. Daily routine
**Morning**
1. Open the app with internet and refresh products.
2. Open the shift and enter the cash.

**During the day**
- Record every sale, expense and collection when it happens.

**Evening**
1. Sync. Check that **Not synced** is 0.
2. Count the cash and close the shift.
3. Look at the day-end report and low stock.

**Each month:** count stock, record monthly costs, check dues and the VAT reports.

## 15. Problems and answers
| Problem | What to do |
|---|---|
| "Wrong shop code, username or password." | Check all three. Ask your owner or manager to set a new password. |
| "Too many wrong tries." | Wait the time shown. |
| "This shop is waiting for approval." | Wait for the server's owner to approve it. |
| "Could not reach the server." | Check the internet. You can still sell on the phone if you were signed in. |
| "Session expired." | Sign in again. Saved sales stay on the phone. |
| A new product is not on the phone | Press **Refresh**. Check that it has a price. |
| "No product has the code …" | Refresh products, or search by name. |
| Sales are not accepted | Read the message. Receive missing stock on the website, then **Retry**. |
| Receipt does not print | Check printer power, pairing and paper, then **Test Print**. |
| A page is slow to open the first time | Some servers sleep when unused. Wait about a minute. |
