# 2. Several offers to choose from

## The situation

A student likes a laptop at €599, but it is a lot of money right now. They write in the chat window of the shop. The shop could come down a little, or pay for the delivery, and does not know which one matters more to them.

## Play the demo

[Play “Several offers to choose from”](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#several-offers), 7 messages. All messages are invented.

## The conversation

- **Shopper:** “I like this laptop but €599 is a lot for me right now. I'm a student.”
- **Seller, offer at €579:** “Good luck with your studies: I can do €579 instead of €599.”
- **Shopper, asking for €520:** “Could you do €520?”
- **Seller, two options:** “€520 is too low for me, but here are two ways to meet you: €549, or €559 with free delivery. Your choice.”
- **Shopper:** “Delivery would cost me more than €10, so the second one suits me.”
- **Shopper, accepting option b:** “I'll take the one with free delivery.”
- **Seller, confirming €559:** “Your codes are ready, valid for two hours: €559, delivery included (apply both codes at checkout).”

The acceptance names the offer and the chosen option:

```json
"body": {
  "offer_id": "o3",
  "option_id": "b"
},
"text": "I'll take the one with free delivery.",
```

## What is new

In chapter 1, an offer was one price to take or discuss. Here the seller puts a short menu in a single offer, and the buyer accepts one option. The seller does not have to guess, and the choice shows what matters to the buyer.

## The rules

All five come from [§ 5.9](../spec/intent.md#59-menus-from-one-seller).

1. Each option is complete: its own price and its own conditions.
2. A menu should have no hidden default: the “standard” choice, if there is one, is an option like the others.
3. The buyer accepts one option by its identifier. The others lapse, and options cannot be combined.
4. A new offer from the seller replaces the whole menu.
5. With a single shop, a menu should not exceed three options.

## What UCP already provides

The shop delivers this agreement as discount codes, which the UCP checkout already accepts. The menu, and the acceptance of one of its options, are our part. Chapter 3 follows a code all the way to the checkout.

## Go further

- Messages: [`examples/direct-seller-menu/`](../examples/direct-seller-menu/)
- Specification: [§ 5.9](../spec/intent.md#59-menus-from-one-seller)

Previous: [1. One shop, one conversation](1-one-shop.md) · [Contents](../README.md) · Next: [3. From the catalog to the checkout](3-catalog-to-checkout.md)
