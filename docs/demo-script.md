# Demo Script for v0.1.0 GIF

The demo shows a payment developer using Claude Desktop to validate a real
authorization request, with Claude calling deterministic tools instead of
guessing.

## Setup (do once before recording)

1. Open Claude Desktop with `jpos-expert` MCP server already loaded
2. Open a fresh chat (no prior context)
3. Set Claude Desktop to light mode for readability
4. Resize window to ~1280×800

## The Demo Prompt

Copy this exact text and paste it into Claude Desktop when recording starts:

> I'm building an ISO 8583 integration. Validate this 0200 financial transaction request against the spec, tell me if it's correct, and look up what field 35 (Track 2) should look like:
>
> ```
> MTI:  0200
> DE2:  4111111111111111
> DE3:  000000
> DE4:  000000002500
> DE7:  0410120000
> DE11: 012190
> DE12: 120000
> DE13: 0410
> DE18: 5411
> DE22: 051
> DE25: 00
> DE32: 12345678901
> DE35: 4111111111111111=25011010000000000000
> DE37: 020600023074
> DE41: TERM0001
> DE42: MERCHANT0000001
> DE49: 840
> ```

## What Claude Should Do (don't script this — it should be natural)

Claude will read the request and decide it needs three tools:

1. **`iso_decode_mti`** with `mti: "0200"` — to confirm what 0200 means (Financial Transaction Request)
2. **`msg_build_message`** with the field dict above — to validate every field length, mandatory field, and PAN safety
3. **`iso_lookup_field`** with `field_number: 35` — to show the Track 2 spec (LLVAR, max 37 chars, IFB_LLHEX for BCD, IFA_LLVAR for ASCII, PCI sensitive)

Claude then synthesizes all three into a natural-language answer:
- "Yes, this is a valid Financial Transaction Request..."
- "All mandatory fields are present, lengths look good..."
- "Field 35 should be LLVAR up to 37 chars, and the format you have looks correct..."
- Possibly mention that DE35 contains the test PAN, separator `=`, expiration `2501`, service code `101`, and PVV/discretionary data

## Recording Flow

1. Press `Cmd + Shift + 5` → Record Selected Portion → tight box around Claude window
2. **Start recording**
3. Paste the prompt (don't type it — wastes time)
4. Hit Enter
5. Watch the tool indicators appear one by one (~5 seconds total)
6. **Pause 4 seconds** on the final synthesized answer
7. **Stop recording**
8. Trim any pause longer than 1.5 sec in QuickTime (or use Kap which exports clean GIFs)

## Export Settings (Kap is easiest)

- Format: **GIF**
- Width: **800px**
- FPS: **15**
- Save as `docs/demo.gif`

## After Saving the GIF

Add this to README.md right after the badges block:

```markdown
![Demo](docs/demo.gif)

*Claude calling `iso_decode_mti`, `msg_build_message`, and `iso_lookup_field`
to validate a real ISO 8583 financial transaction request. Tools, not guesses.*
```

Then commit:

```bash
git add docs/demo.gif README.md
git commit -m "Add v0.1.0 demo GIF"
git push
```

## Why This Demo Works

| What it shows | Why it matters |
|--------------|----------------|
| A real-looking ISO 8583 message | Payment developers immediately recognize the format |
| Claude calling **multiple** tools | Proves it's MCP, not single-tool API wrapping |
| Tools handling validation, lookup, and decoding | Shows the breadth of what the server does |
| Final synthesized answer | Proves the AI uses the tools to **reason**, not just relay |
| All values are test PANs and synthetic | No PCI risk, no proprietary data |
| The natural workflow (paste raw message, get answer) | Mirrors how a real dev would actually use it |

## Backup Prompts (in case the first one is too long)

**Shorter alternative (~25 sec):**

> What's the jPOS packager class for field 35 (Track 2 Data)? Then generate a complete BCD GenericPackager XML for fields 0, 1, 2, 3, 4, 7, 11, 35, 41, 42.

**Even shorter (~15 sec):**

> Validate this auth: MTI 0200, DE2 4111111111111111, DE3 000000, DE4 000000002500, DE7 0410120000, DE11 012190, DE12 120000, DE13 0410, DE18 5411, DE22 051, DE25 00, DE32 12345678901, DE37 020600023074, DE41 TERM0001, DE42 MERCHANT0000001, DE49 840.
