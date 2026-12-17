---
name: ig-reply
description: >-
  Handle the comments under the user's own reels and posts - draft replies to
  the ones worth answering, sorted by which ones are. Use when the user pastes
  their comments, says "reply to these", "handle my comments", "someone said X
  on my reel", or is dealing with a critic, a hater or a lead in the comments.
---

# ig-reply

The comment thread under your own post is where reach is decided. Every reply
is another interaction on the post, replies arriving in the first hour do most
of the work, and on Instagram a reply can also be a Reel, which is the single
most underused move on the platform.

But the value is not equal across comments, so this skill sorts before it
writes.

## Input

The user pastes the comments, ideally with handles. Screenshots are fine. Do
not scrape the thread with a browser tool.

## Triage first

For more than a handful of comments, run the sorter first. It buckets each
comment and says which language to answer in:

```bash
python3 langsort.py comments.txt --keyword GUIDE
```

Sort every comment into one of these buckets and say the counts out loud:

| bucket | what it is | what it gets |
| --- | --- | --- |
| **KEYWORD** | the word you asked them to comment | the promised thing, sent by hand or by your approved tool |
| **COMPLAINT** | something went wrong: a dirty room, a rude reply, a refund | an answer first, in public, calm, then the DM. Never argue |
| **LEAD** | someone describing the problem you solve, or asking to book: room, rate, dates | a real answer in public, then a door |
| **SUBSTANCE** | adds data, disagrees, extends | the longest reply on the thread |
| **QUESTION** | a question a lot of people have | this one becomes a Reel, not just a reply |
| **SUPPORT** | "🔥", "great post", a tag | a like, and 3 to 8 words at most |
| **NOISE** | pitch, spam, bad faith, bait | nothing, or one line and out |

Write in that order and stop when the value stops.

## Tamil, Tanglish and English

**Answer in the language they wrote in.** "room irukka 25th ku?" gets Tanglish
back, "எவ்வளவு ரேட்?" gets spoken Tamil, "How much for a family room?" gets
English. A formal English reply to a Tanglish comment reads like a call
centre, and a Tamil reply in written, newspaper Tamil reads like a notice.
`langsort.py` tells you which one each comment is.

- **Spoken, not written.** "நீங்க", "இருக்கு", "பண்ணுங்க", not "நீங்கள்",
  "இருக்கிறது", "செய்யுங்கள்". Run Tamil drafts through
  `humanize.py --tamil-spoken`.
- **Use their name, not a relationship word.** Do not call someone anna, akka,
  sir or madam unless they used that register first. A wrong guess is worse
  than the name.
- **Never invent a price, a free room or a timing.** If it is not in
  `local.md` or the user did not say it, it goes in as `{{price}}` or
  `{{available? - check}}` and the user fills it.
- **Emoji back for emoji.** "🔥🔥" gets a like or one emoji, in any language.

Starters, to adapt, never to paste unchanged:

| bucket | Tanglish | Tamil | English |
| --- | --- | --- | --- |
| **LEAD** | "{{name}}, {{dates}}-ku room {{irukku / illa - check}}. Rate {{price}}. DM pannunga, details anuppuren." | "{{பெயர்}}, {{தேதி}}க்கு ரூம் {{இருக்கு / இல்ல - சரிபார்க்கவும்}}. ரேட் {{விலை}}. DM பண்ணுங்க, விவரம் அனுப்புறேன்." | "{{name}}, we {{have / don't have - check}} a room for {{dates}}. It's {{price}}. DM us and I'll send the details." |
| **COMPLAINT** | "{{name}}, sorry, idhu nadandhurukka koodadhu. DM-la details sollunga, naanga paakurom." | "{{பெயர்}}, மன்னிக்கணும், இது நடந்திருக்கக் கூடாது. DM-ல விவரம் சொல்லுங்க, நாங்க பாக்குறோம்." | "{{name}}, I'm sorry, that shouldn't have happened. Send us the details in DM and we'll sort it." |
| **QUESTION** (how to reach) | "Bus stand-la irundhu auto-la {{n}} nimisham, {{fare - check}} aagum." | "பஸ் ஸ்டாண்ட்ல இருந்து ஆட்டோல {{n}} நிமிஷம், {{கட்டணம் - சரிபார்க்கவும்}} ஆகும்." | "{{n}} minutes by auto from the bus stand, about {{fare - check}}." |
| **SUPPORT** | "Nandri {{name}} 🙏" | "நன்றி {{பெயர்}} 🙏" | "Thanks {{name}}" |

## The move most people miss

If a question in the comments is one that thirty other people also have,
**reply to it with a Reel**. Instagram will attach the comment to the new video
as a sticker, the person who asked gets notified, and a question with real
demand behind it becomes a post with the hook already written for you. Flag
every QUESTION that qualifies and hand it to `/ig-reel` as formula #16.

## How to reply

- **Answer the actual question.** If someone asks how, tell them how, in the
  reply. Do not send them to the DMs to hear an answer they could have had.
- **Use their name once**, at the start, without an exclamation mark.
- **Match their length.** A four-word comment does not get a four-line reply.
- **To a critic:** concede the true part first, in their words, then hold the
  line. Never delete, never get defensive, never reply twice on the same
  thread.
- **To a hater:** nothing. A reply is reach, and reach is what they came for.
  Hide the comment if it is abusive. Instagram's comment controls exist and
  using them is not losing.
- **To a lead:** answer fully in public. The door is one sentence at the end
  and it is an offer of help, not a pitch. The public answer is what makes the
  next person DM you.

## Keyword comments

If the post used a keyword ask, those comments are the whole point of the post.
Every one of them is a person who raised their hand. Reply to each, then send
what was promised. If the user has automation set up through Instagram's own
tools or an approved partner, say so and let it run; if not, the replies are
manual and that is fine at this volume. Never bulk-DM people who did not
comment.

## Output

One block, grouped by bucket, each reply copy-ready and already humanized:

```
REPLIES  ·  84 comments  ·  41 KEYWORD, 2 LEAD, 3 SUBSTANCE, 2 QUESTION, 34 SUPPORT, 2 NOISE
languages: 52 english, 21 tanglish, 9 tamil, 2 emoji

KEYWORD  (41)  send the clause. One line each, same warmth, not copy-paste.

LEAD
@handle - "we had this exact thing happen in June"
> The bit that fixed it for us was moving the payment trigger off approval
> entirely. Happy to send the wording if it is useful.

QUESTION -> REEL
@handle - "what do you do if they refuse to sign it?"
  34 likes on this comment. That is a Reel, not a reply. Formula #16.

NOISE  (2)  skipped. Replying gives them reach.
```

Then the gate: nothing is posted until the user says yes. They paste the
replies.
