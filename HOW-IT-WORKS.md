# How info-gap works

info-gap is a desktop tool that looks at how life differs between Japan, mainland China and Taiwan. Right now its main job is **prices**: it puts the price of the same product in all three places side by side, converts them into one currency, and shows where each item is cheapest and by how much.

It also has a second part, built earlier, that compares **news**: it collects headlines from public news sites in the three places, finds headlines about the same event, and describes how each place headlined it. That part still works, but it is paused and no longer shown in the app.

Everything runs on your own computer, and only when you start it. Nothing runs on a schedule.

---

## The idea in one picture

```
 PRICES (what the app shows today)

 ① Exchange rates ──┐
 ② Fuel prices ─────┤
 ③ Hand-kept prices ┼──► ⑤ One price file ──► ⑥ Desktop app
 ④ Tax rates ───────┘     (converted, labelled,
                           checked for age)

 NEWS (built, paused, not on screen)

 ⑦ Collect ──► ⑧ Tidy ──► ⑨ Match the ──► ⑩ Compare ──► results file
   headlines     titles      same event      headlines
                             (AI helps)      (AI writes)
```

---

## 1. Exchange rates

To compare a price in yen, yuan and Taiwan dollars, the app first needs exchange rates.

- The main source is **Frankfurter**, a free public exchange-rate service that needs no account or key. It gives one rate per day, mixed from several sources. It is not a live rate and not what a bank would actually charge you.
- As a cross-check, the app also tries the **Bank of Taiwan's** published daily rates. If the two sources differ by more than 2%, the app warns you. If the bank's page returns a "prove you are not a robot" page instead of data, the app does not try to get around it; it just notes that the cross-check was not available.
- If Frankfurter cannot be reached, the app stops and keeps the previous price file instead of writing a half-finished one.

## 2. Fuel prices

The app reads the official retail fuel prices of **CPC (Taiwan's state oil company)** from Taiwan's government open-data service: regular and premium petrol and diesel, per litre.

For Japan and mainland China there is no source yet that the app can check automatically, so those prices are not filled in for now. Petrol grades are labelled differently in each place, so even when all three are filled in, the comparison will only be approximate.

## 3. Prices kept by hand

Many shops, Apple included, do not allow automated collection of their prices. So product prices are copied by hand from official sites into a simple table, once a month.

Every price in that table has to carry:

- the amount and the local currency (yen for Japan, yuan for mainland China, Taiwan dollars for Taiwan — the app rejects a mismatch),
- whether the price **includes tax**, **excludes tax**, or tax doesn't apply,
- the source name, a link to it, and the date it was checked.

Rules the app applies to this table:

- A price that only came from a second-hand source (a news report, a search snippet) and hasn't been confirmed on the official site is marked "to be confirmed" and **is not shown**.
- A price that hasn't been rechecked for more than **45 days** is still shown, but labelled "needs updating".
- Broken rows (a missing link, a date in the future, a wrong currency) are left out and listed as errors.

The first version covers a few **iPhone** models from Apple's own stores, and the **Big Mac** price from The Economist's Big Mac Index (a public dataset under a CC BY 4.0 licence), used as a rough gauge of everyday prices.

## 4. Tax rates

A second hand-kept table lists tax rates, each with a link to its source and a date: Japan's consumption tax, mainland China's VAT, Taiwan's business tax, plus income tax and yearly vehicle taxes for some of the regions.

- Rates that have not yet been checked against an official original are marked **"not verified first-hand"**.
- To make the sales taxes comparable, the app works out an example: "if you buy goods worth NT$10,000 before tax, how much tax is added in each place?" This is an illustration using the standard rate, not a real product price.
- The income-tax and vehicle-tax rows are included in the data, but the app does not show them on screen yet.

## 5. Putting it together

The app combines all of the above into one price file. Along the way it:

- puts each product's three prices side by side,
- writes a list of **notices** to read first: the exchange-rate date and source, the cross-check result, which prices need updating, where the Big Mac data comes from, and what is not covered yet,
- records anything that went wrong (for example, fuel prices that could not be fetched) instead of failing silently.

## 6. The desktop app

The desktop app is a small Windows program that shows the price file. If there is no price file yet, it shows built-in **demo data** instead, with a clear "demo data" banner.

On screen you see:

- **Average price gap**: the gap for one item is (most expensive − cheapest) ÷ cheapest. The average only counts things you could actually buy and take with you, so fuel, food and tax are left out.
- **Exchange rates**: one card per currency, with a switch to show everything in Taiwan dollars or in yen.
- **Read before you compare**: the notices from step 5.
- **Categories**: one card per category, showing in which place items are cheapest most often.
- **Price-gap ranking**: a table you can filter by category and sort. Each price shows the original amount, the converted amount, a tax-included / tax-excluded label, the source as a link, and the date. Items mixing tax-included and tax-excluded prices get a warning.
- **Possible arbitrage**: up to four items whose gap is 30% or more, each with reminders about tax, shipping, warranty and differences in specifications. These are prompts to check further, not buying advice.

Japan, mainland China and Taiwan each have their own colour and also their own shape (circle, square, triangle), so they can be told apart without relying on colour.

Links to sources open in your normal web browser, not inside the app.

There is also a browser version of the same page. For now it only shows the demo data; real prices are shown only in the desktop app.

---

## The paused news part

These steps are built and tested, but the app no longer shows their results.

## 7. Collecting headlines

The app reads the public news feeds (RSS) of news sites in the three places. At the moment that is 4 feeds in Japan, 1 in mainland China and 7 in Taiwan. For mainland China it only uses public sources that need no login and no getting around anti-bot measures.

It collects politely:

- It reads each site's **robots.txt** (the file where a site says what automated visitors may do) and skips anything the site disallows.
- It waits at least 2 seconds between requests, and longer if the site asks for that.
- It only follows normal web addresses, and refuses addresses that point into a private network.

**It stores only the headline, the link, the date and the source name.** It does not store article text or summaries, and the results are not republished.

## 8. Tidying the headlines

Before matching, each headline is tidied up: site names and category tags such as "[Breaking]" are removed, items labelled as ads are flagged and left out of matching, and tracking codes are stripped from links.

The app does **not translate** headlines. To help match headlines written in Japanese, Simplified Chinese and Traditional Chinese, it uses three aids, only for matching (the headlines you see are not changed):

- Simplified characters and Japanese simplified forms are converted to Traditional forms, so the same word looks the same in all three.
- A built-in list links common foreign names across languages, for example Trump written in Japanese katakana and in the Taiwanese and mainland Chinese forms.
- For Japanese headlines, the AI suggests the Chinese names of the people, places and organisations mentioned. These suggestions only help find candidates; they never decide a match on their own.

## 9. Matching the same event

1. **A cheap first pass.** The app compares the words in headlines from different places published within 48 hours of each other and keeps the most similar ones as **candidates**.
2. **The AI decides.** Groups of candidates are sent to the AI, which says which headlines really describe the same specific event (the same accident, statement, meeting or match), not just the same topic. It gives a confidence of high, medium or low, and a short reason.
3. **Leftovers.** Headlines the AI hasn't seen are joined to a very similar headline from the same place, or to an event it already matched, by a simple rule. Everything else becomes an event "reported in one place only", which only means the app found no match in its own sources and time window.

Matches with low confidence, or where the AI failed, are marked **"needs human review"** and are not counted as shared events.

## 10. Comparing the headlines

For each event reported in at least two places, the AI writes a short comparison **based only on the headlines**: a neutral event title, what each place's headlines emphasise, the key wording quoted as written, what one place's headlines leave out that others mention, and the main differences.

The instructions are strict, and the app checks the answers:

- Describe differences only. Don't judge which side is right, don't guess at motives, and don't add facts that aren't in the headlines.
- On cross-strait and sovereignty topics, quote each side's own words and say who said them. Every event involving cross-strait relations is marked for human review.
- "Not in the headline" does not mean the article left it out.
- If an answer uses judging words (such as "biased" or "misleading") or adds causes the headlines don't state, it is rejected and the AI is asked once more.

One Japanese news agency (Jiji Press) asks AI crawlers not to use its site. Its headlines are still collected and listed, but they are **never sent to the AI**, so its stories always count as reported in one place only.

The AI is Claude, run through the Claude Code program already signed in on your computer, not a separate paid service. It runs with all tools switched off, so it can only read the headlines it is given and cannot browse or open files. Answers are saved, so the same question isn't asked twice.

---

## Privacy and what goes where

| What | Where it goes |
|---|---|
| Exchange-rate and fuel-price requests | Sent to Frankfurter, the Bank of Taiwan and Taiwan's open-data fuel service. No account or key is used. |
| News-feed requests | Sent to each news site, with a generic app name that contains no personal details. |
| Headlines for matching and comparing | Sent to Claude through your signed-in Claude Code: headline text, source name, region and date only. Jiji Press headlines are never sent. |
| Hand-kept price and tax tables | Kept in the project, with a source link and date on every row. |
| Collected headlines, AI answers, the price file and the news results | Saved only on your computer, in a local data folder that is kept out of the shared code. |
| The desktop app | Reads only its own local price file. It does not fetch prices itself; it only loads the typeface from Google Fonts. |
| The browser version | Only reachable from your own computer, never from the network. |

---

## Good to know

- **Prices are only a guide.** Shop, promotion and city all change prices. Shipping, import duty and handling fees are not included, warranties often only work where you bought, and a product with the same name can differ in voltage, frequency bands or recipe. Check again before buying.
- **Watch the tax labels.** Comparing a tax-included price with a tax-excluded one distorts the gap; the app warns you when that happens.
- **Hand-kept prices are updated once a month.** After 45 days they are marked "needs updating".
- **First version only:** iPhone models, fuel (Taiwan only so far), sales tax and the Big Mac. Housing and new cars are planned for a second version; beauty products and fashion/outdoor gear are on hold.
- **News counts are not a measure of the information gap.** The three places have different numbers of sources, and every news comparison is based on headlines only.
- On screen, the short label for mainland China is "中國"; in descriptions the app writes "中國大陸". The app's screens and the AI's comparisons are in Traditional Chinese.
