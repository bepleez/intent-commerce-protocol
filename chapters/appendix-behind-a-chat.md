# Appendix: Behind a chat

## The situation

Someone asks a general chat assistant to buy a drill listed at €199. The assistant carries their words to the shop, but it holds no key to sign in their name. Should the shop refuse to talk to them?

## Play the demo

[Play “Behind a chat”](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#behind-a-chat), 6 messages. All messages are invented.

## The conversation

- **Shopper, through the chat:** “I'd like this drill, I don't want to pay full price. I'm chatting from a shopping assistant app.”
- **Seller, offer at €190:** “Happy to help: €190 instead of €199, two batteries included.”
- **Shopper, asking for €175:** “Thanks. Could you do €175? A buyer who cannot sign can only make an indicative counter-offer.”
- **Seller, offer at €182:** “€182 is my last price. I will not go lower, but the single-use code is yours the moment you accept.”
- **Shopper, accepting:** “Deal, thank you.”
- **Seller, committing:** “Your code is ready, valid for two hours.”

The service that carries the shopper's words, the *gateway*, adds a signed note, an *attestation*:

```json
"attestation": {
  "by": "https://chat-gateway.example/.well-known/ucp",
  "channel": "chat",
  "principal_authenticated": false,
  "attested_at": "2026-10-25T10:02:50Z",
  "signature": "eyJhbGciOiJFUzI1NiIsImtpZCI6ImdhdGV3YXkifQ..ZXhhbXBsZS1nYXRld2F5LXNpZ25hdHVyZQ"
}
```

## What is new

In chapter 1, the buyer's agent signed its acceptance. Here, each offer says what accepting it requires: a signature, a gateway's attestation, or nothing at all.

## The rules

All five come from [§ 3.3](../spec/intent.md#33-signature-levels-and-attestation).

1. By default, accepting requires the signature of the buyer's agent.
2. “Nothing at all” is allowed only when the agreement binds the seller alone. That is the case of a single-use code: the shopper is free not to use it.
3. An attestation says which channel a message came through. It is not the shopper's signature, and does not prove what they want.
4. Without a signature, a buyer can suggest a price (an *indicative* offer), but not make a firm one.
5. The seller still signs its firm offers and its commitment.

## What UCP already provides

UCP profiles publish the keys that let anyone check a signature, the gateway's included. The shopper then pays in the shop's UCP checkout, with the code. Saying what an acceptance requires, and the attestation, are our part.

## Go further

- Messages: [`examples/gateway-attested/`](../examples/gateway-attested/)
- Specification: [§ 3.3](../spec/intent.md#33-signature-levels-and-attestation)

Previous: [5. Sponsored offers](5-sponsored-offers.md) · [Contents](../README.md)
