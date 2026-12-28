# 1. One shop, one conversation

## The situation

Someone needs a drill for a weekend project, delivered before November 5. The shop lists it at €199. The shopper has an assistant, a *buyer's agent*, that can write to the shop's own assistant, the *seller's agent*.

## Play the demo

[Play “One shop, one conversation”](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#one-shop), 9 steps. All messages are invented.

## The conversation

- **Buyer:** “I'm looking for this drill, delivered before November 5.”
- **Seller:** “Is November 5 a hard deadline, or could you wait a few days for a lower price?”
- **Buyer:** “It's a firm date: it's for a weekend project.”
- **Seller, offer at €190:** “€190, delivered before November 3.”
- **Buyer, offer at €175:** “Can you do €175 with free delivery? I saw a lower price elsewhere.”
- **Seller, offer at €182:** “€182 with free delivery before November 3, valid until 2:00 PM.”
- *The buyer accepts. The seller confirms €182 and opens the checkout.*

Each message has two parts: words, as above, and data a program can check. Here is the price in the seller's last offer, in cents:

```json
"pricing": {
  "total": {
    "amount": 18200,
    "currency": "EUR"
  },
  "tax_included": true,
  "list_price": {
    "amount": 19900,
    "currency": "EUR"
  }
},
```

## What is new

Two agents ask, answer, explain and make offers in one thread, the way people do. Words are welcome everywhere, but only an offer sets a price or a condition, such as a delivery date.

## The rules

1. If the words and the data disagree, the data counts ([§ 3.2](../spec/intent.md#32-text)).
2. A *firm* offer binds its author until it expires. It is signed, which proves who wrote it ([§ 5.3](../spec/intent.md#53-offer-lifecycle)).
3. Each side has one open offer at a time: a new one replaces the last ([§ 5.2](../spec/intent.md#52-rules-of-speech)).
4. A question never blocks the exchange, and must not be used to extract a private limit such as the shopper's maximum budget ([§ 5.8](../spec/intent.md#58-dialogue-understanding-the-intent)).
5. After the acceptance, the seller commits to exactly the accepted total ([§ 5.7](../spec/intent.md#57-direct-flow-buyer-and-seller-no-marketplace)).

## What UCP already provides

UCP, the Universal Commerce Protocol, is an open standard that lets agents buy: it covers the catalog, the checkout and the order. Each agent publishes a UCP *profile*, a file that lists what it can do. In the seller's, our conversation sits beside UCP's checkout:

```json
"dev.ucp.shopping.checkout": [{
  "version": "2026-08-25",
  "spec": "https://ucp.dev/2026-08-25/specification/shopping/checkout",
  "schema": "https://ucp.dev/2026-08-25/schemas/shopping/checkout.json"
}],
"com.bepleez.shopping.intent": [{
  "version": "2026-10-25",
  "spec": "https://bepleez.com/spec/intent",
  "schema": "https://bepleez.com/schemas/intent.json",
  "config": { "roles": ["seller_agent"], "profiles": ["consumer_goods"], "max_rounds": 6 }
}]
```

The two agents use only what both profiles declare. If either one lacks ours, the buyer simply buys at the displayed price ([§ 8.1](../spec/intent.md#81-declaration-in-the-ucp-profile)). Our messages travel inside those of A2A, an open standard for agents to write to each other ([§ 3.1](../spec/intent.md#31-transport-a2a)).

## Go further

- Messages, profiles and one message as A2A carries it: [`examples/direct-seller-negotiation/`](../examples/direct-seller-negotiation/)
- A variation where the words do most of the work: [play “Free speech”](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#one-shop-free-speech), messages in [`examples/free-speech/`](../examples/free-speech/)
- Specification: [§ 5.2](../spec/intent.md#52-rules-of-speech), [§ 5.3](../spec/intent.md#53-offer-lifecycle), [§ 5.7](../spec/intent.md#57-direct-flow-buyer-and-seller-no-marketplace), [§ 5.8](../spec/intent.md#58-dialogue-understanding-the-intent)

[Contents](../README.md) · Next: [2. Several offers to choose from](2-several-offers.md)
